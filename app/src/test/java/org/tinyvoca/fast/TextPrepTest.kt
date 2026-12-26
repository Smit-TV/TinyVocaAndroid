package org.tinyvoca.fast

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/** Cutting a text up for the voices must not lose any of it. */
class TextPrepTest {
    private fun String.bare() = filterNot { it.isWhitespace() }

    private val texts = listOf(
        "Привет! Это тест, Wi-Fi включён. Сәлем, қалайсың? 2 жаңа хабарлама: Google Play 3.5 — 50%.",
        "г. Москва, ул. Ленина, д. 5. А. С. Пушкин родился в 1799 г. в Москве.", "Dr. Smith met J. K. Rowling at 5 p.m. OK?! Yes... No",
        "aа Wi-Фи iPhone-ды 12 abc34где", "한국어 日本語のテキスト 中文 עברית العربية ελληνικά हिन्दी", "123", "...", "5 % \n\n второй абзац\nthird line",
        "  в начале пробелы и в конце  ", "«Кавычки», (скобки) [и] {прочее}; a/b/c_d @user #tag https://example.com/a?b=c&d=e",
        "Бірінші сөйлем. Второе предложение. Third sentence. Төртінші сөйлем!", "x".repeat(2000), "слово ".repeat(400),
        "1. Первый 2. Второй 3) Третий", "Меня зовут И. Я живу здесь. Это он и я. Потом дождь.",
    )

    @Test
    fun runsOfScriptsKeepTheWholeText() {
        for (text in texts) for (kazakh in listOf(null, true, false)) for (same in listOf(true, false)) {
            val runs = TextPrep.splitByScript(text, kazakh) { a, b -> same || a == b }
            assertEquals(text.bare(), runs.joinToString("") { it.second }.bare())
        }
    }

    @Test
    fun belarusianIsNotTakenForKazakh() {
        fun runs(text: String, kazakh: Boolean, sharesI: Boolean) = TextPrep.splitByScript(text, kazakh, sharesI) { a, b -> a == b }.map { it.first }
        val kk = TextPrep.KAZAKH
        for (text in listOf("Вітаю", "Мінск і Гродна. Сёння цёплы дзень, і ў парку ціха.")) assertEquals(text, listOf("Cyrillic"), runs(text, false, true))
        assertEquals(listOf(kk), runs("Вітаю", false, false))  // with a Russian voice for the rest, as before
        assertEquals(listOf(kk), runs("Кітап", true, false))  // a Kazakh main voice
        assertEquals(listOf(kk), runs("Қайырлы күн, әлем!", false, true))
        assertEquals(listOf("Cyrillic", kk), runs("Вітаю, сябры! Қайырлы күн, әлем!", false, true))
    }

    @Test
    fun sentencesKeepTheWholeText() {
        for (text in texts) for (symbols in listOf(SettingsState.DEFAULT_SYMBOLS, ".", ",", "")) {
            val pieces = TextPrep.splitSentences(text, symbols)
            assertEquals(text.bare(), pieces.joinToString("").bare())
            assertEquals(text.bare(), TextPrep.splitFirstClause(pieces).joinToString("").bare())
        }
    }

    @Test
    fun randomTextsAreKept() {
        val random = java.util.Random(1)
        val signs = "аәбқw zя1 2.,!?;:…—\n\"«»()-'éשع中あ한  ..  "
        repeat(3000) {
            val text = String(CharArray(random.nextInt(80)) { signs[random.nextInt(signs.length)] })
            val runs = TextPrep.splitByScript(text, random.nextBoolean()) { a, b -> a == b }
            assertEquals(text.bare(), runs.joinToString("") { it.second }.bare())
            val pieces = TextPrep.splitFirstClause(TextPrep.splitSentences(text, SettingsState.DEFAULT_SYMBOLS))
            assertEquals(text.bare(), pieces.joinToString("").bare())
        }
    }

    @Test
    fun initialsAndShortFormsStayWithTheirWord() {
        val s = SettingsState.DEFAULT_SYMBOLS
        assertEquals(listOf("А. С. Пушкин жил тут.", "Да."), TextPrep.splitSentences("А. С. Пушкин жил тут. Да.", s))
        assertEquals(listOf("г. Москва, ул. Ленина."), TextPrep.splitSentences("г. Москва, ул. Ленина.", s))
        assertEquals(listOf("Dr. Smith left.", "Bye."), TextPrep.splitSentences("Dr. Smith left. Bye.", s))
        assertEquals(listOf("План А.", "Далее"), TextPrep.splitSentences("План А.\nДалее", s))
    }

    @Test
    fun decoratedLettersBecomePlain() {
        assertEquals("hello full HELLO", TextPrep.plainLetters("𝓱𝓮𝓵𝓵𝓸 ｆｕｌｌ 🄷🄴🄻🄻🄾"))
        assertEquals("hello", TextPrep.plainLetters("ʜᴇʟʟᴏ"))
        assertEquals("find 1 soft", TextPrep.plainLetters("ﬁnd ① so\u00adft").replace(Regex(" +"), " "))
        for (kept in listOf("Привет, мир!", "naïve ąęǫ", "m² ½", "日本語", "👍🏽 ок", "العربية", "🅰️"))
            assertEquals(kept, TextPrep.plainLetters(kept))
    }

    @Test
    fun wordsOfOtherAlphabetsAreFound() {
        assertEquals(listOf("Wi-Fi", "Google"), TextPrep.foreignWords("Включите «Wi-Fi», потом Google.", "Cyrillic"))
        assertTrue(TextPrep.foreignWords("Қазақ және орыс", TextPrep.KAZAKH).isEmpty())
        assertTrue(TextPrep.foreignWords("日本語のテキスト", "Kana").isEmpty())
        assertEquals("Включите «ВИФИ», потом", TextPrep.replaceWords("Включите «Wi-Fi», потом", setOf("Wi-Fi")) { "ВИФИ" })
    }

    @Test
    fun aLongStartIsCutBetweenWords() {
        val long = "some plain words without any marks that go on and on ".repeat(6).trim()
        val cut = TextPrep.splitLongStart(listOf(long, "Next."))
        assertEquals(3, cut.size)
        assertEquals(long, cut[0] + " " + cut[1])
        assertTrue(cut[0].length in 90..160)
        assertEquals("Next.", cut[2])
        val short = listOf("some plain words without any marks")
        assertEquals(short, TextPrep.splitLongStart(short))
    }

    @Test
    fun longArabicIsCutBeforeAnd() {
        val text = "تفتح المكتبة أبوابها كل صباح للطلاب والزوار الذين يبحثون عن كتب قديمة أو جديدة في غرف واسعة مضيئة وقد يجلس بعضهم قرب النافذة وهو يقرأ قصة قصيرة " +
            "وقد يكتب آخرون ملاحظات طويلة عن رحلات البحارة أو يرسمون خرائط الجزر البعيدة على أوراق كبيرة ومع اقتراب المساء تطفئ الموظفة المصابيح بهدوء"
        val cut = TextPrep.splitArabic(listOf(text, "مرحبا"), true)
        assertEquals("$text مرحبا", cut.joinToString(" "))
        assertTrue("$cut", cut[0].length in 30..84 && cut.all { it.length <= 250 } && cut.size > 3)
        assertTrue("$cut", cut.drop(1).dropLast(1).all { it[0] == 'و' })
        assertTrue(TextPrep.splitArabic(listOf(text), false)[0].length in 90..250)
        assertEquals(listOf("تم تحديث التطبيق بنجاح"), TextPrep.splitArabic(listOf("تم تحديث التطبيق بنجاح"), true))
        val numbers = "٥٥٥ ٠١ ٠٢ ".repeat(40).trim()
        assertEquals(listOf(numbers), TextPrep.splitArabic(listOf(numbers), true))
        val clause = "أعلنت وزارة الصحة اليوم، أن عدد الحالات الجديدة انخفض بشكل ملحوظ خلال الأسبوع"
        assertEquals("أعلنت وزارة الصحة اليوم،", TextPrep.splitFirstClause(listOf(clause))[0])
    }

    @Test
    fun theFirstLineOfAListIsNotWaitedForWithTheOthers() {
        val lines = "some-app-20250310.apk\n31.207 MB 2025-03-10 09:40\n64 downloads"
        assertEquals(lines, TextPrep.breakList(lines))
        assertEquals(lines, TextPrep.breakList(lines.replace('\n', ' ')))
        assertEquals(listOf("some-app-20250310.apk", lines.substringAfter('\n')), TextPrep.splitLines(lines))
        for (same in listOf("a.txt 5 KB", "Open the file notes.txt and read the first of the many pages in it, then the 2nd, then all the others too.",
            "The train leaves at 9:40 PM and gets there at 23:10, or on 2025-03-10 09:40:33 if it is late, which is not good.",
            "one two three four five 555 01 02 03 555 01 02 03 555 01 02 03")) assertEquals(same, TextPrep.breakList(same))
        val sentence = "This is a sentence that somebody wrote in two lines, breaking it at the end of the first\nline, as in old mail."
        assertEquals(listOf(sentence), TextPrep.splitLines(sentence))
    }

    @Test
    fun otherAlphabetsAreLeftOut() {
        assertEquals("64", TextPrep.ownText("64 下载", "Latin"))
        assertEquals("app 5 MB", TextPrep.ownText("下载app 5 MB", "Latin"))
        assertEquals("A B", TextPrep.ownText("A中文B", "Latin"))
        for (none in listOf("《中文》，中文。", "こんにちは", "안녕", "हिन्दी", "ελληνικά", "Привет!")) assertEquals("", TextPrep.ownText(none, "Latin"))
        for (same in listOf("Hello, world!", "πr² = 5 μm", "...", "👍", "naïve café")) assertEquals(same, TextPrep.ownText(same, "Latin"))
        assertEquals("Привет, Google", TextPrep.ownText("Привет, Google", "Cyrillic"))
        assertEquals("Қазақ", TextPrep.ownText("Қазақ", TextPrep.KAZAKH))
        assertEquals("हिन्दी", TextPrep.ownText("हिन्दी", "Devanagari"))
        assertEquals("日本語のテキスト", TextPrep.ownText("日本語のテキスト", "Kana"))
        assertEquals("", TextPrep.ownText("日本語", "Hangul"))
    }

    @Test
    fun equationsAreReadOneByOne() {
        assertEquals(listOf("x=2", "y=-5"), TextPrep.splitEquations("x=2\ny=-5"))
        assertEquals(listOf("one line\ny=-5"), TextPrep.splitEquations("one line\ny=-5"))
        assertEquals(listOf("x=2"), TextPrep.splitEquations("x=2"))
        assertEquals(listOf("two\nlines", "x=2", "y=-5", "the end"), TextPrep.splitEquations("two\nlines\nx=2\ny=-5\nthe end"))
    }

    @Test
    fun aLongStartIsNotCutAtNumbers() {
        val numbers = "12 345 678 90 ".repeat(20).trim()
        assertEquals(listOf(numbers), TextPrep.splitLongStart(listOf(numbers)))
        val answers = (1..30).joinToString(" ") { "2.$it C" }
        val (start, rest) = TextPrep.splitLongStart(listOf(answers))
        assertTrue(start, start.endsWith(" C") && rest.startsWith("2.") && start.length < 80)
        val mixed = "word ".repeat(17) + "call 555 01 02 03 now " + "word ".repeat(30).trim()
        val cut = TextPrep.splitLongStart(listOf(mixed))
        assertEquals(2, cut.size)
        assertTrue(cut[0], "555 01 02 03" in cut[0] || "555 01 02 03" in cut[1])
        assertTrue(!cut[0].last().isDigit() && !cut[1].first().isDigit())
    }
}
