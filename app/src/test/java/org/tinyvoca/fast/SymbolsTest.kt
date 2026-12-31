package org.tinyvoca.fast

import java.io.File
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/** With "all symbols", each sign is said, wherever it stands and in every language. */
class SymbolsTest {
    private val assets = File("src/main/assets")
    private val languages = assets.resolve("symbols").list()!!.map { it.removeSuffix(".tsv") }

    private fun emoji(l: String) = assets.resolve("emoji/$l.tsv").readLines().filter { '\t' in it }.associate { it.substringBefore('\t') to it.substringAfter('\t') }

    private fun table(l: String): Map<Char, TextRules.Symbol> =
        emoji(l).filter { it.key.length == 1 }.map { it.key[0] to TextRules.Symbol(it.value, false) }.toMap() +
            assets.resolve("symbols/$l.tsv").readLines().map { it.split('\t') }.filter { it.size >= 3 && it[0].length == 1 }
                .associate { it[0][0] to TextRules.Symbol(it[1], it[2] == "all") }

    private val en = table("en")
    private val signs = ((0x21..0xFF) + (0x2010..0x2BFF) + (0x3001..0x303F) + (0xFF01..0xFF65)).map { it.toChar() }.filter(TextRules::isSign)
    private fun read(text: String, level: SymbolLevel = SymbolLevel.ALL, reads: Boolean = false) =
        TextRules.symbols(text, level, en) { _, _ -> reads }

    @Test
    fun everySignIsSaidInEveryLanguage() {
        for (l in languages) {
            val table = table(l)
            for (c in signs) {
                val name = TextRules.find(c, table, any = true)?.name
                assertTrue("$l U+${c.code.toString(16)} $c", name != null && name.any { it.isLetter() })
                // beside spaces, numbers and other signs; the front end is not relied on
                for (text in listOf("a $c b", "$c", "($c)", "a$c", "${c}5", "5$c", "$c$c")) {
                    val said = TextRules.symbols(text, SymbolLevel.ALL, table) { _, _ -> false }
                    // "-5" is "minus 5" and ".5" "dot 5"
                    val inside = when (c) { '-' -> table['\u2212']; '.' -> table['\u2024']; else -> null }?.name
                    assertTrue("$l \"$text\": \"$said\"", name!! in said || inside != null && inside in said)
                }
            }
        }
    }

    @Test
    fun keyboardSignsHaveNamesOfTheLanguage() {
        for (l in languages) {
            val table = table(l)
            for (c in "!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~№€") assertTrue("$l has no name for $c", c in table)
        }
    }

    @Test
    fun nothingButInvisibleMarksReachesTheEmojiStepUnsaid() {
        for (c in signs) assertTrue("$c", TextPrep.emoji("a $c b", emoji("en"), true, keepSigns = true).replace(Regex("[ab ]"), "").isNotEmpty())
        assertEquals("→ — ≠ ok", TextPrep.emoji("→ — ≠ ok", emoji("en"), false, keepSigns = true))
        assertEquals("ok ", TextPrep.emoji("ok 👍", emoji("en"), false, keepSigns = true))
    }

    @Test
    fun numbersAndWords() {
        assertEquals("3.5 1,000 1,234.50", read("3.5 1,000 1,234.50"))
        assertEquals("15 colon 04", read("15:04"))
        assertEquals("15 colon 04", read("15:04", reads = true))
        assertEquals("1 colon 02 colon 03.", read("1:02:03.").replace(" period.", "."))
        assertEquals("22 dot 12 dot 2026", read("22.12.2026"))
        assertEquals("15:04 22.12.2026", read("15:04 22.12.2026", SymbolLevel.SOME))
        assertEquals("don't", read("don't"))
        assertEquals("well dash known", read("well-known"))
        assertEquals("10 dash 20", read("10-20"))
        assertEquals("1 right paren", read("1)"))
        assertEquals("hash 5", read("#5"))
        assertEquals("50%", read("50%", reads = true))
        assertEquals("50 percent", read("50%"))
        assertEquals("a right arrow b", read("a → b"))
        assertEquals("5 2", read("5²"))
        assertEquals("1/2", read("½"))
        // the other levels
        assertEquals("well-known 10-20 22/12", read("well-known 10-20 22/12", SymbolLevel.SOME))
        assertEquals("(a) at b", read("(a) @ b", SymbolLevel.SOME))
        assertEquals("-5 a b", read("-5 a (b", SymbolLevel.NONE))
    }

    @Test
    fun signsAreNamedAsPeopleSayThem() {
        assertEquals("a plus b equals c", read("a + b = c"))
        assertEquals("minus 5", read("-5"))
        assertEquals("a dash b", read("a - b"))
        assertEquals("user at example dot com", read("user@example.com"))
        assertEquals("node dot js period.", read("node.js."))
        assertEquals("my underscore file dot txt", read("my_file.txt"))
        for (l in languages) {
            val table = table(l)
            // no name holds the sign itself, or the words of the Unicode standard
            for (c in "+-=#@&*<>_/\\") {
                val name = table.getValue(c).name
                assertTrue("$l $c: $name", c !in name)
                assertTrue("$l $c: $name", Regex("(?i)\\b(sign|zeichen|signe|signo|segno|sinal|teken|знак|белгісі|işareti|belgisi|znak|dấu)\\b|sign$|zeichen$|teken$|記号|符号|기호").find(name) == null)
            }
        }
    }

    /** Every site and file name, not only ".com". */
    @Test
    fun addressesAreReadWithTheirPoints() {
        for ((text, said) in listOf("mysite.kz" to "mysite dot kz", "place.rf, town.su." to "place dot rf, town dot su.", "сайт.рф" to "сайт dot рф",
            "MAIL.RU" to "MAIL dot RU", "t.me/abc" to "t dot me/abc", "https://my.example.kz/a" to "https://my dot example dot kz/a",
            "www.example.museum" to "www dot example dot museum", "my-notes.txt" to "my-notes dot txt", "news.co.uk" to "news dot co dot uk",
            "user@example.kz" to "user@example dot kz"))
            assertEquals(said, TextRules.addresses(text, "dot", null))
        for (text in listOf("I went home.It rained", "e.g.", "т.е.", "и т.д.", "г.москва", "U.S.A.", "3.5", "22.12.2026", "192.168.1.1", "a. b", "Hello...", "5.kg", "p.m.", "e.g.in"))
            assertEquals(text, TextRules.addresses(text, "dot", "at"))
        assertEquals("user at example dot kz", TextRules.addresses("user@example.kz", "dot", "at"))
    }

    @Test
    fun plusPlusAndSharp() {
        fun named(text: String, language: String = "en") = TextRules.signedNames(text, language, table(language).getValue('+').name)
        assertEquals("C plus plus", named("C++"))
        assertEquals("I write C plus plus, C sharp and F sharp.", named("I write C++, C# and F#."))
        assertEquals("C plus plus 17", named("C++17"))
        assertEquals("C плюс плюс и C шарп", named("C++ и C#", "ru"))
        assertEquals("C 加 加", named("C++", "zh"))
        for (text in listOf("2 + 2", "a+b", "#5", "ABC#", "C#5", "C##", "a # b", "++", "+++")) assertEquals(text, named(text))
        assertEquals("C шарп", named("C#", "sr"))
        assertEquals("C шарп", named("C#", "bg"))
        assertEquals("C++ C#", TextRules.signedNames("C++ C#", "en", "plus") { false })
        assertEquals("C plus plus", read("C++"))
    }

    /** Only the chosen symbols are said; the others are left out, and punctuation and numbers stay as they are. */
    @Test
    fun onlyChosenSymbolsAreSaid() {
        val listed = assets.resolve("symbols/en.tsv").readLines().filter { it.isNotBlank() }.map { it[0] }.filter { it !in TextRules.INSIDE }.toSet()
        fun read(text: String, chosen: String, others: Boolean = false, reads: Boolean = false) =
            TextRules.symbols(text, SymbolLevel.CHOSEN, en, ChosenSymbols(chosen.toSet(), others, listed)) { _, _ -> reads }
        assertEquals("a at b c", read("a @ b # c", "@"))
        assertEquals("a b hash c", read("a @ b # c", "#"))
        assertEquals("(a), b.", read("(a), b.", ""))
        assertEquals("left paren a), b.", read("(a), b.", "("))
        assertEquals("a comma, b.", read("a, b.", ","))
        assertEquals("15:04 22.12.2026 3.5 1,000 -5 10-20 22/12", read("15:04 22.12.2026 3.5 1,000 -5 10-20 22/12", ""))
        assertEquals("15 colon 04 3.5 1,000", read("15:04 3.5 1,000", ":.,"))
        assertEquals("50 and 5", read("50% and $5", "", reads = true))
        assertEquals("50% and $5", read("50% and $5", "%$", reads = true))
        assertEquals("50 percent", read("50%", "%"))
        assertEquals("50 percent", read("50％", "%"))
        assertEquals("and or 5 km/h n/a", read("and/or 5 km/h n/a", ""))
        assertEquals("and slash or", read("and/or", "/"))
        assertEquals("don't well-known", read("don't well-known", "'"))
        assertEquals("a b", read("a → b", "@"))
        assertEquals("a right arrow b", read("a → b", "", others = true))
        assertEquals("a b", read("a @ b", "", others = true))
        assertEquals("5 2", read("5²", ""))
        for (c in listed) {
            assertTrue("$c", TextRules.find(c, en, true)!!.name in read("a $c b", "$c"))
            assertTrue("$c", TextRules.find(c, en, true)!!.name !in read("a $c b", listed.joinToString("").replace("$c", "")))
        }
    }

    @Test
    fun vowelSignsAreNeverTakenOut() {
        for (level in SymbolLevel.entries) for (text in listOf("हिन्दी", "می‌روم", "كِتَابٌ", "తెలుగు", "සිංහල"))
            assertEquals(text, TextRules.symbols(text, level, en) { _, _ -> false })
    }

    @Test
    fun longNumbersDigitByDigit() {
        for ((text, read) in listOf("1234567890" to "1 2 3 4 5 6 7 8 9 0", "call +79991234567." to "call +7 9 9 9 1 2 3 4 5 6 7.",
            "id1234567kg" to "id 1 2 3 4 5 6 7 kg", "٠١٢٣٤٥٦" to "٠ ١ ٢ ٣ ٤ ٥ ٦",
            "123456" to "123456", "1,234,567" to "1,234,567", "3.14159265" to "3.14159265", "12345678.5" to "12345678.5",
            "+7 999 123 4567" to "+7 999 123 4567", "22.12.2026 15:04" to "22.12.2026 15:04"))
            assertEquals(read, TextRules.digitByDigit(text))
    }

    /** At every level, "voice" too: ² and ½ are numbers, not signs. */
    /** Vietnamese says "m²" and "5²", and nothing for the sign after another word. */
    @Test
    fun aRaisedNumberAfterAWordIsSaid() {
        val russian = { with: String, _: String -> with == "5 м²" }
        assertEquals("дом 2 50 м² 5 2", TextRules.smallNumbers("дом² 50 м² 5²", russian))
        val reads = { with: String, _: String -> with == "5²" }
        assertEquals("nhà 2 rộng 50 m² và 5²", TextRules.smallNumbers("nhà² rộng 50 m² và 5²", reads))
    }

    @Test
    fun smallNumbersAreSaid() {
        for ((text, said) in listOf("5 м²" to "5 м 2", "10²" to "10 2", "10¹²" to "10 12", "H₂O" to "H 2 O", "½" to " 1/2",
            "2½ кг" to "2 1/2 кг", "10" to "10", "5 м" to "5 м")) {
            assertEquals(said, TextRules.smallNumbers(text) { _, _ -> false })
            assertEquals(text, TextRules.smallNumbers(text) { _, _ -> true })
        }
    }

    @Test
    fun unitsAreNotAbbreviations() {
        for (text in listOf("5 min", "5min", "10 мин.", "15 см.", "15\u00a0см."))
            assertEquals(text, TextRules.words(text, "", true))
        assertEquals("смотри рисунок", TextRules.words("см. рисунок", "", true))
    }

    @Test
    fun importedNamesKeepApart() {
        assertEquals("imported-my-voice-2", VoiceStore.importedId("My voice_2"))
        val names = listOf("Голос", "Дауыс", "صوت", "Голос 2", "Дауыс 2", "!!!")
        assertEquals(names.size, names.map(VoiceStore::importedId).toSet().size)
        for (n in names) assertTrue(VoiceStore.importedId(n), VoiceStore.importedId(n).matches(Regex("imported-[a-z0-9-]+")))
    }
}
