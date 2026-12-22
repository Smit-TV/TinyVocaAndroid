package org.tinyvoca.fast

import android.content.Context

/**
 * What to say with which voice: the settings applied to a text. With automatic language switching,
 * each writing system is read by its own voice (the one chosen in the settings, else the first
 * installed voice of a language written in it); emoji are named or dropped; long text is split
 * into sentences so the first one is heard sooner.
 */
class Speech(private val context: Context, private val store: VoiceStore, private val engine: Engine,
             private val settings: Settings) {

    fun installedSpeakers(): List<Speaker> =
        store.catalog.packages.values.filter { !it.hidden && store.isInstalled(it.id) && requirementsMet(it) }.flatMap { it.speakers }

    private fun requirementsMet(p: VoicePackage) = p.requires.all { store.isInstalled(it) }

    fun language(s: Speaker): String = store.catalog.packages[s.packageId]?.language ?: "en"

    fun locale(s: Speaker): String = store.catalog.packages[s.packageId]?.locale ?: "en-US"

    /** The voice for a script: the one chosen in the settings, else the first installed voice of a language written in it. */
    fun voiceForScript(script: String, installed: List<Speaker> = installedSpeakers()): Speaker? {
        settings.current.scriptVoices[script]?.let { id -> installed.firstOrNull { it.id == id }?.let { return it } }
        val languages = TextPrep.SCRIPT_LANGUAGES[script] ?: return null
        for (l in languages) installed.firstOrNull { language(it) == l }?.let { return it }
        return null
    }

    private fun inCountry(s: Speaker, country: String): Boolean {
        val l = java.util.Locale.forLanguageTag(locale(s))
        return country.equals(l.country, true) || runCatching { country.equals(l.isO3Country, true) }.getOrDefault(false)
    }

    /** The voice an app gets when it asks only for a language, and maybe a country (Portuguese has voices of two). */
    fun defaultVoice(language: String, installed: List<Speaker> = installedSpeakers(), country: String? = null): Speaker? {
        val code = if (language == "iw") "he" else language  // the old code, which Java's Locale still gives for Hebrew
        val all = installed.filter { language(it) == code }
        val voices = all.filter { !country.isNullOrEmpty() && inCountry(it, country) }.ifEmpty { all }
        val script = TextPrep.scriptOfLanguage(code)
        if (script != null) voiceForScript(script, installed)?.takeIf { it in voices }?.let { return it }
        return voices.firstOrNull()
    }

    /**
     * Speak the text with `voice` (or the language's default); audio goes to `onAudio` piece by piece.
     * Returns false if stopped.
     */
    fun speak(original: String, voice: Speaker, rate: Float, pitch: Float, volume: Float, cancelled: () -> Boolean,
              onAudio: (ByteArray) -> Boolean): Boolean {
        val text = TextPrep.plainLetters(original)
        val s = settings.current
        val installed = installedSpeakers()
        // A voice chosen in the settings for a script wins over the one the app asked for: Android
        // always passes a fixed voice (the one picked when the app connected), even for that script.
        fun chosen(script: String?): Speaker? =
            script?.let { s.scriptVoices[it] }?.let { id -> installed.firstOrNull { it.id == id } }
        val main = chosen(TextPrep.scriptOfLanguage(language(voice))) ?: voice
        val mainScript = TextPrep.scriptOfLanguage(language(main))
        val bilingual = store.catalog.packages[main.packageId]?.bilingual == true
        val runs: List<Pair<Speaker, String>> = if (s.autoSwitch) {
            // Japanese is written in kana and Chinese characters together: where there is kana, its voice reads both.
            val kana = language(main) == "ja" || text.any { it in '\u3040'..'\u30ff' }
            fun pick(script: String?): Speaker = when {
                script == "Han" && kana -> pick("Kana")
                script == null || script == mainScript -> main
                else -> chosen(script) ?: (if (bilingual && script == "Latin") main else voiceForScript(script, installed)) ?: main
            }
            // Kazakh shares its alphabet with Russian: told apart only when there is a Kazakh voice to read it.
            val kazakh = if (installed.any { language(it) == "kk" }) language(main) == "kk" else null
            TextPrep.splitByScript(text, kazakh) { a, b -> pick(a) == pick(b) }.map { (script, chunk) -> pick(script) to chunk }
        } else {
            listOf(main to text)
        }
        var first = true
        val single = text.trim().length == 1
        val level = SymbolLevel.of(s.symbolLevel)
        val capitals = CapitalMode.of(s.capitals)
        for ((speaker, chunk) in runs) {
            if (BuildConfig.DEBUG) android.util.Log.d("TinyVoca", "run ${speaker.id}: ${chunk.take(40)}")
            val lang = language(speaker)
            // (piece, read as a single character)
            // a single character the user's dictionary replaces is read as the replacement
            val replaced = if (single) TextRules.words(chunk, s.dictionary, false).takeIf { it != chunk } else null
            val pieces: List<Pair<String, Boolean>> = if (single && replaced == null) {
                val name = TextRules.symbolName(context, chunk, lang)
                when {
                    name != null -> listOf(name to false)
                    capitals == CapitalMode.SAY && TextRules.isCapitalLetter(chunk) ->
                        listOf(TextRules.capitalWord(lang) to false, chunk.trim() to true)
                    else -> listOf(TextPrep.emoji(context, chunk, lang, s.readEmoji).trim() to true)
                }
            } else {
                var clean = replaced ?: TextRules.words(chunk, s.dictionary, s.expandAbbreviations)
                clean = TextPrep.emoji(context, clean, lang, s.readEmoji, keepSigns = level == SymbolLevel.SOME || level == SymbolLevel.ALL)
                clean = TextRules.symbols(context, clean, lang, level) { with, without -> engine.reads(with, without, speaker) }.trim()
                if (!s.longNumbers) clean = TextRules.digitByDigit(clean)
                (if (s.splitSentences) TextPrep.splitSentences(clean, s.splitSymbols).let { if (first) TextPrep.splitFirstClause(it) else it }
                    else listOf(clean)).map { it to false }
            }.filter { it.first.isNotBlank() }
            val capitalPitch = if (single && capitals == CapitalMode.PITCH && TextRules.isCapitalLetter(chunk))
                1f + s.capitalPitch / 100f else 1f
            for ((piece, character) in pieces) {
                if (cancelled()) return false
                if (BuildConfig.DEBUG) android.util.Log.d("TinyVoca", "piece ${speaker.id} char=$character x${"%.2f".format(capitalPitch)}: $piece")
                val options = Engine.Options(rate, pitch * (if (character) capitalPitch else 1f), volume, whole = !s.splitSentences,
                    firstPiece = first, characterMode = character, speedMethod = Speedup.Method.of(s.speedMethod))
                var heard = false
                fun say(what: String, who: Speaker): Boolean = try {
                    engine.speak(readable(what, who), who, options, cancelled) { pcm ->
                        heard = true
                        // a short pause between pieces, as between sentences
                        if (!first && !onAudio(Engine.silence((120 / rate.coerceAtLeast(1f)).toInt()))) false
                        else { first = false; onAudio(pcm) }
                    }
                } catch (e: Exception) {
                    // One piece the front end cannot read must not silence the rest of the text.
                    android.util.Log.w("TinyVocaFast", "could not read \"$what\" with ${who.id}", e)
                    true
                }
                var ok = say(piece, speaker)
                if (ok && !heard && piece.any { it.isLetterOrDigit() }) {
                    // Words were asked for and none came: another voice reads them.
                    val other = installed.firstOrNull { it.packageId != speaker.packageId && language(it) == lang }
                        ?: main.takeIf { it.packageId != speaker.packageId }
                        ?: installed.firstOrNull { it.packageId != speaker.packageId }
                    if (other != null) ok = say(piece, other)
                    if (ok && !heard) android.util.Log.w("TinyVocaFast", "no voice could read \"$piece\"")
                }
                if (!ok) return false
            }
        }
        return true
    }

    /**
     * `text` as `speaker` can read it. Words of an alphabet that has no voice of its own go to a voice of another
     * one, and some front ends leave such words out; those are written in the voice's own alphabet, by sound.
     */
    private fun readable(text: String, speaker: Speaker): String {
        val script = TextPrep.scriptOfLanguage(language(speaker))
        val foreign = TextPrep.foreignWords(text, script)
        if (foreign.isEmpty()) return text
        return TextPrep.replaceWords(text, engine.unread(foreign, speaker)) { Transliteration.into(it, script) }
    }
}
