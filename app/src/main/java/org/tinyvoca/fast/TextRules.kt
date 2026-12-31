package org.tinyvoca.fast

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject

/** How much punctuation and how many symbols are spoken, as in screen readers. */
enum class SymbolLevel(val id: String, val label: Int) {
    VOICE("voice", R.string.symbols_voice),   // the text as it is: the voice's own front end decides
    NONE("none", R.string.symbols_none),
    SOME("some", R.string.symbols_some),      // @ # % & * … by name, punctuation only as pauses
    ALL("all", R.string.symbols_all),         // punctuation by name too
    CHOSEN("chosen", R.string.symbols_chosen);  // those the user chose, by name; the others are not said ([ChosenSymbols])
    companion object { fun of(id: String) = entries.firstOrNull { it.id == id } ?: VOICE }
}

/** The symbols read by name with [SymbolLevel.CHOSEN]: of the `listed` ones those in `signs`; with `others` arrows, stars and so on too. */
class ChosenSymbols(val signs: Set<Char>, val others: Boolean, private val listed: Set<Char>) {
    fun has(c: Char, punctuation: Boolean): Boolean = TextRules.listed(c, listed)?.let { it in signs } ?: (others && !punctuation)
}

/** What happens when a single capital letter is read (moving by character). */
enum class CapitalMode(val id: String, val label: Int) {
    NONE("none", R.string.capitals_none),
    PITCH("pitch", R.string.capitals_pitch),
    SAY("say", R.string.capitals_say);
    companion object { fun of(id: String) = entries.firstOrNull { it.id == id } ?: NONE }
}

/** One entry of the user's pronunciation dictionary: `from` is read as `to`. */
data class DictionaryEntry(val from: String, val to: String, val matchCase: Boolean = false, val wholeWord: Boolean = true) {
    fun toJson(): JSONObject = JSONObject().put("from", from).put("to", to).put("case", matchCase).put("word", wholeWord)

    companion object {
        fun listFromJson(text: String): List<DictionaryEntry> = runCatching {
            val a = JSONArray(text)
            (0 until a.length()).map { i ->
                val o = a.getJSONObject(i)
                DictionaryEntry(o.getString("from"), o.optString("to"), o.optBoolean("case"), o.optBoolean("word", true))
            }
        }.getOrDefault(emptyList())

        fun listToJson(list: List<DictionaryEntry>): String = JSONArray().apply { list.forEach { put(it.toJson()) } }.toString()
    }
}

object TextRules {
    // ---- symbols ----

    class Symbol(val name: String, val punctuation: Boolean)
    private val tables = HashMap<String, Map<Char, Symbol>>()

    private fun table(context: Context, language: String): Map<Char, Symbol> = synchronized(tables) {
        tables.getOrPut(language) {
            val map = HashMap<Char, Symbol>()
            // arrows, mathematical and other signs are named among the emoji; the symbols' own names come after them
            for ((sign, name) in TextPrep.emojiNames(context, language)) if (sign.length == 1) map[sign[0]] = Symbol(name, false)
            val file = if (context.assets.list("symbols")?.contains("$language.tsv") == true) "symbols/$language.tsv" else "symbols/en.tsv"
            context.assets.open(file).bufferedReader().useLines { lines ->
                for (line in lines) {
                    val f = line.split('\t')
                    if (f.size >= 3 && f[0].length == 1) map[f[0][0]] = Symbol(f[1], f[2] == "all")
                }
            }
            map
        }
    }

    /** Memory is low: keep only the names for `language`; the others are read from the app again when needed. */
    fun forgetOthers(language: String) {
        synchronized(tables) { tables.keys.retainAll(setOf(language)) }
        TextPrep.forgetOthers(language)
    }

    private var listing: List<Pair<Char, Boolean>>? = null

    /** The symbols one can choose, and whether each is read with [SymbolLevel.SOME], which is what the choice begins with. */
    fun choices(context: Context): List<Pair<Char, Boolean>> = synchronized(tables) {
        listing ?: context.assets.open("symbols/en.tsv").bufferedReader().readLines().map { it.split('\t') }
            .filter { it.size >= 3 && it[0].length == 1 && it[0][0] !in INSIDE }.map { it[0][0] to (it[2] != "all") }.also { listing = it }
    }

    /** What `s` says is read; null when it is not up to the user's choice. */
    fun chosen(context: Context, s: SettingsState): ChosenSymbols? {
        if (SymbolLevel.of(s.symbolLevel) != SymbolLevel.CHOSEN) return null
        val choices = choices(context)
        val signs = s.chosenSymbols?.toSet() ?: choices.filter { it.second }.map { it.first }.toSet()
        return ChosenSymbols(signs, s.otherSymbols, choices.map { it.first }.toSet())
    }

    /** The one of the `list` that `c` is or looks like ("％" is "%"), or null. */
    fun listed(c: Char, list: Set<Char>): Char? {
        if (c in list) return c
        LIKE[c]?.let { if (it in list) return it }
        val plain = java.text.Normalizer.normalize(c.toString(), java.text.Normalizer.Form.NFKC)
        return plain.singleOrNull()?.takeIf { it in list }
    }

    /** The name of `c` in `language`, for the list to choose from. */
    fun nameOf(context: Context, c: Char, language: String): String = find(c, table(context, language), any = true)?.name ?: c.toString()

    const val PAUSES = ".,!?;:…،؛؟۔।。！？、，；："

    private const val MINUS = '\u2212'   // the name of "-" before a number
    private const val DOT = '\u2024'     // and that of "." inside a word, a number or an address
    /** Entries of the tables that name another sign where it stands inside something: not signs to choose. */
    const val INSIDE = "$MINUS$DOT"

    /** The sign whose name is said for the one at `i`: "-5" is "minus 5" and "example.com" "example dot com". */
    private fun namedAs(text: String, i: Int): Char {
        val before = text.getOrNull(i - 1)
        val after = text.getOrNull(i + 1)
        return when {
            text[i] == '-' && after?.isDigit() == true && (before == null || before.isWhitespace() || before in "([{=<>*/×÷,;:") -> MINUS
            text[i] == '.' && after?.isLetterOrDigit() == true && before != '.' -> DOT
            else -> text[i]
        }
    }

    private val PLUS_PLUS = Regex("(?<=\\p{L})\\+\\+(?!\\+)")
    private val SHARP_NAME = Regex("(?<![\\p{L}\\p{N}])([A-GJ])#(?![\\p{L}\\p{N}#])")
    private val SHARP = mapOf(
        "ru" to "шарп", "kk" to "шарп", "ja" to "シャープ", "ko" to "샤프", "zh" to "井", "el" to "σαρπ", "he" to "שארפ", "ar" to "شارب",
        "fa" to "شارپ", "ur" to "شارپ", "hi" to "शार्प", "gu" to "શાર્પ", "te" to "షార్ప్", "si" to "ෂාප්",
        "bn" to "শার্প", "sa" to "शार्प", "ml" to "ഷാർപ്പ്", "be" to "шарп", "bg" to "шарп", "sr" to "шарп",
        "ta" to "ஷார்ப்", "kn" to "ಶಾರ್ಪ್", "mr" to "शार्प", "pa" to "ਸ਼ਾਰਪ", "or" to "ସାର୍ପ୍", "sd" to "शार्प", "mni" to "ꯁꯥꯔꯞ",
        "ckb" to "شارپ", "ku" to "شارپ", "id" to "syarp", "th" to "ชาร์ป", "ne" to "सार्प",
    )

    /** "C++" and "C#" as they are said, "C plus plus" and "C sharp": many front ends read both as "C". */
    fun signedNames(text: String, language: String, plus: String?, says: (Char) -> Boolean = { true }): String {
        var out = text
        if (plus != null && "++" in out && says('+')) out = PLUS_PLUS.replace(out, Regex.escapeReplacement(" $plus $plus "))
        if ('#' in out && says('#')) out = SHARP_NAME.replace(out) { "${it.groupValues[1]} ${SHARP[language] ?: "sharp"}" }
        return if (out == text) text else out.replace(Regex(" {2,}"), " ").replace(Regex(" (?=[.,!?;:)])"), "").trim()
    }

    private val HOST = Regex("(?<![\\p{L}\\p{M}\\p{N}_.-])[\\p{L}\\p{M}\\p{N}_-]++(?:\\.[\\p{L}\\p{M}\\p{N}_-]++)+")

    /** What a site's or a file's name ends in, besides the codes of the countries. */
    private val ENDINGS = java.util.Locale.getISOCountries().map { it.lowercase() }.toSet() + (
        "su eu uk ac rf com org net edu gov mil int info biz name pro mobi asia app dev xyz site online shop store tech club live world " +
        "space cloud email news blog wiki media top icu bank travel website digital studio moscow tatar рф рус қаз укр бел срб мкд мон дети онлайн орг ком " +
        "txt pdf doc docx xls xlsx ppt pptx odt rtf csv zip rar apk exe iso mp3 mp4 wav ogg avi mkv jpg jpeg png gif svg htm html css js json xml yml php log epub fb2").split(' ')

    private fun isAddress(text: String, at: Int, name: String): Boolean {
        val parts = name.split('.')
        val last = parts.last()
        if (parts[0].equals("www", true) || text.getOrNull(at - 1) == '@' || text.startsWith("://", at - 3)) return name.any { it.isLetter() }
        // "e.g.in" is not one; nor is "home.It", where a space was forgotten
        return parts.subList(1, parts.size).none { it.length == 1 } && last.lowercase() in ENDINGS && (last != "kg" || parts[0].any { it.isLetter() }) &&
            (last == last.lowercase() || name == name.uppercase())
    }

    /**
     * The points of "mysite.kz" and "notes.txt", and the @ before such a name, as words: front ends say them at ".com" at the
     * most, and read the rest as "mysite kz". `at` is null when @ is not to be said here. `reads`: does the front end itself
     * say the points of this one? It is then left as it is, with the "https://" before it and what follows.
     */
    fun addresses(text: String, dot: String?, at: String?, reads: (String, String) -> Boolean = { _, _ -> false }): String {
        if (dot == null || '.' !in text) return text
        return HOST.replace(text) { m ->
            val start = m.range.first
            val scheme = if (text.startsWith("://", start - 3)) text.substring(0, start - 3).takeLastWhile { it.isLetter() } + "://" else ""
            val site = m.value.removePrefix("www.")
            // "mysite.kz/news" is read with its points and "/" where "mysite.kz" alone is not
            val path = if (text.getOrNull(m.range.last + 1) == '/') text.substring(m.range.last + 1).takeWhile { !it.isWhitespace() } else ""
            if (!isAddress(text, start, m.value) || '.' in site && reads(scheme + site + path, scheme + site.replace('.', ' ') + path)) m.value
            else m.value.replace(".", " $dot ")
        }.let { if (at == null) it else MAIL.replace(it, Regex.escapeReplacement(" $at ")) }
    }

    private val MAIL = Regex("(?<=[\\p{L}\\p{N}_-])@(?=[\\p{L}\\p{N}])")

    /** Signs without a name of their own, and the sign whose name says the same. */
    private val LIKE = "✓✔ ✗✖ ✕✖ ✘✖ ❯> ❮< ›» ‹« ¦| ¯‾ ‑‐ ‒– −- ❗! ❓? ✱* ✲* ٪% ٫, ٬, ⋅· ・·".split(' ').associate { it[0] to it[1] }

    private const val SIGNS = "$%&*+<=>^|~"

    /** A mark that is seen and can be named; not a letter, a digit, a vowel sign, an accent or an invisible mark. */
    fun isSign(c: Char): Boolean = when (Character.getType(c).toByte()) {
        Character.MATH_SYMBOL, Character.CURRENCY_SYMBOL, Character.MODIFIER_SYMBOL, Character.OTHER_SYMBOL,
        Character.DASH_PUNCTUATION, Character.START_PUNCTUATION, Character.END_PUNCTUATION, Character.CONNECTOR_PUNCTUATION,
        Character.OTHER_PUNCTUATION, Character.INITIAL_QUOTE_PUNCTUATION, Character.FINAL_QUOTE_PUNCTUATION -> true
        else -> false
    }

    /** The sign `c` in `table`: by its own name, else that of a sign like it, else (`any`) its name in Unicode, in English. */
    fun find(c: Char, table: Map<Char, Symbol>, any: Boolean): Symbol? {
        table[c]?.let { return it }
        LIKE[c]?.let { like -> table[like] }?.let { return it }
        val plain = java.text.Normalizer.normalize(c.toString(), java.text.Normalizer.Form.NFKC)  // （ ＋ ﹖
        if (plain.length == 1 && plain[0] != c) table[plain[0]]?.let { return it }
        if (!any || !isSign(c)) return null
        return Character.getName(c.code)?.let { Symbol(it.lowercase(), false) }
    }

    /** The name of a lone symbol ("," -> "comma"), or null if `text` is not one. */
    fun symbolName(context: Context, text: String, language: String): String? {
        val t = text.trim()
        if (t.length != 1 || t[0].isLetterOrDigit()) return null
        return find(t[0], table(context, language), any = true)?.name
    }

    /** Has the sign a name in the tables of the app, not only the one of Unicode? */
    fun isNamed(context: Context, c: Char, language: String): Boolean = find(c, table(context, language), any = false) != null

    /** Is the sign said by name in the middle of a text? */
    fun isSaid(context: Context, c: Char, language: String, level: SymbolLevel, chosen: ChosenSymbols?): Boolean =
        saidName(c, level, table(context, language), chosen) { _, _ -> false } != null

    /**
     * Speak, drop or keep the symbols of `text` as `level` says. `reads`: does the front end itself say the sign in
     * the first text (such as "5%"), so that it says more than the second one ("5")?
     */
    fun symbols(context: Context, text: String, language: String, level: SymbolLevel, chosen: ChosenSymbols? = null,
                reads: (String, String) -> Boolean): String {
        val named = if (level == SymbolLevel.NONE || "++" !in text && '#' !in text) text
            else signedNames(text, language, table(context, language)['+']?.name) { level != SymbolLevel.CHOSEN || chosen?.has(it, false) == true }
        val names = if ('.' in named) table(context, language) else null
        val mail = names?.get('@')?.name?.takeIf { level == SymbolLevel.VOICE && '@' in named && !reads("a@b", "a b") }
        val clear = if (names == null) named else addresses(named, (names[DOT] ?: names['.'])?.name, mail) { with, without ->
            // at the other levels "://" and "/" are made into words after this
            fun host(s: String) = s.substringAfter("://").substringBefore('/')
            if (level == SymbolLevel.VOICE) reads(with, without) else reads(host(with), host(without))
        }
        return if (level == SymbolLevel.VOICE) smallNumbers(clear, reads) else symbols(clear, level, table(context, language), chosen, reads)
    }

    /** The rows of one sign in `text`, where `level` says the sign, as the marks of `repeats`. */
    fun countSigns(context: Context, text: String, language: String, level: SymbolLevel, chosen: ChosenSymbols?, repeats: Repeats,
                   reads: (String, String) -> Boolean): String =
        if (level == SymbolLevel.NONE) text else repeats.signs(text) { saidName(it, level, table(context, language), chosen, reads) }

    /** The name said for a sign that stands alone; null where it is not said, or the front end says a row of it only once. */
    fun saidName(c: Char, level: SymbolLevel, table: Map<Char, Symbol>, chosen: ChosenSymbols?, reads: (String, String) -> Boolean): String? {
        val symbol = find(c, table, any = level != SymbolLevel.SOME) ?: return null
        val said = when (level) {
            SymbolLevel.NONE -> false
            SymbolLevel.SOME -> !symbol.punctuation
            SymbolLevel.ALL -> true
            SymbolLevel.CHOSEN -> chosen?.has(c, c in PAUSES || find(c, table, any = false)?.punctuation == true) == true
            SymbolLevel.VOICE -> reads("a $c b", "a b") && reads("a $c$c$c$c b", "a $c b")
        }
        return symbol.name.takeIf { said }
    }

    private fun isSmallNumber(c: Char) = Character.getType(c) == Character.OTHER_NUMBER.toInt()

    /** ½ and ² written as plain numbers where the front end leaves them out (Russian and Kazakh read "10²" as "10"). */
    fun smallNumbers(text: String, reads: (String, String) -> Boolean): String {
        if (text.none(::isSmallNumber)) return text
        val out = StringBuilder(text.length + 8)
        for (i in text.indices) if (isSmallNumber(text[i])) out.append(smallNumber(text, i, reads)) else out.append(text[i])
        return out.toString()
    }

    private val SQUARED = setOf("m", "mm", "cm", "dm", "km", "ft", "in", "м", "мм", "см", "дм", "км")

    private fun smallNumber(text: String, i: Int, reads: (String, String) -> Boolean): String {
        val c = text[i]
        val raised = c in "²³¹" || c in '\u2070'..'\u2089'
        val before = text.getOrNull(i - 1)
        // Vietnamese reads "5²" and "m²", but leaves the sign out after a word: a note's number ("word²")
        val word = if (raised) text.substring(0, i).takeLastWhile { it.isLetter() } else ""
        val said = word.isEmpty() || word.lowercase() in SQUARED || reads("$word$c", word)
        if (said && if (raised || before?.isDigit() == true) reads("5$c", "5") else reads("$c", "")) return "$c"
        // Russian knows "50 м²", though not "5²"
        if (word.lowercase() in SQUARED && reads("5 $word$c", "5 $word")) return "$c"
        val plain = java.text.Normalizer.normalize(c.toString(), java.text.Normalizer.Form.NFKC).replace('\u2044', '/')
        // the digits of one exponent (10¹²) stay together, and the word after it apart (H₂O)
        return (if (before != null && isSmallNumber(before)) "" else " ") + plain +
            (if (text.getOrNull(i + 1)?.isLetter() == true) " " else "")
    }

    /** Is the point at `i` the only one in its number (3.5), not one of a date, a version or an address (22.12.2026)? */
    private fun isDecimalPoint(text: String, i: Int): Boolean {
        fun more(step: Int): Boolean {
            var k = i + step
            while (text.getOrNull(k)?.isDigit() == true) k += step
            return text.getOrNull(k) == '.' && text.getOrNull(k + step)?.isDigit() == true
        }
        return !more(1) && !more(-1)
    }

    /** A symbol that was not chosen: punctuation still makes its pauses, the other symbols are left out. */
    private fun unchosen(text: String, i: Int, punctuation: Boolean): Char {
        val c = text[i]
        if (c != '/') return if (punctuation || c in PAUSES) c else ' '
        // "km/h" and "n/a" are one word to the voice; "and/or" and "/home/me" would be read with "slash"
        fun run(step: Int): Int { var k = i + step; while (text.getOrNull(k)?.isLetter() == true) k += step; return kotlin.math.abs(k - i) - 1 }
        val before = run(-1)
        val after = run(1)
        return if (before > 0 && after > 0 && (before == 1 || after == 1)) c else ' '
    }

    fun symbols(text: String, level: SymbolLevel, table: Map<Char, Symbol>, chosen: ChosenSymbols? = null,
                reads: (String, String) -> Boolean): String {
        val out = StringBuilder(text.length + 16)
        for (i in text.indices) {
            val c = text[i]
            val before = text.getOrNull(i - 1)
            if (isSmallNumber(c)) { out.append(smallNumber(text, i, reads)); continue }
            if (!isSign(c)) { out.append(c); continue }
            val after = text.getOrNull(i + 1)
            val all = level == SymbolLevel.ALL || level == SymbolLevel.CHOSEN && chosen != null &&
                chosen.has(c, c in PAUSES || find(c, table, any = false)?.punctuation == true)
            val digitBefore = before?.isDigit() == true
            val digitAfter = after?.isDigit() == true
            // An apostrophe inside a word (don't) and the point or comma of one number (3.5, 1,000) belong to it. Other marks between
            // letters or digits do too (well-known, 10-20, 12:30, 22.12.2026), except when everything is to be said.
            val inWord = before?.isLetter() == true && after?.isLetter() == true
            if (inWord && (c in "'’" || c == '-' && !all) || digitBefore && digitAfter && (c == ',' || c in ".:-/" && !all || c == '.' && isDecimalPoint(text, i)) ||
                level == SymbolLevel.NONE && (digitBefore || digitAfter)) {
                out.append(c); continue
            }
            val symbol = find(c, table, any = all)
            val name = (table[namedAs(text, i)] ?: symbol)?.name
            if (level == SymbolLevel.CHOSEN && !all) { out.append(unchosen(text, i, symbol?.punctuation == true)); continue }
            // "$5", "50%", "2+2": front ends say many signs at a number, and in the right form; the others are named here
            if ((digitBefore || digitAfter) && (c in SIGNS || Character.getType(c).toByte().let {
                    it == Character.CURRENCY_SYMBOL || it == Character.MATH_SYMBOL || it == Character.OTHER_SYMBOL } || c in "‰§")) {
                val left = if (digitBefore) "5" else ""
                val right = if (digitAfter) "3" else ""
                if (reads("$left$c$right", "$left $right".trim())) { out.append(c); continue }
            }
            when (level) {
                SymbolLevel.NONE -> out.append(if (c in PAUSES) c else ' ')
                SymbolLevel.SOME -> when {
                    symbol != null && !symbol.punctuation -> out.append(' ').append(name).append(' ')
                    else -> out.append(c)
                }
                SymbolLevel.ALL, SymbolLevel.CHOSEN -> when {
                    symbol != null -> out.append(' ').append(name)
                        .append(if (c in PAUSES && after?.isLetterOrDigit() != true) c.toString() else " ")
                    else -> out.append(c)
                }
                SymbolLevel.VOICE -> out.append(c)
            }
        }
        return out.toString().replace(Regex(" {2,}"), " ").trim()
    }

    // ---- capitals ----

    private val CAPITAL = mapOf(
        "en" to "capital", "ru" to "заглавная", "fr" to "majuscule", "es" to "mayúscula", "nl" to "hoofdletter", "da" to "stort", "bg" to "главна", "sr" to "велико", "fi" to "iso",
        "tr" to "büyük", "ar" to "حرف كبير", "uk" to "велика", "de" to "groß", "kk" to "бас әріп",
        "pt" to "maiúscula", "it" to "maiuscola", "mg" to "renisoratra", "vi" to "hoa", "sw" to "herufi kubwa", "lg" to "nnukuta nnene",
        "uz" to "bosh harf", "id" to "huruf besar", "th" to "ตัวพิมพ์ใหญ่", "ne" to "ठूलो अक्षर", "el" to "κεφαλαίο", "pl" to "wielkie", "hi" to "बड़ा अक्षर", "gu" to "મોટો અક્ષર", "te" to "పెద్ద అక్షరం",
        "ur" to "بڑا حرف", "fa" to "حرف بزرگ", "he" to "אות גדולה", "zh" to "大写", "ko" to "대문자", "ja" to "おおもじ", "si" to "ලොකු අකුර",
        "bn" to "বড় হাতের", "sa" to "बृहदक्षरम्", "ml" to "വലിയക്ഷരം", "be" to "вялікая",
        "ta" to "பெரிய எழுத்து", "kn" to "ದೊಡ್ಡ ಅಕ್ಷರ", "mr" to "मोठे अक्षर", "pa" to "ਵੱਡਾ ਅੱਖਰ", "or" to "ବଡ଼ ଅକ୍ଷର", "sd" to "वॾो अखरु", "mni" to "ꯑꯆꯧꯕ ꯃꯌꯦꯛ",
        "ckb" to "پیتی گەورە", "ku" to "پیتا مەزن",
    )

    fun capitalWord(language: String) = CAPITAL[language] ?: CAPITAL.getValue("en")

    /** A lone capital letter ("B", "Ж"): letters without case (Arabic, Sinhala) never are. */
    fun isCapitalLetter(text: String): Boolean {
        val t = text.trim()
        return t.length == 1 && t[0].isUpperCase() && t[0].lowercaseChar() != t[0]
    }

    // ---- abbreviations and the user's dictionary ----

    /** Common abbreviations read in full when the setting asks for it (whole words, any case). */
    private val ABBREVIATIONS: List<Pair<String, String>> = listOf(
        "max" to "maximum", "min" to "minimum", "approx" to "approximately", "avg" to "average", "etc." to "et cetera",
        "e.g." to "for example", "i.e." to "that is", "vs" to "versus", "misc" to "miscellaneous", "info" to "information",
        "msg" to "message", "pls" to "please", "plz" to "please", "thx" to "thanks", "btw" to "by the way",
        "asap" to "as soon as possible", "fyi" to "for your information", "imo" to "in my opinion", "idk" to "I don't know",
        "dept" to "department", "govt" to "government", "tel" to "telephone", "pic" to "picture", "pics" to "pictures",
        "w/o" to "without", "w/" to "with", "approx." to "approximately",
        "т.е." to "то есть", "т.д." to "так далее", "т.п." to "тому подобное", "т.к." to "так как", "др." to "другие",
        "пр." to "прочее", "напр." to "например", "см." to "смотри", "тыс." to "тысяч", "млн" to "миллионов",
        "млрд" to "миллиардов", "руб." to "рублей", "коп." to "копеек", "ул." to "улица", "кв." to "квартира",
        "им." to "имени", "спс" to "спасибо", "пж" to "пожалуйста", "пжл" to "пожалуйста", "мб" to "может быть",
        "кст" to "кстати", "макс." to "максимум", "мин." to "минимум", "г-н" to "господин", "г-жа" to "госпожа",
    )

    private fun pattern(from: String, matchCase: Boolean, wholeWord: Boolean): Regex {
        // "т.е." matches "т. е." too; a key ending in a letter must not run into the next letter
        val body = from.split('.').joinToString("\\.\\s?") { part -> if (part.isEmpty()) "" else Regex.escape(part) }
            .removeSuffix("\\s?")
        val edge = if (wholeWord) "(?<![\\p{L}\\p{N}])" to (if (from.last().isLetterOrDigit()) "(?![\\p{L}\\p{N}])" else "") else "" to ""
        val options = if (matchCase) emptySet() else setOf(RegexOption.IGNORE_CASE)
        return Regex(edge.first + body + edge.second, options)
    }

    /** After a number these are units: "5 min" is not "5 minimum", nor "5 см." "5 смотри". */
    private val UNITS = setOf("min", "мин.", "см.")

    private var builtIn: List<Pair<Regex, String>>? = null
    private var userKey: String? = null
    private var user: List<Pair<Regex, String>> = emptyList()

    private fun replaceAll(text: String, rules: List<Pair<Regex, String>>): String {
        var out = text
        for ((regex, to) in rules) {
            out = regex.replace(out) { m ->
                val first = m.value.firstOrNull()
                if (first != null && first.isUpperCase() && to.isNotEmpty() && to[0].isLowerCase()) to.replaceFirstChar { it.uppercaseChar() } else to
            }
        }
        return out
    }

    private val LONG_NUMBER = Regex("(?<!\\p{Nd})(?<!\\p{Nd}[.,])\\p{Nd}{7,}(?!\\p{Nd})(?![.,]\\p{Nd})")

    /** Numbers of 7 digits or more (phone numbers, codes) with their digits apart: "1234567" as "1 2 3 4 5 6 7". */
    fun digitByDigit(text: String): String = LONG_NUMBER.replace(text) { m ->
        val before = if (text.getOrNull(m.range.first - 1)?.isLetter() == true) " " else ""
        val after = if (text.getOrNull(m.range.last + 1)?.isLetter() == true) " " else ""
        before + m.value.toList().joinToString(" ") + after
    }

    /** The user's dictionary (always), then the built-in abbreviations if `expand`. */
    @Synchronized
    fun words(text: String, dictionaryJson: String, expand: Boolean): String {
        if (dictionaryJson != userKey) {
            user = DictionaryEntry.listFromJson(dictionaryJson).filter { it.from.isNotBlank() }
                .sortedByDescending { it.from.length }
                .map { pattern(it.from.trim(), it.matchCase, it.wholeWord) to it.to }
            userKey = dictionaryJson
        }
        var out = if (user.isEmpty()) text else replaceAll(text, user)
        if (expand) {
            val rules = builtIn ?: ABBREVIATIONS.sortedByDescending { it.first.length }
                .map { (from, to) -> (if (from in UNITS) Regex("(?<!\\d[\\s\u00a0\u202f]?)" + pattern(from, false, true).pattern, RegexOption.IGNORE_CASE) else pattern(from, false, true)) to to }.also { builtIn = it }
            out = replaceAll(out, rules)
        }
        return out
    }
}
