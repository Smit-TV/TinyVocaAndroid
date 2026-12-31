package org.tinyvoca.fast

import android.content.Context
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.core.booleanPreferencesKey
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.intPreferencesKey
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.core.stringSetPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.runBlocking
import kotlinx.coroutines.flow.first

private val Context.dataStore by preferencesDataStore("settings")

/** What the user set for one voice: volume, pitch, rate and inflection in percent of what they are by themselves, and if [Engine.VOCOS] makes its sound smoother. */
data class VoiceSettings(val volume: Int = 100, val pitch: Int = 100, val rate: Int = 100, val vocos: Boolean = false, val inflection: Int = 100) {
    fun toText() = "$volume,$pitch,$rate,${if (vocos) 1 else 0},$inflection"

    /** Within what the sliders offer. */
    fun checked() = VoiceSettings(volume.coerceIn(VOLUME), pitch.coerceIn(PITCH), rate.coerceIn(RATE), vocos, inflection.coerceIn(INFLECTION))

    companion object {
        val VOLUME = 10..200
        val PITCH = 20..150
        val RATE = 20..200
        val INFLECTION = 0..200

        fun of(text: String): VoiceSettings {
            val n = text.split(',').map { it.toIntOrNull() ?: 100 }
            return VoiceSettings(n.getOrElse(0) { 100 }, n.getOrElse(1) { 100 }, n.getOrElse(2) { 100 }, n.getOrNull(3) == 1, n.getOrElse(4) { 100 }).checked()
        }
    }
}

data class SettingsState(
    val autoSwitch: Boolean = true,
    /** script name -> speaker id ("" or missing: chosen automatically) */
    val scriptVoices: Map<String, String> = emptyMap(),
    /** the alphabet whose voice reads numbers; "": the voice of the text around them */
    val numbersScript: String = "",
    /** the voice (speaker id) that reads emoji, and the one for symbols; "": the voice of the text around them */
    val emojiVoice: String = "",
    val symbolsVoice: String = "",
    /** script name -> speaker id: who reads a letter that stands alone; missing: the voice of the script */
    val letterVoices: Map<String, String> = emptyMap(),
    /** tell apart the languages that share an alphabet ([Detector]) */
    val detectLanguages: Boolean = false,
    /** how sure [Detector] has to be of a single word and of longer text, in percent */
    val detectWords: Int = Detector.SURE,
    val detectTexts: Int = Detector.SURE,
    /** language -> the speaker id that reads it when it is detected; [NOT_READ]: it is not looked for; missing: chosen automatically */
    val languageVoices: Map<String, String> = emptyMap(),
    /** no voice is chosen automatically: only those of [scriptVoices] read, and the one an app asks for */
    val onlyAssigned: Boolean = false,
    /** speaker id -> its own volume, pitch and rate, where the user changed them */
    val voices: Map<String, VoiceSettings> = emptyMap(),
    /** [Engine.VOCOS] for every voice that takes it, whatever [voices] says */
    val vocosForAll: Boolean = false,
    /** scripts added to the settings beyond Latin and Cyrillic, in the order they were added */
    val extraScripts: List<String> = emptyList(),
    val readEmoji: Boolean = true,
    /** "5 backslash" for five of them in a row */
    val countRepeats: Boolean = true,
    val mathReading: Boolean = true,  // formulas as they are said: 7x is "seven x"
    val longNumbers: Boolean = true,  // 1234567890 as one number, not digit by digit
    val splitSentences: Boolean = true,
    val splitSymbols: String = DEFAULT_SYMBOLS,
    /** how speech faster than normal is made: [Speedup.Method] id */
    val speedMethod: String = Speedup.Method.DEFAULT.id,
    /** [SymbolLevel] id */
    val symbolLevel: String = SymbolLevel.VOICE.id,
    /** the symbols read with [SymbolLevel.CHOSEN]; null: nothing was chosen yet, the same as [SymbolLevel.SOME] */
    val chosenSymbols: String? = null,
    /** with [SymbolLevel.CHOSEN]: also those that are not in the list to choose from (arrows, stars) */
    val otherSymbols: Boolean = true,
    /** [CapitalMode] id */
    val capitals: String = CapitalMode.NONE.id,
    /** how much higher a capital letter is said with [CapitalMode.PITCH], in percent */
    val capitalPitch: Int = 30,
    /** read common abbreviations in full (max -> maximum) */
    val expandAbbreviations: Boolean = false,
    /** the user's dictionary, JSON ([DictionaryEntry]) */
    val dictionary: String = "[]",
    /** the equalizer ([Equalizer]): on, preset id, and the custom gains in dB ("0,0,0,0,0") */
    val eqEnabled: Boolean = false,
    val eqPreset: String = Equalizer.Preset.CLARITY.id,
    val eqGains: String = "0,0,0,0,0",
    /** where the voice models run: [Processor] id */
    val processor: String = Processor.CPU.id,
    /** language -> extra pronunciation dictionary ([Dictionaries]) */
    val dictionaries: Map<String, DictionaryChoice> = emptyMap(),
) {
    fun dictionaryChoice(language: String) = dictionaries[language] ?: DictionaryChoice()

    fun voice(speakerId: String) = voices[speakerId] ?: VoiceSettings()
    fun usesVocos(speaker: String) = vocosForAll || voice(speaker).vocos

    val dictionaryEntries: List<DictionaryEntry> get() = DictionaryEntry.listFromJson(dictionary)

    companion object {
        const val DEFAULT_SYMBOLS = ".!?…;:"
        const val NOT_READ = "-"
    }
}

class Settings(private val context: Context, scope: CoroutineScope) {
    private object Keys {
        val autoSwitch = booleanPreferencesKey("auto_switch")
        val onlyAssigned = booleanPreferencesKey("only_assigned")
        val detectLanguages = booleanPreferencesKey("detect_languages")
        val vocosForAll = booleanPreferencesKey("vocos_for_all")
        val detectWords = intPreferencesKey("detect_words")
        val detectTexts = intPreferencesKey("detect_texts")
        val languageVoices = stringSetPreferencesKey("language_voices")  // "language=speakerId"
        val numbersScript = stringPreferencesKey("numbers_script")
        val emojiVoice = stringPreferencesKey("emoji_voice")
        val symbolsVoice = stringPreferencesKey("symbols_voice")
        val letterVoices = stringSetPreferencesKey("letter_voices")   // "Script=speakerId"
        val scriptVoices = stringSetPreferencesKey("script_voices")   // "Script=speakerId"
        val voices = stringSetPreferencesKey("voices")                // "speakerId=volume,pitch,rate,vocos,inflection"
        val extraScripts = stringPreferencesKey("extra_scripts")      // "Han,Arabic"
        val readEmoji = booleanPreferencesKey("read_emoji")
        val countRepeats = booleanPreferencesKey("count_repeats")
        val mathReading = booleanPreferencesKey("math_reading")
        val longNumbers = booleanPreferencesKey("long_numbers")
        val splitSentences = booleanPreferencesKey("split_sentences")
        val splitSymbols = stringPreferencesKey("split_symbols")
        val speedMethod = stringPreferencesKey("speed_method")
        val symbolLevel = stringPreferencesKey("symbol_level")
        val chosenSymbols = stringPreferencesKey("chosen_symbols")
        val otherSymbols = booleanPreferencesKey("other_symbols")
        val capitals = stringPreferencesKey("capitals")
        val capitalPitch = intPreferencesKey("capital_pitch")
        val expandAbbreviations = booleanPreferencesKey("expand_abbreviations")
        val dictionary = stringPreferencesKey("dictionary")
        val processor = stringPreferencesKey("processor")
        val eqEnabled = booleanPreferencesKey("eq_enabled")
        val eqPreset = stringPreferencesKey("eq_preset")
        val eqGains = stringPreferencesKey("eq_gains")
        fun dictionaryOn(lang: String) = booleanPreferencesKey("dictionary_${lang}_on")
        fun dictionaryEnabled(lang: String) = booleanPreferencesKey("dictionary_${lang}_enabled")
        fun dictionaryOff(lang: String) = stringSetPreferencesKey("dictionary_${lang}_off")
        fun dictionaryId(lang: String) = stringPreferencesKey("dictionary_${lang}_id")
        fun dictionaryPrefer(lang: String) = booleanPreferencesKey("dictionary_${lang}_prefer")
    }

    private val DICTIONARY = Regex("dictionary_([a-z]+)_on")

    private fun pairs(stored: Set<String>?): Map<String, String> = stored.orEmpty().mapNotNull {
        val eq = it.indexOf('='); if (eq > 0) it.substring(0, eq) to it.substring(eq + 1) else null
    }.toMap()

    private fun read(p: Preferences) = SettingsState(
        autoSwitch = p[Keys.autoSwitch] ?: true,
        scriptVoices = pairs(p[Keys.scriptVoices]),
        emojiVoice = p[Keys.emojiVoice] ?: "",
        symbolsVoice = p[Keys.symbolsVoice] ?: "",
        letterVoices = pairs(p[Keys.letterVoices]),
        detectLanguages = p[Keys.detectLanguages] ?: false,
        vocosForAll = p[Keys.vocosForAll] ?: false,
        detectWords = (p[Keys.detectWords] ?: Detector.SURE).coerceIn(50, 99),
        detectTexts = (p[Keys.detectTexts] ?: Detector.SURE).coerceIn(50, 99),
        languageVoices = pairs(p[Keys.languageVoices]),
        onlyAssigned = p[Keys.onlyAssigned] ?: false,
        numbersScript = p[Keys.numbersScript] ?: "",
        voices = (p[Keys.voices] ?: emptySet()).filter { '=' in it }
            .associate { it.substringBeforeLast('=') to VoiceSettings.of(it.substringAfterLast('=')) },
        extraScripts = (p[Keys.extraScripts] ?: "").split(',').filter { it.isNotBlank() },
        readEmoji = p[Keys.readEmoji] ?: true,
        countRepeats = p[Keys.countRepeats] ?: true,
        mathReading = p[Keys.mathReading] ?: true,
        longNumbers = p[Keys.longNumbers] ?: true,
        splitSentences = p[Keys.splitSentences] ?: true,
        splitSymbols = p[Keys.splitSymbols] ?: SettingsState.DEFAULT_SYMBOLS,
        speedMethod = p[Keys.speedMethod] ?: Speedup.Method.DEFAULT.id,
        symbolLevel = p[Keys.symbolLevel] ?: SymbolLevel.VOICE.id,
        chosenSymbols = p[Keys.chosenSymbols],
        otherSymbols = p[Keys.otherSymbols] ?: true,
        capitals = p[Keys.capitals] ?: CapitalMode.NONE.id,
        capitalPitch = p[Keys.capitalPitch] ?: 30,
        expandAbbreviations = p[Keys.expandAbbreviations] ?: false,
        dictionary = p[Keys.dictionary] ?: "[]",
        processor = p[Keys.processor] ?: Processor.CPU.id,
        eqEnabled = p[Keys.eqEnabled] ?: false,
        eqPreset = p[Keys.eqPreset] ?: Equalizer.Preset.CLARITY.id,
        eqGains = p[Keys.eqGains] ?: "0,0,0,0,0",
        dictionaries = p.asMap().keys.mapNotNull { DICTIONARY.matchEntire(it.name)?.groupValues?.get(1) }.sorted().associateWith { lang ->
            val id = p[Keys.dictionaryId(lang)] ?: ""
            // up to 1.7.0 "on" was false as well where no dictionary was installed, and then without an id
            val enabled = p[Keys.dictionaryEnabled(lang)] ?: (p[Keys.dictionaryOn(lang)] != false || id.isEmpty())
            DictionaryChoice(enabled, id, p[Keys.dictionaryPrefer(lang)] ?: false, p[Keys.dictionaryOff(lang)] ?: emptySet())
        },
    )

    val state: StateFlow<SettingsState> = context.dataStore.data.map(::read)
        .stateIn(scope, SharingStarted.Eagerly, runBlocking { read(context.dataStore.data.first()) })

    val current: SettingsState get() = state.value

    suspend fun setAutoSwitch(on: Boolean) = context.dataStore.edit { it[Keys.autoSwitch] = on }
    suspend fun setNumbersScript(script: String) = context.dataStore.edit { it[Keys.numbersScript] = script }
    suspend fun setEmojiVoice(speakerId: String) = context.dataStore.edit { it[Keys.emojiVoice] = speakerId }
    suspend fun setSymbolsVoice(speakerId: String) = context.dataStore.edit { it[Keys.symbolsVoice] = speakerId }
    suspend fun setLetterVoice(script: String, speakerId: String) = context.dataStore.edit { p ->
        val map = read(p).letterVoices - script + (if (speakerId.isEmpty()) emptyMap() else mapOf(script to speakerId))
        p[Keys.letterVoices] = map.map { "${it.key}=${it.value}" }.toSet()
    }
    suspend fun setVocosForAll(on: Boolean) = context.dataStore.edit { it[Keys.vocosForAll] = on }
    suspend fun setDetectLanguages(on: Boolean) = context.dataStore.edit { it[Keys.detectLanguages] = on }
    suspend fun setDetectWords(percent: Int) = context.dataStore.edit { it[Keys.detectWords] = percent }
    suspend fun setDetectTexts(percent: Int) = context.dataStore.edit { it[Keys.detectTexts] = percent }
    suspend fun setLanguageVoice(language: String, speakerId: String) = context.dataStore.edit { p ->
        val map = read(p).languageVoices - language + (if (speakerId.isEmpty()) emptyMap() else mapOf(language to speakerId))
        p[Keys.languageVoices] = map.map { "${it.key}=${it.value}" }.toSet()
    }
    suspend fun setOnlyAssigned(on: Boolean) = context.dataStore.edit { it[Keys.onlyAssigned] = on }
    suspend fun setCountRepeats(on: Boolean) = context.dataStore.edit { it[Keys.countRepeats] = on }
    suspend fun setReadEmoji(on: Boolean) = context.dataStore.edit { it[Keys.readEmoji] = on }
    suspend fun setMathReading(on: Boolean) = context.dataStore.edit { it[Keys.mathReading] = on }
    suspend fun setLongNumbers(on: Boolean) = context.dataStore.edit { it[Keys.longNumbers] = on }
    suspend fun setSplitSentences(on: Boolean) = context.dataStore.edit { it[Keys.splitSentences] = on }
    suspend fun setSplitSymbols(symbols: String) = context.dataStore.edit { it[Keys.splitSymbols] = symbols }
    suspend fun setSpeedMethod(id: String) = context.dataStore.edit { it[Keys.speedMethod] = id }
    suspend fun setSymbolLevel(id: String) = context.dataStore.edit { it[Keys.symbolLevel] = id }
    /** Read `sign` or not; `default` is what is read while nothing was chosen. */
    suspend fun chooseSymbol(sign: Char, on: Boolean, default: String) = context.dataStore.edit {
        val now = (it[Keys.chosenSymbols] ?: default).replace(sign.toString(), "")
        it[Keys.chosenSymbols] = if (on) now + sign else now
    }
    suspend fun setOtherSymbols(on: Boolean) = context.dataStore.edit { it[Keys.otherSymbols] = on }
    /** All the choices at once; null goes back to the default. */
    suspend fun setChosenSymbols(signs: String?, others: Boolean) = context.dataStore.edit {
        if (signs == null) it.remove(Keys.chosenSymbols) else it[Keys.chosenSymbols] = signs
        it[Keys.otherSymbols] = others
    }
    suspend fun setCapitals(id: String) = context.dataStore.edit { it[Keys.capitals] = id }
    suspend fun setCapitalPitch(percent: Int) = context.dataStore.edit { it[Keys.capitalPitch] = percent.coerceIn(0, 100) }
    suspend fun setExpandAbbreviations(on: Boolean) = context.dataStore.edit { it[Keys.expandAbbreviations] = on }
    suspend fun setDictionary(entries: List<DictionaryEntry>) =
        context.dataStore.edit { it[Keys.dictionary] = DictionaryEntry.listToJson(entries) }

    suspend fun setEqEnabled(on: Boolean) = context.dataStore.edit { it[Keys.eqEnabled] = on }
    suspend fun setEqPreset(id: String) = context.dataStore.edit { it[Keys.eqPreset] = id }
    suspend fun setEqGains(gains: IntArray) = context.dataStore.edit { it[Keys.eqGains] = gains.joinToString(",") }
    suspend fun setProcessor(id: String) = context.dataStore.edit { it[Keys.processor] = id }
    suspend fun setDictionaryChoice(language: String, choice: DictionaryChoice) = context.dataStore.edit {
        it[Keys.dictionaryOn(language)] = choice.enabled
        it[Keys.dictionaryEnabled(language)] = choice.enabled
        it[Keys.dictionaryOff(language)] = choice.off
        it[Keys.dictionaryId(language)] = choice.id
        it[Keys.dictionaryPrefer(language)] = choice.prefer
    }

    suspend fun setScriptVoice(script: String, speakerId: String?) = context.dataStore.edit { p ->
        val map = read(p).scriptVoices.toMutableMap()
        if (speakerId.isNullOrEmpty()) map.remove(script) else map[script] = speakerId
        p[Keys.scriptVoices] = map.map { "${it.key}=${it.value}" }.toSet()
    }

    suspend fun changeVoice(speakerId: String, change: (VoiceSettings) -> VoiceSettings) = context.dataStore.edit { p ->
        val all = read(p).voices
        val new = change(all[speakerId] ?: VoiceSettings()).checked()
        p[Keys.voices] = (if (new == VoiceSettings()) all - speakerId else all + (speakerId to new)).map { "${it.key}=${it.value.toText()}" }.toSet()
    }

    suspend fun addScript(script: String) = context.dataStore.edit { p ->
        val list = read(p).extraScripts
        if (script !in list) p[Keys.extraScripts] = (list + script).joinToString(",")
    }

    suspend fun removeScript(script: String) = context.dataStore.edit { p ->
        p[Keys.extraScripts] = (read(p).extraScripts - script).joinToString(",")
        if (p[Keys.numbersScript] == script) p[Keys.numbersScript] = ""
        p[Keys.letterVoices] = (read(p).letterVoices - script).map { "${it.key}=${it.value}" }.toSet()
        val map = read(p).scriptVoices - script
        p[Keys.scriptVoices] = map.map { "${it.key}=${it.value}" }.toSet()
    }
}
