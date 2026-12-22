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
}
