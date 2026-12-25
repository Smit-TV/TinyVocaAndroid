package org.tinyvoca.fast

import android.app.Application
import android.media.AudioAttributes
import android.media.AudioFormat
import android.media.AudioTrack
import android.media.MediaPlayer
import android.net.Uri
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.flow.MutableSharedFlow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharedFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import kotlin.coroutines.cancellation.CancellationException

sealed interface Screen {
    data object Languages : Screen
    data class Voices(val locale: String) : Screen
    data object Search : Screen
    /** The settings of each speaker of a package. */
    data class Voice(val packageId: String) : Screen
    data object Settings : Screen
    /** A group of settings: [SettingsGroup] */
    data class SettingsPage(val group: SettingsGroup) : Screen
    data object Dictionary : Screen
    data object Symbols : Screen
    data object About : Screen
    data object Logs : Screen
}

enum class SettingsGroup { VOICES, READING, PRONUNCIATION, SOUND, SPEED, SYSTEM }

class MainViewModel(application: Application) : AndroidViewModel(application) {
    val app = App.of(application)
    val stack = mutableStateListOf<Screen>(Screen.Languages)
    val installed: StateFlow<Set<String>> = app.store.installed
    val settings: StateFlow<SettingsState> = app.settings.state

    /** Changes when the catalog does (a voice was imported or removed). */
    private val _catalogVersion = MutableStateFlow(0)
    val catalogVersion: StateFlow<Int> = _catalogVersion

    /** package id -> download progress, 0..1 */
    private val _downloads = MutableStateFlow<Map<String, Float>>(emptyMap())
    val downloads: StateFlow<Map<String, Float>> = _downloads
    private val jobs: java.util.concurrent.ConcurrentMap<String, Job> = java.util.concurrent.ConcurrentHashMap()

    /** The package whose sample is playing. */
    private val _playing = MutableStateFlow<String?>(null)
    val playing: StateFlow<String?> = _playing
    private var playJob: Job? = null
    private var player: MediaPlayer? = null

    private val _importing = MutableStateFlow(false)
    val importing: StateFlow<Boolean> = _importing

    private val _messages = MutableSharedFlow<String>(extraBufferCapacity = 4)
    val messages: SharedFlow<String> = _messages

    private fun string(id: Int, vararg args: Any) = getApplication<Application>().getString(id, *args)

    fun open(screen: Screen) { stack += screen }

    /** Kept while the settings of a found voice are open. */
    var filter by mutableStateOf(VoiceFilter())
    /** The search was just opened: the cursor goes to its edit field. */
    var searchOpened = false

    fun openSearch() {
        filter = VoiceFilter()
        searchOpened = true
        open(Screen.Search)
    }

    fun back(): Boolean {
        stopSample()
        if (stack.size <= 1) return false
        stack.removeAt(stack.lastIndex)
        return true
    }

    /** (locale, display name) of every language with a voice, sorted by name. */
    fun languages(): List<Pair<String, String>> =
        app.catalog.packages.values.filter { !it.hidden }.map { it.locale }.distinct()
            .map { it to Catalog.displayName(it) }.sortedBy { it.second }

    fun packages(locale: String): List<VoicePackage> =
        app.catalog.packages.values.filter { !it.hidden && it.locale == locale }

    fun downloadSize(p: VoicePackage): Long = app.store.downloadSize(p.id).takeIf { it > 0 } ?: p.size

    fun install(p: VoicePackage) {
        if (jobs.containsKey(p.id)) return
        _downloads.update { it + (p.id to 0f) }
        // several downloads run at once, and one may be started again before the cancelled one has ended
        val job = viewModelScope.launch(Dispatchers.IO, kotlinx.coroutines.CoroutineStart.LAZY) {
            try {
                app.store.install(p.id, { done, total ->
                    if (isActive) _downloads.update { it + (p.id to if (total > 0) done.toFloat() / total else 0f) }
                }, { !isActive })
                Logs.info("Installed ${p.id}")
                _messages.tryEmit(string(R.string.installed_message, p.name))
            } catch (e: CancellationException) {
                // cancelled by the user
            } catch (e: Exception) {
                Logs.problem("Could not install ${p.id}", e, message = true)
                _messages.tryEmit(string(R.string.install_failed, p.name, e.message ?: e.javaClass.simpleName))
            } finally {
                jobs.remove(p.id, coroutineContext[Job])
                if (!jobs.containsKey(p.id)) _downloads.update { it - p.id }
            }
        }
        jobs[p.id] = job
        job.start()
    }

    private val samples = Samples(app)

    fun cancel(p: VoicePackage) {
        jobs.remove(p.id)?.cancel()
        _downloads.update { it - p.id }
    }

    fun uninstall(p: VoicePackage) {
        viewModelScope.launch(Dispatchers.IO) {
            stopSample()
            val used = app.store.required(p.id)
            app.engine.close(p.id)
            app.store.remove(p.id)
            used.filterNot { app.store.isInstalled(it) }.forEach { app.engine.close(it) }  // a model that languages share
            if (p.imported) _catalogVersion.value++
            _messages.tryEmit(string(R.string.removed_message, p.name))
        }
    }

    /** Play each speaker's sample in turn: the published recording, or for imported voices and without network, spoken now. */
    fun playSample(p: VoicePackage) {
        if (_playing.value == p.id) { stopSample(); return }
        stopSample()
        _playing.value = p.id
        playJob = viewModelScope.launch {
            try {
                for (speaker in p.speakers) {
                    val file = try {
                        withContext(Dispatchers.IO) { samples.file(speaker.id) }
                    } catch (e: java.io.IOException) {
                        if (!app.store.isInstalled(p.id)) throw e
                        null
                    }
                    if (file != null) playFile(file) else speakSample(speaker, p.language)
                    if (!isActive) break
                }
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                _messages.tryEmit(string(R.string.sample_failed, e.message ?: ""))
            } finally {
                if (_playing.value == p.id) _playing.value = null
            }
        }
    }

    fun stopSample() {
        playJob?.cancel()
        playJob = null
        player?.runCatching { stop(); release() }
        player = null
        _playing.value = null
    }

    private suspend fun playFile(file: java.io.File) {
        val done = kotlinx.coroutines.CompletableDeferred<Unit>()
        val mp = MediaPlayer()
        player = mp
        mp.setDataSource(file.path)
        mp.setAudioAttributes(AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA)
            .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build())
        mp.setOnCompletionListener { done.complete(Unit) }
        mp.setOnErrorListener { _, _, _ -> done.complete(Unit); true }
        mp.prepare()
        mp.start()
        try {
            done.await()
        } finally {
            mp.runCatching { release() }
            if (player === mp) player = null
        }
    }

    private suspend fun speakSample(speaker: Speaker, language: String) {
        if (!app.store.isInstalled(speaker.packageId)) return
        speakText(GetSampleText.SAMPLES[language] ?: GetSampleText.SAMPLES.getValue("en"), speaker, plain = true)
    }

    /** Speak `text` to the media stream: `plain` with the engine only, otherwise as the TTS service would. */
    private suspend fun speakText(text: String, speaker: Speaker, plain: Boolean = false, exactly: Boolean = false) = withContext(Dispatchers.Default) {
        val track = AudioTrack.Builder()
            .setAudioAttributes(AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA)
                .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build())
            .setAudioFormat(AudioFormat.Builder().setSampleRate(Engine.SAMPLE_RATE)
                .setEncoding(AudioFormat.ENCODING_PCM_16BIT).setChannelMask(AudioFormat.CHANNEL_OUT_MONO).build())
            .setTransferMode(AudioTrack.MODE_STREAM)
            .setBufferSizeInBytes(Engine.SAMPLE_RATE)
            .build()
        try {
            track.play()
            var written = 0
            val write: (ByteArray) -> Boolean = { pcm ->
                track.write(pcm, 0, pcm.size)
                written += pcm.size / 2
                isActive
            }
            if (plain) app.engine.speak(text, speaker, Engine.Options(), { !isActive }, onAudio = write)
            else app.speech.speak(text, speaker, 1f, 1f, 1f, { !isActive }, exactly = exactly, onAudio = write)
            // Android starts to play when the buffer is full: a letter or a short word alone would never be heard
            val short = track.bufferSizeInFrames - written
            if (isActive && short > 0) write(ByteArray(2 * short))
            // let the end play out
            while (isActive && track.playbackHeadPosition < written) kotlinx.coroutines.delay(50)
        } finally {
            track.runCatching { stop(); release() }
        }
    }

    fun import(uri: Uri) {
        _importing.value = true
        viewModelScope.launch(Dispatchers.IO) {
            try {
                val p = app.store.import(uri) { config -> Py.detect(app, config) }
                app.engine.close(p.id)  // a voice of this name may be loaded already: the new one is to be heard
                _catalogVersion.value++
                if (p.requires.any { !app.store.isInstalled(it) }) {
                    app.store.install(p.id, { _, _ -> }, { false })  // the English dictionary
                }
                _messages.tryEmit(string(R.string.imported_message, p.name, Catalog.displayName(p.locale)))
            } catch (e: Exception) {
                Logs.problem("Could not import a voice", e)
                _messages.tryEmit(string(R.string.import_failed, e.message ?: e.javaClass.simpleName))
            } finally {
                _importing.value = false
            }
        }
    }

    // ---- settings ----

    fun voicesForScript(script: String): List<Speaker> {
        val languages = TextPrep.SCRIPT_LANGUAGES[script] ?: emptyList()
        return app.speech.installedSpeakers().filter { app.speech.language(it) in languages }
    }

    /** The voice that reads a language now; null: none is installed. */
    fun readerOf(language: String): Speaker? = app.speech.defaultVoice(language)?.let { app.speech.reader(it) }

    fun changeVoice(speaker: Speaker, change: (VoiceSettings) -> VoiceSettings) =
        viewModelScope.launch { app.settings.changeVoice(speaker.id, change) }

    /** The voice that reads an alphabet: the one chosen, or else the one the app takes by itself. */
    fun isDefaultVoice(speaker: Speaker, script: String): Boolean = app.speech.voiceForScript(script)?.id == speaker.id

    /** Make the speaker the voice of its alphabet, or leave the choice to the app again. */
    fun setDefaultVoice(speaker: Speaker, script: String, on: Boolean) = viewModelScope.launch {
        if (!on && app.speech.voiceForScript(script, chosen = false)?.id == speaker.id) {
            _messages.tryEmit(string(R.string.default_voice_change))  // the app would only take the same voice again
            return@launch
        }
        app.settings.setScriptVoice(script, speaker.id.takeIf { on })
        if (on && script != "Latin" && script != "Cyrillic") app.settings.addScript(script)  // to be seen in the settings as well
    }

    /** Vocos for one voice; the first time it is downloaded. */
    fun setVocos(speaker: Speaker, on: Boolean) {
        changeVoice(speaker) { it.copy(vocos = on) }
        val p = app.catalog.packages[Engine.VOCOS] ?: return
        if (on && !app.store.isInstalled(p.id)) install(p) else if (!on) cancel(p)
    }

    /** Say an example with this very voice and its settings. */
    fun tryVoice(speaker: Speaker) {
        stopSample()
        val text = GetSampleText.SAMPLES[app.speech.language(speaker)] ?: GetSampleText.SAMPLES.getValue("en")
        playJob = viewModelScope.launch { speakText(text, speaker, exactly = true) }
    }

    fun speakerName(id: String?): String? = app.catalog.speaker(id)?.name

    fun setAutoSwitch(on: Boolean) = viewModelScope.launch { app.settings.setAutoSwitch(on) }
    fun setReadEmoji(on: Boolean) = viewModelScope.launch { app.settings.setReadEmoji(on) }
    fun setCountRepeats(on: Boolean) = viewModelScope.launch { app.settings.setCountRepeats(on) }
    fun setMathReading(on: Boolean) = viewModelScope.launch { app.settings.setMathReading(on) }
    fun setLongNumbers(on: Boolean) = viewModelScope.launch { app.settings.setLongNumbers(on) }
    fun setSplitSentences(on: Boolean) = viewModelScope.launch { app.settings.setSplitSentences(on) }
    fun setSplitSymbols(s: String) = viewModelScope.launch { app.settings.setSplitSymbols(s) }
    fun setSpeedMethod(id: String) = viewModelScope.launch { app.settings.setSpeedMethod(id) }
    fun setSymbolLevel(id: String) = viewModelScope.launch { app.settings.setSymbolLevel(id) }
    /** The symbols to choose from: the sign, its name in the language of the app, and whether it is read while nothing was chosen. */
    val symbolChoices: List<Triple<Char, String, Boolean>> get() {
        val language = app.resources.configuration.locales[0].language.let { if (it == "iw") "he" else it }
        namedSymbols?.let { (of, list) -> if (of == language) return list }
        return TextRules.choices(app).map { (sign, read) -> Triple(sign, TextRules.nameOf(app, sign, language), read) }
            .also { namedSymbols = language to it }
    }
    private var namedSymbols: Pair<String, List<Triple<Char, String, Boolean>>>? = null
    val defaultSymbols: String by lazy { symbolChoices.filter { it.third }.joinToString("") { it.first.toString() } }
    fun chooseSymbol(sign: Char, on: Boolean) = viewModelScope.launch { app.settings.chooseSymbol(sign, on, defaultSymbols) }
    fun setOtherSymbols(on: Boolean) = viewModelScope.launch { app.settings.setOtherSymbols(on) }
    fun setChosenSymbols(signs: String?, others: Boolean) = viewModelScope.launch { app.settings.setChosenSymbols(signs, others) }
    fun setCapitals(id: String) = viewModelScope.launch { app.settings.setCapitals(id) }
    fun setCapitalPitch(percent: Int) = viewModelScope.launch { app.settings.setCapitalPitch(percent) }
    fun setExpandAbbreviations(on: Boolean) = viewModelScope.launch { app.settings.setExpandAbbreviations(on) }
    fun setDictionary(entries: List<DictionaryEntry>) = viewModelScope.launch { app.settings.setDictionary(entries) }

    fun setEqEnabled(on: Boolean) = viewModelScope.launch { app.settings.setEqEnabled(on) }
    fun setEqPreset(id: String) = viewModelScope.launch { app.settings.setEqPreset(id) }
    /** Moving a slider makes the current gains the custom preset. */
    fun setEqGains(gains: IntArray) = viewModelScope.launch {
        app.settings.setEqGains(gains)
        app.settings.setEqPreset(Equalizer.Preset.CUSTOM.id)
    }
    fun setProcessor(id: String) = viewModelScope.launch { app.settings.setProcessor(id) }
    fun dictionaries(language: String) = Dictionaries.forLanguage(app, language)
    fun chosenDictionary(language: String, choice: DictionaryChoice) = Dictionaries.chosen(app, language, choice)
    fun setDictionaryChoice(language: String, choice: DictionaryChoice) = viewModelScope.launch(Dispatchers.IO) {
        app.settings.setDictionaryChoice(language, choice)
        Dictionaries.prune(app, app.settings.state.value.copy(dictionaries = app.settings.current.dictionaries + (language to choice)))
    }

    /** Say a short example with the current settings (capital pitch, symbols…). */
    fun tryOut(text: String, language: String = java.util.Locale.getDefault().language) {
        stopSample()
        val speaker = app.speech.defaultVoice(language) ?: app.speech.installedSpeakers().firstOrNull() ?: run {
            _messages.tryEmit(string(R.string.no_voices_installed)); return
        }
        playJob = viewModelScope.launch { speakText(text, speaker) }
    }

    // ---- logs ----

    /** The entries, the newest first; null until they are read. */
    private val _logs = MutableStateFlow<List<String>?>(null)
    val logs: StateFlow<List<String>?> = _logs

    fun aboutPhone(): String = Logs.about(app)

    fun loadLogs() = viewModelScope.launch(Dispatchers.IO) { _logs.value = Logs.entries().asReversed() }

    fun clearLogs() = viewModelScope.launch(Dispatchers.IO) {
        Logs.clear()
        _logs.value = emptyList()
        _messages.tryEmit(string(R.string.logs_cleared))
    }

    suspend fun shareLogs(): android.content.Intent? = withContext(Dispatchers.IO) {
        try {
            Logs.share(app)
        } catch (e: java.io.IOException) {
            Logs.problem("Could not write the logs to share", e, message = true)
            null
        }
    }

    // ---- storage and battery ----

    fun cacheSize(): Long = app.cacheDir.walkBottomUp().filter { it.isFile }.sumOf { it.length() }

    fun voicesSize(): Long = app.store.root.walkBottomUp().filter { it.isFile }.sumOf { it.length() }

    fun clearCache() = viewModelScope.launch(Dispatchers.IO) {
        app.cacheDir.listFiles()?.forEach { it.deleteRecursively() }
        java.io.File(app.cacheDir, "py-tmp").mkdirs()
        _messages.tryEmit(string(R.string.cache_cleared))
        _storageVersion.value++
    }

    fun removeAllVoices() = viewModelScope.launch(Dispatchers.IO) {
        stopSample()
        jobs.values.forEach { it.cancel() }; jobs.clear(); _downloads.value = emptyMap()
        app.engine.closeAll()
        app.store.removeAll()
        _catalogVersion.value++
        _storageVersion.value++
        _messages.tryEmit(string(R.string.all_voices_removed))
    }

    private val _storageVersion = MutableStateFlow(0)
    val storageVersion: StateFlow<Int> = _storageVersion

    fun batteryUnrestricted(): Boolean =
        (app.getSystemService(android.content.Context.POWER_SERVICE) as android.os.PowerManager).isIgnoringBatteryOptimizations(app.packageName)
    fun setScriptVoice(script: String, id: String?) = viewModelScope.launch { app.settings.setScriptVoice(script, id) }
    fun addScript(script: String) = viewModelScope.launch { app.settings.addScript(script) }
    fun removeScript(script: String) = viewModelScope.launch { app.settings.removeScript(script) }

    override fun onCleared() {
        stopSample()
        super.onCleared()
    }
}
