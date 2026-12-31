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

    /** Those of `installed` that may read without being asked for: all, or with [SettingsState.onlyAssigned] only the ones chosen for an alphabet. */
    private fun usable(installed: List<Speaker>): List<Speaker> {
        val s = settings.current
        return if (s.onlyAssigned) s.scriptVoices.values.toSet().let { assigned -> installed.filter { it.id in assigned } } else installed
    }

    /** The voice for a script: the one chosen in the settings, else the first of `installed` for a language written in it. */
    fun voiceForScript(script: String, installed: List<Speaker> = usable(installedSpeakers())): Speaker? {
        settings.current.scriptVoices[script]?.let { id -> installed.firstOrNull { it.id == id }?.let { return it } }
        val languages = TextPrep.SCRIPT_LANGUAGES[script] ?: return null
        for (l in languages) installed.firstOrNull { language(it) == l }?.let { return it }
        return null
    }

    @Volatile private var detector: Detector? = null

    /** The language detector, when it is turned on and here. */
    private fun detector(): Detector? {
        val s = settings.current
        if (!s.autoSwitch || !s.detectLanguages || !store.isInstalled(Detector.PACKAGE.id)) return null
        detector?.let { return it }
        return runCatching { Detector.load(store.dir(Detector.PACKAGE.id)) }.onFailure { Logs.problem("The language detector cannot be read", it) }.getOrNull()?.also { detector = it }
    }

    /** Who reads a language when it is detected: the voice chosen for it, else that of its alphabet, if it speaks the language, else the first one. Null: nobody. */
    fun voiceForLanguage(language: String, installed: List<Speaker> = installedSpeakers()): Speaker? {
        val s = settings.current
        val voices = installed.filter { language(it) == language }
        // Kazakh may have its place among the alphabets: that is where its voice is chosen then
        val chosen = s.languageVoices[language].takeIf { language != "kk" || TextPrep.KAZAKH !in s.extraScripts }
        if (chosen == SettingsState.NOT_READ) return null
        voices.firstOrNull { it.id == chosen }?.let { return it }
        return TextPrep.scriptsOfLanguage(language).firstNotNullOfOrNull { script -> voices.firstOrNull { it.id == s.scriptVoices[script] } } ?: usable(voices).firstOrNull()
    }

    /** The languages with an installed voice that share their alphabet with another one of those, by alphabet: those that [Detector] can tell apart. */
    fun sharedLanguages(installed: List<Speaker> = installedSpeakers()): Map<String, List<String>> {
        val here = installed.map { language(it) }.distinct()
        return DETECTED_SCRIPTS.associateWith { script -> here.filter { it in TextPrep.SCRIPT_LANGUAGES.getValue(script) && Detector.LANGUAGES.contains(it) } }
            .filterValues { it.size > 1 }
    }

    /** The voices that read the languages told apart, for them to be loaded before they are needed. */
    fun detectedVoices(): List<Speaker> {
        if (detector() == null) return emptyList()
        val installed = installedSpeakers()
        return sharedLanguages(installed).values.flatten().distinct().mapNotNull { voiceForLanguage(it, installed) }
    }

    /** `runs` with the parts in another language of the same alphabet given to the voice of that language. What is not surely in another one stays as it is. */
    private fun byLanguage(runs: List<Pair<Speaker, String>>, installed: List<Speaker>): List<Pair<Speaker, String>> {
        val detector = detector() ?: return runs
        val shared = sharedLanguages(installed)
        val voices = HashMap<String, Speaker?>()
        class Chunk(val speaker: Speaker, val text: String, val script: String?) {
            val usual = language(speaker)
            val languages = shared[script].orEmpty().filter { l -> l == usual || voices.getOrPut(l) { voiceForLanguage(l, installed) } != null }
            val parts = if (languages.size > 1 && usual in languages) TextPrep.sentences(text) else emptyList()
            val plain = parts.map { TextPrep.only(it, script!!) }
            val found = plain.map { p -> if (p.length < 2) null else detector.language(p, languages, settings.current.detectWords, settings.current.detectTexts) }
        }
        val chunks = runs.map { (speaker, text) -> Chunk(speaker, text, TextPrep.mostLettersIn(text)) }
        val out = ArrayList<Pair<Speaker, String>>()
        for (c in chunks) {
            if (c.parts.isEmpty()) { out += c.speaker to c.text; continue }
            // "OK." among German sentences: what is not sure goes with most of the text, unless it looks more like the usual language
            val most = chunks.filter { it.script == c.script }.flatMap { k -> k.found.zip(k.plain).filter { it.first != null } }
                .groupBy({ it.first!! }, { it.second.length }).maxByOrNull { it.value.sum() }?.key?.takeIf { it in c.languages && it != c.usual }
            val spoken = ArrayList<String>()
            for (i in c.parts.indices) spoken +=
                if (c.plain[i].length < 2) spoken.lastOrNull() ?: c.found.firstOrNull { it != null } ?: c.usual  // "z." of "z. B."
                else c.found[i] ?: most?.takeIf { m -> detector.likelihood(c.plain[i], listOf(m, c.usual)).let { it.getValue(m) > it.getValue(c.usual) } } ?: c.usual
            var from = 0
            for (i in c.parts.indices) if (i == c.parts.lastIndex || spoken[i + 1] != spoken[i]) {
                out += (if (spoken[i] == c.usual) c.speaker else voices.getValue(spoken[i])!!) to c.parts.subList(from, i + 1).joinToString("").trim()
                from = i + 1
            }
        }
        return out.filter { it.second.isNotEmpty() }
    }

    private fun inCountry(s: Speaker, country: String): Boolean {
        val l = java.util.Locale.forLanguageTag(locale(s))
        return country.equals(l.country, true) || runCatching { country.equals(l.isO3Country, true) }.getOrDefault(false)
    }

    /** The voice an app gets when it asks only for a language, and maybe a country (Portuguese has voices of two). */
    fun defaultVoice(language: String, installed: List<Speaker> = installedSpeakers(), country: String? = null): Speaker? {
        val code = currentCode(language)
        val all = installed.filter { language(it) == code }
        val voices = all.filter { !country.isNullOrEmpty() && inCountry(it, country) }.ifEmpty { all }
        val script = TextPrep.scriptOfLanguage(code)
        if (script != null) voiceForScript(script, usable(installed))?.let {
            if (it in voices) return it
            // Only assigned voices: another one that reads this alphabet, as the Japanese voice does for Chinese.
            // Where there is none, the language still gets its first voice: a phone that is asked to speak must not be silent.
            if (settings.current.onlyAssigned && usable(voices).isEmpty()) return it
        }
        usable(voices).firstOrNull()?.let { return it }
        return voices.firstOrNull()
    }

    /**
     * Who speaks for the language of the phone when no voice of it is installed: a screen reader that hears "not supported" drops the
     * engine, and the phone is silent. The voice that reads the alphabet of the language, else any.
     */
    fun standIn(installed: List<Speaker> = installedSpeakers(), language: String = java.util.Locale.getDefault().language): Speaker? =
        TextPrep.scriptOfLanguage(currentCode(language))?.let { voiceForScript(it, usable(installed)) } ?: usable(installed).firstOrNull() ?: installed.firstOrNull()

    /**
     * The voice that reads for `voice`: a voice chosen in the settings for a script wins over the one the app asked for.
     * Android always passes a fixed voice (the one picked when the app connected), even for that script.
     */
    fun reader(voice: Speaker, installed: List<Speaker> = installedSpeakers()): Speaker =
        settings.current.scriptVoices[TextPrep.scriptOfLanguage(language(voice))]
            ?.let { id -> installed.firstOrNull { it.id == id } } ?: voice

    /** Which voice reads which part of `text`, for an app that asked for `voice`. */
    internal fun runs(text: String, voice: Speaker, exactly: Boolean = false): List<Pair<Speaker, String>> {
        val s = settings.current
        val all = installedSpeakers()
        val main = if (exactly) voice else reader(voice, all)
        if (!s.autoSwitch) return listOf(main to text)
        val installed = usable(all).let { if (main in it) it else it + main }
        val mainScript = TextPrep.scriptOfLanguage(language(main))
        val bilingual = store.catalog.packages[main.packageId]?.bilingual == true
        fun chosen(script: String): Speaker? = s.scriptVoices[script]?.let { id -> installed.firstOrNull { it.id == id } }
        // Japanese is written in kana and Chinese characters together: where there is kana, its voice reads both.
        // Without a Japanese voice the characters go to the Chinese one, and only the kana are left out.
        val japanese = if (language(main) == "ja") main else if (text.any { TextPrep.scriptOf(it.code) == "Kana" }) voiceForScript("Kana", installed) else null
        // With the languages told apart, the words with letters of Kazakh go to the voice that also gets the other Kazakh text, or to none.
        val detected = detector() != null
        val kazakhVoice = if (detected && language(main) != "kk") voiceForLanguage("kk", all) else null
        fun pick(script: String?): Speaker = when {
            script == TextPrep.KAZAKH && kazakhVoice != null -> kazakhVoice
            script == "Han" && japanese != null -> japanese
            script == null || script == mainScript -> main
            else -> chosen(script) ?: (if (bilingual && script == "Latin") main else voiceForScript(script, installed)) ?: main
        }
        // Kazakh shares its alphabet with Russian: told apart only when there is a Kazakh voice to read it.
        val kazakh = if (language(main) == "kk") true else if (if (detected) kazakhVoice != null else installed.any { language(it) == "kk" }) false else null
        // "і" is a letter of Belarusian too: it means Kazakh only where the other Cyrillic text isn't read in Belarusian.
        val sharesI = kazakh == false && language(pick("Cyrillic")) in TextPrep.HAVE_I
        var runs = TextPrep.splitByScript(text, kazakh, sharesI) { a, b -> pick(a) == pick(b) }.map { (script, chunk) -> pick(script) to chunk }
        if (exactly) return runs
        fun byId(id: String) = all.firstOrNull { it.id == id }
        TextPrep.loneLetter(text)?.let { script ->
            val kazakhLetter = script == "Cyrillic" && (mainScript == TextPrep.KAZAKH || TextPrep.isKazakhLetter(text))
            (s.letterVoices[TextPrep.KAZAKH].takeIf { kazakhLetter } ?: s.letterVoices[script])?.let(::byId)?.let { return listOf(it to text.trim()) }
        }
        runs = byLanguage(runs, all)
        val numbers = s.numbersScript.takeIf { it.isNotEmpty() }?.let { if (it == mainScript) main else voiceForScript(it, installed) }
        val symbols = byId(s.symbolsVoice)
        val emoji = byId(s.emojiVoice).takeIf { s.readEmoji }
        var parts = runs.map { Part(it.first, it.second) }
        if (emoji != null || symbols != null) {
            val table = TextPrep.emojiNames(context, language(main))
            // a sign of the keyboard, though it has a name among the emoji too
            fun sign(c: Char) = TextRules.isNamed(context, c, language(main))
            if (symbols != null) {
                val level = SymbolLevel.of(s.symbolLevel)
                val chosenSigns = TextRules.chosen(context, s)
                parts = parts.flatMap { part ->
                    TextPrep.cutSymbols(part.text) { c -> level != SymbolLevel.VOICE && TextRules.isSaid(context, c, language(symbols), level, chosenSigns) }
                        .map { (cut, piece) -> if (cut && TextPrep.cutEmoji(piece, table, ::sign).none { it.first }) Part(symbols, piece, true) else Part(part.speaker, piece) }
                }
            }
            if (emoji != null) parts = parts.flatMap { part ->
                if (part.done) listOf(part) else TextPrep.cutEmoji(part.text, table, ::sign).map { (cut, piece) -> if (cut) Part(emoji, piece, true) else Part(part.speaker, piece) }
            }
        }
        if (numbers != null) parts = parts.flatMap { part ->
            if (part.done || part.speaker == numbers) listOf(part)
            else TextPrep.cutNumbers(part.text).map { (isNumber, piece) -> if (isNumber) Part(numbers, piece) else Part(part.speaker, piece) }
        }
        val out = ArrayList<Pair<Speaker, String>>()
        for (part in parts) {
            val last = out.lastOrNull()
            if (last?.first == part.speaker) out[out.lastIndex] = last.first to "${last.second} ${part.text}" else out += part.speaker to part.text
        }
        return out
    }

    /** `done`: emoji or symbols, which are not cut any further. */
    private class Part(val speaker: Speaker, val text: String, val done: Boolean = false)

    /**
     * Speak the text with `voice` (or the language's default); audio goes to `onAudio` piece by piece.
     * Every voice speaks with the volume, pitch and rate the user gave it, on top of those asked for. `exactly`: `voice`
     * itself is to be heard, also when another one is chosen for its alphabet. Returns false if stopped.
     */
    fun speak(original: String, voice: Speaker, rate: Float, pitch: Float, volume: Float, cancelled: () -> Boolean,
              interrupt: Interrupt? = null, exactly: Boolean = false, onAudio: (ByteArray) -> Boolean): Boolean {
        val text = TextPrep.plainLetters(original)
        val s = settings.current
        val installed = installedSpeakers()
        val main = if (exactly) voice else reader(voice, installed)
        val runs = runs(text, voice, exactly)
        var first = true
        val single = text.trim().length == 1
        val level = SymbolLevel.of(s.symbolLevel)
        val capitals = CapitalMode.of(s.capitals)
        for ((n, run) in runs.withIndex()) {
            val (speaker, written) = run
            // The user's dictionary may have words for it; what is still in another alphabet is left out.
            val known = TextRules.words(written, s.dictionary, false)
            val own = TextPrep.ownText(known, TextPrep.scriptOfLanguage(language(speaker)))
            val chunk = if (own == known) written else own
            val dictionary = if (own == known) s.dictionary else "[]"  // its words are in already
            if (chunk.isBlank()) continue
            if (BuildConfig.DEBUG) android.util.Log.d("TinyVoca", "run ${speaker.id}: ${chunk.take(40)}")
            val lang = language(speaker)
            // (piece, read as a single character)
            // a single character the user's dictionary replaces is read as the replacement
            val replaced = if (single) TextRules.words(chunk, dictionary, false).takeIf { it != chunk } else null
            val pieces: List<Pair<String, Boolean>> = if (single && replaced == null) {
                val name = TextRules.symbolName(context, chunk, lang)
                when {
                    name != null -> listOf(name to false)
                    capitals == CapitalMode.SAY && TextRules.isCapitalLetter(chunk) ->
                        listOf(TextRules.capitalWord(lang) to false, chunk.trim() to true)
                    else -> listOf(TextPrep.emoji(context, chunk, lang, s.readEmoji).trim() to true)
                }
            } else {
                val repeats = if (s.countRepeats) Repeats() else null
                val chosenSigns = TextRules.chosen(context, s)
                var clean = replaced ?: TextPrep.breakList(TextRules.words(chunk, dictionary, s.expandAbbreviations))
                if (repeats != null) clean = TextRules.countSigns(context, clean, lang, level, chosenSigns, repeats) { with, without -> engine.reads(with, without, speaker) }
                if (replaced == null) clean = engine.formulas(clean, speaker)
                clean = TextPrep.emoji(context, clean, lang, s.readEmoji, keepSigns = level != SymbolLevel.VOICE && level != SymbolLevel.NONE, repeats)
                clean = TextRules.symbols(context, clean, lang, level, chosenSigns) { with, without -> engine.reads(with, without, speaker) }.trim()
                if (repeats != null) clean = repeats.words(clean)
                if (!s.longNumbers) clean = TextRules.digitByDigit(clean)
                (if (s.splitSentences) TextPrep.splitSentences(clean, s.splitSymbols).let { if (first) TextPrep.splitFirstClause(it) else it }
                    .let { if (lang == "ar") TextPrep.splitArabic(it, first) else if (first) TextPrep.splitLongStart(it) else it }
                    else TextPrep.splitLines(clean)).map { it to false }
            }.filter { it.first.isNotBlank() }.let { all ->
                // "встреча в" of "встреча в 10:30", whose number another voice reads: the front end must not take "в" for a letter
                if (lang == "ru" && all.isNotEmpty() && TextPrep.goesOn(written, runs.getOrNull(n - 1)?.second, runs.getOrNull(n + 1)?.second))
                    all.dropLast(1) + all.last().let { (piece, character) -> piece + TextPrep.GOES_ON to character } else all
            }
            val capitalPitch = if (single && capitals == CapitalMode.PITCH && TextRules.isCapitalLetter(chunk))
                1f + s.capitalPitch / 100f else 1f
            for ((piece, character) in pieces) {
                if (cancelled()) return false
                if (BuildConfig.DEBUG) android.util.Log.d("TinyVoca", "piece ${speaker.id} char=$character x${"%.2f".format(capitalPitch)}: $piece")
                var heard = false
                fun say(what: String, who: Speaker): Boolean = try {
                    val own = s.voice(who.id)
                    val itsRate = rate * own.rate / 100f
                    val options = Engine.Options(itsRate, pitch * own.pitch / 100f * (if (character) capitalPitch else 1f), volume * own.volume / 100f,
                        whole = !s.splitSentences, firstPiece = first, characterMode = character, speedMethod = Speedup.Method.of(s.speedMethod), vocos = s.usesVocos(who.id), inflection = own.inflection / 100f)
                    engine.speak(readable(what, who), who, options, cancelled, interrupt, onMore = onAudio) { pcm ->
                        heard = true
                        // a short pause between pieces, as between sentences
                        if (!first && !onAudio(Engine.silence((120 / itsRate.coerceAtLeast(1f)).toInt()))) false
                        else { first = false; onAudio(pcm) }
                    }
                } catch (e: Exception) {
                    // One piece the front end cannot read must not silence the rest of the text.
                    Logs.problem("${who.packageId} could not read a piece of ${what.length} characters", e)
                    true
                }
                var ok = say(piece, speaker)
                if (ok && !heard && piece.any { it.isLetterOrDigit() }) {
                    // Words were asked for and none came: another voice reads them.
                    val usable = usable(installed)
                    val other = usable.firstOrNull { it.packageId != speaker.packageId && language(it) == lang }
                        ?: main.takeIf { it.packageId != speaker.packageId }
                        ?: usable.firstOrNull { it.packageId != speaker.packageId }
                    if (other != null) ok = say(piece, other)
                    if (ok && !heard) Logs.problem("No voice could read a piece of ${piece.length} characters")
                }
                if (!ok) return false
            }
        }
        return true
    }

    /**
     * Do once what the first text of its kind would wait for: the tables of the symbols and emoji, and Android's for
     * writing words in another alphabet.
     */
    fun warmUp(voice: Speaker) {
        runCatching {
            val lang = language(voice)
            val script = TextPrep.scriptOfLanguage(lang)
            TextPrep.splitByScript("Aa Яя 1") { _, _ -> true }
            TextPrep.emojiNames(context, lang)
            detector()?.run("a")
            val level = SymbolLevel.of(settings.current.symbolLevel)
            TextRules.symbols(context, engine.formulas("2 + 2 = 4 (5%)", voice), lang, level, TextRules.chosen(context, settings.current)) { with, without -> engine.reads(with, without, voice) }
            if (script != "Latin") Transliteration.into("A", script)
        }
    }

    /**
     * `text` as `speaker` can read it. Words in Latin letters (the other alphabets were left out, [TextPrep.ownText]) go to
     * a voice of another alphabet when there is none for them, and some front ends leave such words out; those are written
     * in the voice's own alphabet, by sound.
     */
    private fun readable(text: String, speaker: Speaker): String {
        val script = TextPrep.scriptOfLanguage(language(speaker))
        val foreign = TextPrep.foreignWords(text, script)
        if (foreign.isEmpty()) return text
        return TextPrep.replaceWords(text, engine.unread(foreign, speaker)) { Transliteration.into(it, script) }
    }

    private companion object {
        /** Not Chinese characters and kana: which voice reads them is settled by the kana ([runs]). */
        val DETECTED_SCRIPTS = listOf("Latin", "Cyrillic", "Arabic", "Devanagari")
    }
}
