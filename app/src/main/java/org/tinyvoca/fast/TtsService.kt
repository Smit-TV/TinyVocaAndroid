package org.tinyvoca.fast

import android.media.AudioFormat
import android.speech.tts.SynthesisCallback
import android.speech.tts.SynthesisRequest
import android.speech.tts.TextToSpeech
import android.speech.tts.TextToSpeechService
import android.speech.tts.Voice
import android.os.SystemClock
import java.util.Locale
import org.tinyvoca.fast.TextPrep.KAZAKH

/**
 * The system text-to-speech engine. Its voices are the installed speakers (one Android voice each,
 * named by speaker id); an app that asks only for a language gets [Speech.defaultVoice]. Reading
 * follows the app's settings: automatic language switching, emoji, sentence splitting.
 */
class TtsService : TextToSpeechService() {
    private val app get() = App.of(this)
    private val stops = Stops()
    /** when a phrase was last being read */
    @Volatile private var lastSpoke = 0L
    @Volatile private var current: Triple<String, String, String> = Triple("eng", "USA", "")

    override fun onCreate() {
        super.onCreate()
        Logs.info("Speech service started")
        Battery.ask(this)
        Thread({
            runCatching {
                val voice = app.speech.defaultVoice(Locale.getDefault().language) ?: app.speech.standIn()
                voice?.let { app.speech.reader(it) }?.let {
                    app.engine.preload(it)
                    app.speech.warmUp(it)
                }
                // With automatic language switching, the voices of the other alphabets are needed soon too
                // (the engine keeps three models loaded).
                if (app.settings.current.autoSwitch) {
                    val s = app.settings.current
                    val installed = app.speech.installedSpeakers()
                    // those chosen for letters, emoji, symbols and languages are waited for while one types: beside the two others
                    val own = (s.letterVoices.values + s.emojiVoice + s.symbolsVoice).mapNotNull { id -> installed.firstOrNull { it.id == id } }.plus(app.speech.detectedVoices())
                        .distinctBy { it.packageId }.take(2)
                    val others = ((listOf(s.numbersScript, "Latin", "Cyrillic", KAZAKH) + s.extraScripts)
                        .mapNotNull { app.speech.voiceForScript(it) }.distinctBy { it.packageId }.filter { it.packageId != voice?.packageId }.take(2) + own)
                        .filter { it.packageId != voice?.packageId }.distinctBy { it.packageId }
                    // They take turns with the front ends of the voice that speaks: not while something is read.
                    for (other in others) {
                        if (lowMemory()) break
                        while (SystemClock.elapsedRealtime() - lastSpoke < QUIET) Thread.sleep(200)
                        app.engine.preload(other)
                    }
                }
            }
        }, "tvf-preload").apply { isDaemon = true }.start()
    }

    private fun locale(s: Speaker): Locale = Locale.forLanguageTag(app.speech.locale(s))

    private fun matches(lang: String?): List<Speaker> {
        if (lang.isNullOrEmpty()) return emptyList()
        val installed = app.speech.installedSpeakers()
        return installed.filter { isLanguage(lang, locale(it)) }
            .ifEmpty { if (listOfNotNull(phoneLocales(this).firstOrNull(), Locale.getDefault()).any { isLanguage(lang, it) }) listOfNotNull(app.speech.standIn(installed)) else emptyList() }
    }

    private fun isLanguage(lang: String, l: Locale) =
        lang.equals(l.language, true) || runCatching { lang.equals(l.isO3Language, true) }.getOrDefault(false)

    override fun onIsLanguageAvailable(lang: String?, country: String?, variant: String?): Int {
        val voices = matches(lang)
        if (voices.isEmpty()) return TextToSpeech.LANG_NOT_SUPPORTED
        val countryMatch = !country.isNullOrEmpty() && voices.any {
            val l = locale(it)
            country.equals(l.country, true) || runCatching { country.equals(l.isO3Country, true) }.getOrDefault(false)
        }
        return if (countryMatch) TextToSpeech.LANG_COUNTRY_AVAILABLE else TextToSpeech.LANG_AVAILABLE
    }

    override fun onGetLanguage(): Array<String> = arrayOf(current.first, current.second, current.third)

    override fun onLoadLanguage(lang: String?, country: String?, variant: String?): Int {
        val result = onIsLanguageAvailable(lang, country, variant)
        if (result >= TextToSpeech.LANG_AVAILABLE) {
            val voice = app.speech.defaultVoice(app.speech.language(matches(lang).first()), country = country)
            if (voice != null) {
                val l = locale(voice)
                current = Triple(runCatching { l.isO3Language }.getOrDefault(l.language),
                    runCatching { l.isO3Country }.getOrDefault(l.country), "")
                app.engine.preload(app.speech.reader(voice))
            }
        }
        return result
    }

    override fun onGetVoices(): List<Voice> = app.speech.installedSpeakers().map {
        Voice(it.id, locale(it), Voice.QUALITY_HIGH, Voice.LATENCY_NORMAL, false, setOf(it.gender))
    }

    override fun onIsValidVoiceName(voiceName: String?): Int =
        if (app.speech.installedSpeakers().any { it.id == voiceName }) TextToSpeech.SUCCESS else TextToSpeech.ERROR

    override fun onLoadVoice(voiceName: String?): Int {
        val voice = app.speech.installedSpeakers().firstOrNull { it.id == voiceName } ?: return TextToSpeech.ERROR
        app.engine.preload(app.speech.reader(voice))
        return TextToSpeech.SUCCESS
    }

    override fun onGetDefaultVoiceNameFor(lang: String?, country: String?, variant: String?): String? {
        val voices = matches(lang)
        if (voices.isEmpty()) return null
        return app.speech.defaultVoice(app.speech.language(voices.first()), country = country)?.id
    }

    override fun onStop() {
        stops.ask()
    }

    override fun onSynthesizeText(request: SynthesisRequest, callback: SynthesisCallback) {
        val speech = app.speech
        val installed = speech.installedSpeakers()
        val voice = installed.firstOrNull { it.id == request.voiceName }
            ?: matches(request.language).firstOrNull()?.let { speech.defaultVoice(speech.language(it), installed, request.country) }
            ?: speech.defaultVoice(Locale.getDefault().language, installed)
            ?: speech.standIn(installed)
        if (voice == null) {
            Logs.problem("Asked to speak, but no voice is installed")
            callback.error(TextToSpeech.ERROR_NOT_INSTALLED_YET)
            return
        }
        val text = request.charSequenceText?.toString() ?: ""
        val rate = request.speechRate / 100f
        val pitch = request.pitch / 100f
        if (callback.start(Engine.SAMPLE_RATE, AudioFormat.ENCODING_PCM_16BIT, 1) != TextToSpeech.SUCCESS) return
        val max = callback.maxBufferSize
        val phrase = stops.phrase { callback.audioAvailable(ByteArray(2), 0, 2) == TextToSpeech.SUCCESS }
        val start = SystemClock.elapsedRealtime()
        lastSpoke = start
        val startWork = SystemClock.currentThreadTimeMillis()
        var heard = false
        // A phone that freezes the app shows here: much time passes and little of it is processor time.
        fun report(what: String, work: String = "") = Logs.problem("$what after ${SystemClock.elapsedRealtime() - start} ms, of them " +
            "${SystemClock.currentThreadTimeMillis() - startWork} ms of work: ${voice.packageId}${app.engine.lastPackage.let { if (it.isEmpty() || it == voice.packageId) "" else ", read by $it" }}, ${text.length} characters${if (work.isEmpty()) "" else " ($work)"}")
        fun late() = SystemClock.elapsedRealtime() - start > LATE
        try {
            // Android itself applies the volume an app asks for (KEY_PARAM_VOLUME), when it plays the sound
            app.engine.begin()
            speech.speak(text, voice, rate, pitch, 1f, phrase::isStopped, stops.interrupt) { pcm ->
                lastSpoke = SystemClock.elapsedRealtime()
                if (!heard) {
                    heard = true
                    if (late()) report("First sound only", app.engine.lastWork)
                }
                var off = 0
                while (off < pcm.size && !phrase.isStopped()) {
                    val n = minOf(max, pcm.size - off)
                    if (callback.audioAvailable(pcm, off, n) != TextToSpeech.SUCCESS) phrase.stop()
                    off += n
                }
                !phrase.isStopped()
            }
            if (!heard && phrase.isStopped() && late()) report("Stopped before the first sound,")
            callback.done()
            checkMemory()
        } catch (e: Exception) {
            Logs.problem("A phrase of ${text.length} characters failed with ${voice.packageId}", e)
            callback.error(TextToSpeech.ERROR_SYNTHESIS)
        }
    }

    /** Android calls this up to version 13; later ones say it only by [onTrimMemory], and only of an app nobody uses. */
    @Deprecated("Deprecated in Java")
    override fun onLowMemory() {
        super.onLowMemory()
        freeMemory()
    }

    @Suppress("DEPRECATION")
    override fun onTrimMemory(level: Int) {
        super.onTrimMemory(level)
        // not when only the app's window was closed (UI_HIDDEN)
        if (level >= TRIM_MEMORY_BACKGROUND || level == TRIM_MEMORY_RUNNING_LOW || level == TRIM_MEMORY_RUNNING_CRITICAL) freeMemory()
    }

    private fun lowMemory(): Boolean = android.app.ActivityManager.MemoryInfo()
        .also { (getSystemService(ACTIVITY_SERVICE) as android.app.ActivityManager).getMemoryInfo(it) }.lowMemory

    private val cleaning = java.util.concurrent.atomic.AtomicBoolean()

    /** In a thread of its own: it may wait for a model that is being loaded, and Android waits for the callbacks. */
    private fun freeMemory(needed: () -> Boolean = { true }) {
        if (!cleaning.compareAndSet(false, true)) return
        Thread({
            try {
                if (needed()) app.engine.freeMemory()
            } catch (e: Exception) {
                Logs.problem("Could not free memory", e)
            } finally {
                cleaning.set(false)
            }
        }, "tvf-memory").apply { isDaemon = true }.start()
    }

    private var checked = 0L

    /** Android 14 and later do not tell a service in use that memory is low: looked at after a phrase, once a minute. */
    private fun checkMemory() {
        if (android.os.Build.VERSION.SDK_INT < 34) return
        val now = SystemClock.elapsedRealtime()
        if (now - checked < CHECK) return
        checked = now
        freeMemory { lowMemory() }
    }

    override fun onDestroy() {
        Logs.info("Speech service ended")
        super.onDestroy()
    }

    private companion object {
        /** the first sound of a phrase usually comes within 200 ms */
        const val LATE = 700L

        /** how long nothing is read before other voices are loaded */
        const val QUIET = 1500L

        const val CHECK = 60_000L
    }
}

/**
 * Which phrase a stop is for. Android stops the phrase's callback first and calls onStop after it, from another
 * thread: by then the next phrase may have begun, and it must not be dropped for the one before. The callback of a
 * phrase knows if that phrase is stopped: it no longer takes sound.
 */
class Stops {
    @Volatile private var asked = false

    /** ends the model's work on the phrase being read */
    val interrupt = Interrupt()

    fun ask() {
        asked = true
        interrupt.now()
    }

    fun phrase(takesSound: () -> Boolean) = Phrase(takesSound)

    inner class Phrase(private val takesSound: () -> Boolean) {
        private var stopped = false

        fun stop() { stopped = true }

        fun isStopped(): Boolean {
            if (!stopped && asked) {
                asked = false
                stopped = !takesSound()
            }
            return stopped
        }
    }
}

/** A way to end, from another thread, the piece of work that is under way (if any). */
class Interrupt {
    class Run(val end: () -> Unit) { @Volatile var interrupted = false }

    private var run: Run? = null

    @Synchronized
    fun begin(end: () -> Unit) = Run(end).also { run = it }

    /** After this `run` is no longer ended: what it works with may be closed. */
    @Synchronized
    fun end(run: Run) { if (this.run === run) this.run = null }

    @Synchronized
    fun now() {
        val current = run ?: return
        current.interrupted = true
        current.end()
    }
}
