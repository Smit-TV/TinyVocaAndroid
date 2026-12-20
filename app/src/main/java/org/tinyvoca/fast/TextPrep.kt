package org.tinyvoca.fast

import android.content.Context
import java.util.concurrent.ConcurrentHashMap

/** Writing systems, emoji and sentence splitting: what happens to text before a front end sees it. */
object TextPrep {
    /** Script names, by Unicode block (letters only), as in the Linda add-on. */
    private val RANGES: List<Triple<Int, Int, String>> = listOf(
        Triple(0x0041, 0x024F, "Latin"), Triple(0x1E00, 0x1EFF, "Latin"), Triple(0x2C60, 0x2C7F, "Latin"), Triple(0xA720, 0xA7FF, "Latin"),
        Triple(0x0370, 0x03FF, "Greek"), Triple(0x1F00, 0x1FFF, "Greek"),
        Triple(0x0400, 0x052F, "Cyrillic"), Triple(0x1C80, 0x1C8F, "Cyrillic"), Triple(0x2DE0, 0x2DFF, "Cyrillic"), Triple(0xA640, 0xA69F, "Cyrillic"),
        Triple(0x0530, 0x058F, "Armenian"), Triple(0x0590, 0x05FF, "Hebrew"), Triple(0xFB1D, 0xFB4F, "Hebrew"),
        Triple(0x0600, 0x06FF, "Arabic"), Triple(0x0750, 0x077F, "Arabic"), Triple(0x08A0, 0x08FF, "Arabic"), Triple(0xFB50, 0xFDFF, "Arabic"),
        Triple(0xFE70, 0xFEFF, "Arabic"), Triple(0x0700, 0x074F, "Syriac"), Triple(0x0780, 0x07BF, "Thaana"),
        Triple(0x0900, 0x097F, "Devanagari"), Triple(0xA8E0, 0xA8FF, "Devanagari"), Triple(0x0980, 0x09FF, "Bengali"),
        Triple(0x0A00, 0x0A7F, "Gurmukhi"), Triple(0x0A80, 0x0AFF, "Gujarati"), Triple(0x0B00, 0x0B7F, "Oriya"), Triple(0x0B80, 0x0BFF, "Tamil"),
        Triple(0x0C00, 0x0C7F, "Telugu"), Triple(0x0C80, 0x0CFF, "Kannada"), Triple(0x0D00, 0x0D7F, "Malayalam"), Triple(0x0D80, 0x0DFF, "Sinhala"),
        Triple(0x0E00, 0x0E7F, "Thai"), Triple(0x0E80, 0x0EFF, "Lao"), Triple(0x0F00, 0x0FFF, "Tibetan"), Triple(0x1000, 0x109F, "Myanmar"),
        Triple(0x10A0, 0x10FF, "Georgian"), Triple(0x1C90, 0x1CBF, "Georgian"), Triple(0x1100, 0x11FF, "Hangul"), Triple(0x3130, 0x318F, "Hangul"),
        Triple(0xAC00, 0xD7AF, "Hangul"), Triple(0x1200, 0x139F, "Ethiopic"), Triple(0x1780, 0x17FF, "Khmer"),
        Triple(0x3040, 0x30FF, "Kana"), Triple(0x31F0, 0x31FF, "Kana"), Triple(0xFF66, 0xFF9F, "Kana"),
        Triple(0x3400, 0x4DBF, "Han"), Triple(0x4E00, 0x9FFF, "Han"), Triple(0xF900, 0xFAFF, "Han"), Triple(0x20000, 0x2FA1F, "Han"),
    ).sortedBy { it.first }

    /** Languages written in each script, most likely first. */
    val SCRIPT_LANGUAGES: Map<String, List<String>> = linkedMapOf(
        "Latin" to listOf("en", "fr", "es", "de", "it", "pt", "nl", "tr", "vi", "pl", "cs", "da", "sv", "fi", "id", "sw", "lg", "uz"),
        "Cyrillic" to listOf("ru", "uk", "be", "bg", "sr", "mk", "kk", "ky", "mn"), "Greek" to listOf("el"), "Armenian" to listOf("hy"),
        "Hebrew" to listOf("he"), "Arabic" to listOf("ar", "fa", "ur"), "Syriac" to listOf("syr"), "Thaana" to listOf("dv"),
        "Devanagari" to listOf("hi", "mr", "ne", "sa"), "Bengali" to listOf("bn"), "Gurmukhi" to listOf("pa"), "Gujarati" to listOf("gu"),
        "Oriya" to listOf("or"), "Tamil" to listOf("ta"), "Telugu" to listOf("te"), "Kannada" to listOf("kn"), "Malayalam" to listOf("ml"),
        "Sinhala" to listOf("si"), "Thai" to listOf("th"), "Lao" to listOf("lo"), "Tibetan" to listOf("bo"), "Myanmar" to listOf("my"),
        "Georgian" to listOf("ka"), "Hangul" to listOf("ko"), "Ethiopic" to listOf("am"), "Khmer" to listOf("km"), "Kana" to listOf("ja"),
        "Han" to listOf("zh", "ja"),
    )

    val SCRIPTS: List<String> get() = SCRIPT_LANGUAGES.keys.toList()

    fun scriptOfLanguage(language: String): String? =
        SCRIPT_LANGUAGES.entries.firstOrNull { language in it.value }?.key

    fun scriptOf(codePoint: Int): String? {
        if (!Character.isLetter(codePoint)) return null
        var lo = 0
        var hi = RANGES.size - 1
        while (lo <= hi) {
            val mid = (lo + hi) / 2
            val r = RANGES[mid]
            when {
                codePoint < r.first -> hi = mid - 1
                codePoint > r.second -> lo = mid + 1
                else -> return r.third
            }
        }
        return null
    }

    private fun wordScript(word: String): String? {
        var i = 0
        while (i < word.length) {
            val cp = word.codePointAt(i)
            scriptOf(cp)?.let { return it }
            i += Character.charCount(cp)
        }
        return null
    }

    private val WORD = Regex("\\S+")

    /** A word cut where its letters change alphabet; marks and digits stay with the letters before them. */
    private fun scriptParts(word: String): List<Pair<String?, String>> {
        val parts = ArrayList<Pair<String?, StringBuilder>>()
        var i = 0
        while (i < word.length) {
            val cp = word.codePointAt(i)
            val script = scriptOf(cp)
            val last = parts.lastOrNull()
            when {
                last == null -> parts += script to StringBuilder().appendCodePoint(cp)
                script == null || script == last.first -> last.second.appendCodePoint(cp)
                last.first == null -> parts[parts.lastIndex] = script to last.second.appendCodePoint(cp)
                else -> parts += script to StringBuilder().appendCodePoint(cp)
            }
            i += Character.charCount(cp)
        }
        return parts.map { it.first to it.second.toString() }
    }

    /**
     * Mixed text as runs of one script each, as (script or null, text). Words without letters
     * (numbers, symbols) join the next word, so "2 раза" goes with the Russian and "page 2" with the
     * English; at the end of the text they join the run before them.
     */
    fun splitByScript(text: String, sameVoice: (String?, String?) -> Boolean): List<Pair<String?, String>> {
        val runs = ArrayList<Pair<String?, StringBuilder>>()
        val pending = StringBuilder()
        var position = 0
        for (m in WORD.findAll(text)) {
            val before = text.substring(position, m.range.first)  // the spaces before the word
            position = m.range.last + 1
            // A word that mixes alphabets ("aа", "Wi-Фи") is split where the alphabet changes.
            for ((i, part) in scriptParts(m.value).withIndex()) {
                val piece = if (i == 0) before + part.second else part.second
                val script = part.first
                if (script == null) {
                    pending.append(piece)
                    continue
                }
                val chunk = pending.toString() + piece
                pending.setLength(0)
                val last = runs.lastOrNull()
                if (last != null && sameVoice(last.first, script)) last.second.append(chunk)
                else runs += script to StringBuilder(if (i == 0) chunk else " $chunk")
            }
        }
        if (pending.isNotEmpty()) {
            if (runs.isNotEmpty()) runs.last().second.append(pending) else runs += null to StringBuilder(pending)
        }
        return runs.map { it.first to it.second.toString().trim() }.filter { it.second.isNotEmpty() }
    }

    /** Text split after any of `symbols` (and at line breaks), so each piece is spoken as soon as it is ready. */
    /**
     * The first piece cut at its first clause mark (, ; : —) when it is long: the model takes time in
     * proportion to the length of a piece, and the first piece is what is waited for. The mark stays with
     * the first part, so it ends as a clause, not a sentence. Short pieces are left whole.
     */
    fun splitFirstClause(pieces: List<String>, minLength: Int = 60, minPart: Int = 15): List<String> {
        val first = pieces.firstOrNull() ?: return pieces
        if (first.length < minLength) return pieces
        var i = minPart - 1
        while (i < first.length - minPart) {
            val c = first[i]
            if ((c == ',' || c == ';' || c == ':' || c == '—') && first[i + 1].isWhitespace()) {
                // not inside a number ("1,5") and not after a single letter or initial
                if (c != ',' || !(first[i - 1].isDigit() && first.getOrNull(i + 2)?.isDigit() == true)) {
                    return listOf(first.substring(0, i + 1).trim(), first.substring(i + 1).trim()) + pieces.drop(1)
                }
            }
            i++
        }
        return pieces
    }

    fun splitSentences(text: String, symbols: String): List<String> {
        val out = ArrayList<String>()
        val current = StringBuilder()
        var i = 0
        while (i < text.length) {
            val c = text[i]
            current.append(c)
            val atBreak = c == '\n' || (c in symbols && (i + 1 == text.length || text[i + 1].isWhitespace()))
            if (atBreak) {
                // keep runs of closing marks ("?!", "...") with their sentence
                while (i + 1 < text.length && text[i + 1] in symbols) { i++; current.append(text[i]) }
                if (current.isNotBlank()) out += current.toString().trim()
                current.setLength(0)
            }
            i++
        }
        if (current.isNotBlank()) out += current.toString().trim()
        return out
    }

    // ---- emoji ----

    private val names = ConcurrentHashMap<String, Map<String, String>>()
    private var longest = 1

    /** CLDR names of emoji in `language` (English if the app has none for it). */
    private fun emojiNames(context: Context, language: String): Map<String, String> = names.getOrPut(language) {
        val file = if (context.assets.list("emoji")?.contains("$language.tsv") == true) "emoji/$language.tsv" else "emoji/en.tsv"
        val map = HashMap<String, String>()
        context.assets.open(file).bufferedReader().useLines { lines ->
            for (line in lines) {
                val tab = line.indexOf('\t')
                if (tab > 0) {
                    val key = line.substring(0, tab)
                    map[key] = line.substring(tab + 1)
                    longest = maxOf(longest, key.length)
                }
            }
        }
        map
    }

    private fun isEmojiPart(cp: Int): Boolean =
        cp == 0x200D || cp == 0xFE0F || cp == 0x20E3 || cp in 0x1F3FB..0x1F3FF || cp in 0xE0020..0xE007F

    private fun looksLikeEmoji(cp: Int): Boolean =
        cp in 0x1F000..0x1FAFF || cp in 0x2600..0x27BF || cp in 0x2B00..0x2BFF || cp in 0x1F1E6..0x1F1FF

    /** Emoji replaced by their names (read = true) or taken out (read = false). */
    fun emoji(context: Context, text: String, language: String, read: Boolean): String {
        if (text.none { it.isSurrogate() || it.code in 0x2600..0x2BFF || it.code == 0xFE0F }) return text
        val table = emojiNames(context, language)
        val out = StringBuilder()
        var i = 0
        while (i < text.length) {
            val first = text.codePointAt(i)
            val next = if (i + Character.charCount(first) < text.length) text[i + Character.charCount(first)].code else 0
            val candidateStart = looksLikeEmoji(first) || first in 0x2000..0x33FF ||
                ((first.toChar().isDigit() || first == '#'.code || first == '*'.code) && (next == 0xFE0F || next == 0x20E3))
            if (!candidateStart) {
                out.appendCodePoint(first)
                i += Character.charCount(first)
                continue
            }
            var matched = 0
            var name: String? = null
            // longest match first; variation selectors are not in the CLDR keys
            var end = minOf(text.length, i + longest + 8)
            while (end > i) {
                val candidate = text.substring(i, end)
                val key = candidate.replace("️", "")
                if (key.isNotEmpty()) {
                    val n = table[key]
                    if (n != null) {
                        matched = end - i; name = n; break
                    }
                }
                end--
            }
            if (name != null) {
                if (read) out.append(' ').append(name).append(' ')
                i += matched
                while (i < text.length && isEmojiPart(text.codePointAt(i))) i += Character.charCount(text.codePointAt(i))
                continue
            }
            val cp = text.codePointAt(i)
            if (!isEmojiPart(cp) && !looksLikeEmoji(cp)) out.appendCodePoint(cp)
            i += Character.charCount(cp)
        }
        return out.toString()
    }
}
