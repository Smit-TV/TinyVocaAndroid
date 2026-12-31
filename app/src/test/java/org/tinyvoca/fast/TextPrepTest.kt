package org.tinyvoca.fast

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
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

    @Test fun formulasStayWithTheTextAroundThem() {
        fun runs(text: String) = TextPrep.splitByScript(text) { a, b -> a == b }.map { it.second }
        for (text in listOf("Решите 2x + 3 = 7", "Пусть x = 5, тогда y² = 9", "Формула (a+b)^2 = c", "x - 3 = 0 это уравнение")) assertEquals(listOf(text), runs(text))
        assertEquals(listOf("Открой", "file x", "сейчас"), runs("Открой file x сейчас"))
        assertEquals(listOf("Витамин", "C", "полезен"), runs("Витамин C полезен"))
        assertEquals(listOf("x + 5 = 10"), runs("x + 5 = 10"))
        assertEquals(2, runs("Привет, solve 2x = 6").size)
    }

    /** A single Greek letter is a sign, and a unit with one stays whole; Greek words and a letter alone are Greek. */
    @Test
    fun greekSignsGoWithTheWordsAround() {
        fun runs(text: String) = TextPrep.splitByScript(text) { a, b -> a == b }
        assertEquals(listOf("Cyrillic" to "Резистор 10 kΩ и 3 MΩ"), runs("Резистор 10 kΩ и 3 MΩ"))
        assertEquals(listOf("Cyrillic" to "Длина 5 μm."), runs("Длина 5 μm."))
        assertEquals(listOf("Cyrillic" to "угол α"), runs("угол α"))
        assertEquals(listOf("Latin" to "TNF-α rose"), runs("TNF-α rose"))
        assertEquals(listOf("Greek" to "η", "Latin" to "Example", "Greek" to "είναι"), runs("η Example είναι"))
        assertEquals(listOf("Greek" to "α"), runs("α"))
    }

    /** What a voice for numbers gets; words with digits, formulas with letters and units stay in the text. */
    @Test
    fun numbersAreCutOut() {
        fun numbers(text: String) = TextPrep.cutNumbers(text).also { cut ->
            assertEquals(text.filter { !it.isWhitespace() }, cut.joinToString("") { it.second }.filter { !it.isWhitespace() })
        }.filter { it.first }.map { it.second }
        assertEquals(listOf(false to "Страница", true to "5", false to "из", true to "10."), TextPrep.cutNumbers("Страница 5 из 10."))
        assertEquals(listOf(true to "15:04"), TextPrep.cutNumbers("15:04"))
        assertEquals(listOf("8 700 123 45 67"), numbers("Телефон 8 700 123 45 67 занят"))
        assertEquals(listOf("2 + 2 = 4"), numbers("Пример 2 + 2 = 4 верный"))
        assertEquals(listOf("25%", "50 %"), numbers("Скидка 25% или 50 % сегодня"))
        assertEquals(listOf("(3,5)"), numbers("оценка (3,5) хорошая"))
        // a hyphen used as a dash is no formula
        assertEquals(listOf("5"), numbers("Глава - 5"))
        assertEquals(listOf("5"), numbers("5 - это число"))
        assertEquals(listOf("10"), numbers("Итого = 10"))
        // a number inside a word is cut out of it
        assertEquals(listOf(false to "а", true to "1"), TextPrep.cutNumbers("а1"))
        assertEquals(listOf(true to "5", false to "г."), TextPrep.cutNumbers("5г."))
        assertEquals(listOf(false to "дом", true to "12", false to "а, корпус", true to "3."), TextPrep.cutNumbers("дом 12а, корпус 3."))
        assertEquals(listOf(false to "Ту-", true to "154"), TextPrep.cutNumbers("Ту-154"))
        assertEquals(listOf("3"), numbers("MP3"))
        assertEquals(listOf("2"), numbers("H2O"))
        assertEquals(listOf("52"), numbers("B-52"))
        assertEquals(listOf("1.2.3"), numbers("v1.2.3"))
        assertEquals(listOf("5"), numbers("пункт 5 - а дальше"))
        assertEquals(listOf("1", "2"), numbers("а1 - а2"))
        assertEquals(listOf("2", "10"), numbers("за 2ч и 10-летний"))
        // every number: endings, formulas and units too
        assertEquals(listOf(true to "5", false to "-й этаж"), TextPrep.cutNumbers("5-й этаж"))
        assertEquals(listOf(false to "the", true to "10", false to "th"), TextPrep.cutNumbers("the 10th"))
        assertEquals(listOf(false to "x =", true to "5"), TextPrep.cutNumbers("x = 5"))
        assertEquals(listOf(false to "x-", true to "5"), TextPrep.cutNumbers("x-5"))
        assertEquals(listOf(true to "2", false to "х +", true to "3 = 7"), TextPrep.cutNumbers("2х + 3 = 7"))
        assertEquals(listOf(true to "5 + 2", false to "x² =", true to "9"), TextPrep.cutNumbers("5 + 2x² = 9"))
        assertEquals(listOf(false to "sin(x) =", true to "1"), TextPrep.cutNumbers("sin(x) = 1"))
        assertEquals(listOf(false to "сила", true to "5", false to "\u2126"), TextPrep.cutNumbers("сила 5 \u03a9"))
        assertEquals(listOf(true to "5", false to "k\u2126"), TextPrep.cutNumbers("5k\u2126"))
        assertEquals(listOf(true to "10", false to "\u03bcm"), TextPrep.cutNumbers("10 \u03bcm"))
        for (text in listOf("без цифр", "5\ufe0f\u20e3", "15\ufe0f\u20e3")) assertEquals(text, emptyList<String>(), numbers(text))
    }

    /** "в", "с" and "к" before what another voice reads are words; after a number they may be units. */
    @Test
    fun prepositionsBeforeAnotherVoice() {
        for ((piece, before, after) in listOf(Triple("встреча в", null, "10:30"), Triple("к", null, "5"), Triple("работа с ", "9", "Windows")))
            assertTrue(piece, TextPrep.goesOn(piece, before, after))
        for ((piece, before, after) in listOf(Triple("с", "5", "10"), Triple("буква в", null, null), Triple("дом б", null, "5"), Triple("рукав", null, "5")))
            assertFalse(piece, TextPrep.goesOn(piece, before, after))
    }

    /** "Voice for emoji": every emoji is cut out, whole, with the signs beside it; a digit and a keyboard's sign are none. */
    @Test
    fun emojiAreCutOut() {
        val table = listOf("👍", "👍🏽", "😀", "❤", "1⃣", "👨‍👩‍👧", "★", "©").associateWith { "name" }
        fun cut(text: String) = TextPrep.cutEmoji(text, table) { it in "★©" }
        for (whole in listOf("👍", "👍🏽", "❤️", "1️⃣", "👨‍👩‍👧", "😀 👍!", "(😀)")) assertEquals(whole, listOf(true to whole), cut(whole))
        for (none in listOf("Hello, world!", "5 #1 *", "★", "Page 1", "漢字、かな", "привет")) assertEquals(none, listOf(false to none), cut(none))
        assertEquals(listOf(false to "Good", true to "👍.", false to "See you", true to "😀"), cut("Good 👍. See you 😀"))
        assertEquals(listOf(true to "😀,", false to "smile"), cut("😀, smile"))
    }

    /** "Voice for symbols": the signs that are said by name around words; those of numbers, addresses and words stay. */
    @Test
    fun symbolsAreCutOut() {
        fun cut(text: String, said: String = ",.!()&*-") = TextPrep.cutSymbols(text) { it in said }
        for (whole in listOf("★", "$", "...", "!!!")) assertEquals(whole, listOf(true to whole), cut(whole, ""))
        for (none in listOf("5%", "3.5", "C++", "#tag", "and/or", "https://a.org/b.", "me@a.org", "5 - 2", "don't", "👍", "Hello world")) assertEquals(none, listOf(false to none), cut(none))
        assertEquals(listOf(false to "Hello", true to ",", false to "world", true to "!"), cut("Hello, world!"))
        assertEquals(listOf(true to "(", false to "salt", true to "&", false to "pepper", true to ")"), cut("(salt & pepper)"))
        assertEquals("not said", listOf(false to "Hello, world!"), cut("Hello, world!", ""))
    }

    @Test
    fun loneLetters() {
        for ((text, script) in listOf("a" to "Latin", " Ж " to "Cyrillic", "بَ" to "Arabic", "あ" to "Kana", "漢" to "Han", "ab" to null, "5" to null, "," to null, "" to null))
            assertEquals(text, script, TextPrep.loneLetter(text))
    }
}
