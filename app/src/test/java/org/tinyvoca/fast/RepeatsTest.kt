package org.tinyvoca.fast

import java.io.File
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/** Several of one sign or emoji in a row are said once, with their number. */
class RepeatsTest {
    private val assets = File("src/main/assets")
    private fun emoji(l: String) = assets.resolve("emoji/$l.tsv").readLines().filter { '\t' in it }.associate { it.substringBefore('\t') to it.substringAfter('\t') }
    private fun table(l: String) = emoji(l).filter { it.key.length == 1 }.map { it.key[0] to TextRules.Symbol(it.value, false) }.toMap() +
        assets.resolve("symbols/$l.tsv").readLines().map { it.split('\t') }.filter { it.size >= 3 && it[0].length == 1 }
            .associate { it[0][0] to TextRules.Symbol(it[1], it[2] == "all") }
    private val signs = table("en")
    private val faces = emoji("en")

    private val star = signs.getValue('*').name

    /** The steps of Speech.speak */
    private fun read(text: String, level: SymbolLevel = SymbolLevel.ALL, table: Map<Char, TextRules.Symbol> = signs, emoji: Boolean = true,
                     chosen: ChosenSymbols? = null, reads: (String, String) -> Boolean = { _, _ -> false }): String {
        val r = Repeats()
        var t = if (level == SymbolLevel.NONE) text else r.signs(text) { TextRules.saidName(it, level, table, chosen, reads) }
        t = TextPrep.emoji(t, faces, emoji, level != SymbolLevel.VOICE && level != SymbolLevel.NONE, r)
        return r.words(if (level == SymbolLevel.VOICE) t else TextRules.symbols(t, level, table, chosen, reads)).trim()
    }

    @Test
    fun rowsOfSignsAreCounted() {
        assertEquals("5 backslash", read("\\\\\\\\\\"))
        assertEquals("a 5 backslash b", read("a\\\\\\\\\\b"))
        assertEquals("a 3 equals b", read("a === b"))
        assertEquals("3 $star bold 3 $star", read("***bold***"))
        assertEquals("40 dash", read("-".repeat(40)))
        assertEquals("3 slash, 4 backslash", read("///\\\\\\\\"))
        assertEquals("12, 3 $star, 34", read("12***34"))
        assertEquals("12, 3 $star, 34", read("12 *** 34"))
    }

    @Test
    fun oneAndTwoStayAsTheyAre() {
        for (text in listOf("a = b", "a == b", "https://a", "C++", "15:04", "1,000", "a (b)", "aaa 111", "well-known"))
            assertEquals(text, TextRules.symbols(text, SymbolLevel.ALL, signs) { _, _ -> false }, read(text))
    }

    @Test
    fun punctuationKeepsItsPause() {
        val dot = signs.getValue('.').name
        assertEquals("wait 3 $dot. yes", read("wait... yes"))
        assertEquals("wait 3 $dot.", read("wait..."))
        assertEquals("what 3 question mark? 3 exclamation mark!", read("what???!!!"))
    }

    @Test
    fun onlySignsThatAreSaidAreCounted() {
        assertEquals("wait...", read("wait...", SymbolLevel.SOME))
        assertEquals("3 at", read("@@@", SymbolLevel.SOME))
        assertEquals("", read("@@@", SymbolLevel.NONE))
        val listed = signs.keys
        assertEquals("3 hash", read("### @@@", SymbolLevel.CHOSEN, chosen = ChosenSymbols(setOf('#'), false, listed)))
        // left to the voice: counted where the voice says each one
        assertEquals("a 5 backslash b", read("a \\\\\\\\\\ b", SymbolLevel.VOICE) { _, _ -> true })
        assertEquals("a ----- b", read("a ----- b", SymbolLevel.VOICE) { _, _ -> false })
        assertEquals("a ----- b", read("a ----- b", SymbolLevel.VOICE) { with, _ -> with == "a - b" })
    }

    @Test
    fun rowsOfEmojiAreCounted() {
        val joy = faces.getValue("😂")
        val heart = faces.getValue("❤")
        for (level in SymbolLevel.entries) {
            assertEquals("$level", "ok 5 $joy", read("ok 😂😂😂😂😂", level))
            assertEquals("$level", "ok 2 $joy", read("ok😂😂", level))
            assertEquals("$level", "3 $heart", read("❤️❤️❤️", level))
            assertEquals("$level", "2 $joy, 3 $heart end", read("😂😂❤️❤️❤️end", level))
            assertEquals("$level", "ok", read("ok 😂😂", level, emoji = false))
        }
        assertEquals("$joy", read("😂"))
        val flag = faces.getValue("🇰🇿")
        assertEquals("2 $flag", read("🇰🇿🇰🇿"))
        // another skin or another person is another emoji
        val family = "👩‍💻"
        assertEquals("3 ${faces.getValue(family)}", read(family.repeat(3)))
        assertTrue(read("👍👍🏽").let { !it.startsWith("2") })
    }

    @Test
    fun everySignIsCountedInEveryLanguage() {
        for (l in assets.resolve("symbols").list()!!.map { it.removeSuffix(".tsv") }) {
            val table = table(l)
            for (c in "!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~№€") {
                val said = read("a ${"$c".repeat(5)} b", table = table)
                val name = table.getValue(c).name
                assertTrue("$l $c $said", said.startsWith("a 5 $name") && said.endsWith(" b") && said.split(name).size == 2)
            }
        }
    }

    @Test
    fun charactersOfTheAppsOwnUseAreNotTakenForMarks() = assertEquals("a b 3 $star", read("a\uE800b ***").replace(Regex(" +"), " "))
}
