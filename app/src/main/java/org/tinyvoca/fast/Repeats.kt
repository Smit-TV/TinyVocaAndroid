package org.tinyvoca.fast

/**
 * Signs and emoji that stand several times in a row, said once with their number: "5 backslash". While the rest of the
 * text is prepared, a mark (a character without a meaning of its own) stands in the place of each such row.
 */
class Repeats {
    private class Row(val said: String, val pause: Char?)
    private val rows = ArrayList<Row>()

    val full: Boolean get() = rows.size == MARKS.count()

    /** The mark for `count` times `name`; `pause`: the punctuation that is heard after it. */
    fun mark(count: Int, name: String, pause: Char? = null): Char {
        rows += Row("$count $name", pause)
        return MARKS.first + rows.size - 1
    }

    /** `text` with each row of a sign in it as a mark. `name`: what is said for the sign, or null where it is not said. */
    fun signs(text: String, name: (Char) -> String?): String {
        val own = if (text.any { it in MARKS }) text.map { if (it in MARKS) ' ' else it }.joinToString("") else text
        if (!ROW.containsMatchIn(own)) return own
        return ROW.replace(own) { m ->
            val c = m.value[0]
            val said = if (TextRules.isSign(c) && !full) name(c) else null
            if (said == null) m.value else mark(m.value.length, said, c.takeIf { it in TextRules.PAUSES }).toString()
        }
    }

    /** `text` with the words in place of the marks. Commas keep the number apart from others: "12, 5 backslash, 34". */
    fun words(text: String): String {
        if (rows.isEmpty()) return text
        val out = StringBuilder(text.length + 32)
        fun join(mark: String) {  // after the last word, before the spaces
            out.setLength(out.trimEnd().length)
            out.append(mark).append(' ')
        }
        var counted = false  // nothing but spaces came after a row
        for (i in text.indices) {
            val c = text[i]
            val row = if (c in MARKS) rows.getOrNull(c - MARKS.first) else null
            if (row != null) {
                val last = out.trimEnd().lastOrNull()
                if (counted && last?.isLetterOrDigit() == true || last?.isDigit() == true) join(",")
                else if (last != null && !out.last().isWhitespace()) out.append(' ')
                out.append(row.said)
                if (row.pause != null && text.getOrNull(i + 1)?.isLetterOrDigit() != true) out.append(row.pause)
                counted = true
            } else {
                if (counted && !c.isWhitespace()) {
                    if (c.isDigit() && out.trimEnd().last().isLetterOrDigit()) join(",")
                    else if (c.isLetterOrDigit() && !out.last().isWhitespace()) out.append(' ')
                    counted = false
                }
                out.append(c)
            }
        }
        return out.toString()
    }

    companion object {
        /** Two of a sign are often one ("//", "=="); of an emoji they are not. */
        private val ROW = Regex("([^\\p{L}\\p{N}\\p{M}\\s])\\1{2,}")
        const val EMOJI = 2
        private val MARKS = '\uE800'..'\uEFFF'
    }
}
