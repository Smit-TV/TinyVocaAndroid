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

    /** The voice an app gets when it asks only for a language. */
    fun defaultVoice(language: String, installed: List<Speaker> = installedSpeakers()): Speaker? {
        val script = TextPrep.scriptOfLanguage(language)
        if (script != null) voiceForScript(script, installed)?.takeIf { language(it) == language }?.let { return it }
        return installed.firstOrNull { language(it) == language }
    }

    /**
     * Speak `text` with `voice` (or the language's default); audio goes to `onAudio` piece by piece.
     * Returns false if stopped.
     */
    fun speak(text: String, voice: Speaker, rate: Float, pitch: Float, volume: Float, cancelled: () -> Boolean,
              onAudio: (ByteArray) -> Boolean): Boolean {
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
            fun pick(script: String?): Speaker = when {
                script == null || script == mainScript -> main
                else -> chosen(script) ?: (if (bilingual && script == "Latin") main else voiceForScript(script, installed)) ?: main
            }
            TextPrep.splitByScript(text) { a, b -> pick(a) == pick(b) }.map { (script, chunk) -> pick(script) to chunk }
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
                clean = TextPrep.emoji(context, clean, lang, s.readEmoji)
                clean = TextRules.symbols(context, clean, lang, level).trim()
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
                val ok = try {
                    engine.speak(piece, speaker, options, cancelled) { pcm ->
                        // a short pause between pieces, as between sentences
                        if (!first && !onAudio(Engine.silence((120 / rate.coerceAtLeast(1f)).toInt()))) false
                        else { first = false; onAudio(pcm) }
                    }
                } catch (e: Exception) {
                    // One piece the front end cannot read must not silence the rest of the text.
                    android.util.Log.w("TinyVocaFast", "could not read \"$piece\" with ${speaker.id}", e)
                    true
                }
                if (!ok) return false
            }
        }
        return true
    }
}
