package org.tinyvoca.fast

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject

/** How much punctuation and how many symbols are spoken, as in screen readers. */
enum class SymbolLevel(val id: String, val label: Int) {
    VOICE("voice", R.string.symbols_voice),   // the text as it is: the voice's own front end decides
    NONE("none", R.string.symbols_none),
    SOME("some", R.string.symbols_some),      // @ # % & * … by name, punctuation only as pauses
    ALL("all", R.string.symbols_all);         // punctuation by name too
    companion object { fun of(id: String) = entries.firstOrNull { it.id == id } ?: VOICE }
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

    private class Symbol(val name: String, val punctuation: Boolean)
    private val tables = HashMap<String, Map<Char, Symbol>>()

    private fun table(context: Context, language: String): Map<Char, Symbol> = synchronized(tables) {
        tables.getOrPut(language) {
            val file = if (context.assets.list("symbols")?.contains("$language.tsv") == true) "symbols/$language.tsv" else "symbols/en.tsv"
            val map = HashMap<Char, Symbol>()
            context.assets.open(file).bufferedReader().useLines { lines ->
                for (line in lines) {
                    val f = line.split('\t')
                    if (f.size >= 3 && f[0].length == 1) map[f[0][0]] = Symbol(f[1], f[2] == "all")
                }
            }
            map
        }
    }

    private const val PAUSES = ".,!?;:…،؛؟"

    /** The name of a lone symbol ("," -> "comma"), or null if `text` is not one. */
    fun symbolName(context: Context, text: String, language: String): String? {
        val t = text.trim()
        if (t.length != 1 || t[0].isLetterOrDigit()) return null
        return table(context, language)[t[0]]?.name
    }

    /** Speak, drop or keep the symbols of `text` as `level` says. */
    fun symbols(context: Context, text: String, language: String, level: SymbolLevel): String {
        if (level == SymbolLevel.VOICE) return text
        val table = table(context, language)
        val out = StringBuilder(text.length + 16)
        for (i in text.indices) {
            val c = text[i]
            if (c.isLetterOrDigit() || c.isWhitespace()) { out.append(c); continue }
            val before = text.getOrNull(i - 1)
            val after = text.getOrNull(i + 1)
            // inside a word (don't, well-known) or a number (3.5, 12:30, 50%, $5): the front end reads these
            if ((c in "'’-" && before?.isLetter() == true && after?.isLetter() == true) ||
                before?.isDigit() == true || after?.isDigit() == true) { out.append(c); continue }
            val symbol = table[c]
            val isSymbol = Character.getType(c).let { it == Character.MATH_SYMBOL.toInt() || it == Character.CURRENCY_SYMBOL.toInt() ||
                it == Character.MODIFIER_SYMBOL.toInt() || it == Character.OTHER_SYMBOL.toInt() }
            when (level) {
                SymbolLevel.NONE -> out.append(if (c in PAUSES) c else ' ')
                SymbolLevel.SOME -> when {
                    symbol != null && !symbol.punctuation -> out.append(' ').append(symbol.name).append(' ')
                    else -> out.append(c)
                }
                SymbolLevel.ALL -> when {
                    symbol != null -> out.append(' ').append(symbol.name).append(if (c in PAUSES && after?.isLetter() != true) c.toString() else " ")
                    else -> out.append(if (isSymbol) ' ' else c)
                }
                SymbolLevel.VOICE -> out.append(c)
            }
        }
        return out.toString().replace(Regex(" {2,}"), " ").trim()
    }

    // ---- capitals ----

    private val CAPITAL = mapOf(
        "en" to "capital", "ru" to "заглавная", "fr" to "majuscule", "es" to "mayúscula", "nl" to "hoofdletter",
        "tr" to "büyük", "ar" to "حرف كبير", "uk" to "велика", "de" to "groß",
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
                .map { (from, to) -> pattern(from, false, true) to to }.also { builtIn = it }
            out = replaceAll(out, rules)
        }
        return out
    }
}
