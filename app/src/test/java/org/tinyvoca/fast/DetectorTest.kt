package org.tinyvoca.fast

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Test
import java.io.File

/** Languages that share an alphabet. The model is not in the app: TVF_VOICES names a folder that has language-detector/. */
class DetectorTest {
    private val detector by lazy {
        val folder = File(System.getenv("TVF_VOICES") ?: "none", Detector.PACKAGE.id)
        assumeTrue("The model is not here", File(folder, Detector.PACKAGE.files[0].dest).exists())
        Detector.load(folder)
    }

    /** What MediaPipe's own library (1.5.0) says about these. */
    @Test
    fun itSaysWhatMediaPipeSays() {
        for ((text, language, p) in listOf(Triple("Settings", "en", 0.61101f), Triple("Настройки", "bg", 0.66112f), Triple("Қосымша", "kk", 0.99963f),
            Triple("Open the menu", "en", 0.85406f), Triple("Барлық дауыстарды жою", "kk", 0.99666f), Triple("إعدادات", "ar", 0.94418f),
            Triple("The quick brown fox jumps over the lazy dog and runs into the forest.", "en", 0.99984f)))
            assertEquals(text, p, detector.likelihood(text, listOf(language)).getValue(language), 0.02f)
        assertTrue(Detector.LANGUAGES.filterNot(detector::knows).toString(), Detector.LANGUAGES.all(detector::knows))
    }

    @Test
    fun onlyWhatIsSureIsAnswered() {
        val cyrillic = listOf("ru", "kk")
        assertEquals("kk", detector.language("дауыстар", cyrillic))
        assertEquals("ru", detector.language("Настройки", cyrillic))
        assertEquals("de", detector.language("Bitte schließen Sie das Fenster", listOf("en", "de")))
        assertEquals("en", detector.language("Please close the window", listOf("en", "de")))
        // a lower percentage lets more through, a higher one less
        val open = "Stimme"; val answers = Detector.SURENESS.map { detector.language(open, listOf("en", "de"), words = it) }
        assertEquals("$answers", answers.sortedBy { it == null }, answers)
        assertEquals("de", answers.first())
        assertNull("words and longer text apart", detector.language("Settings", listOf("en", "nl"), words = 100, texts = 50))
        assertNull(detector.language("Radio", listOf("en", "de")))
        assertNull("Dutch is neither", detector.language("De kinderen spelen vandaag buiten in de tuin", listOf("en", "de")))
        for (odd in listOf("", " ", "𝔄", "\ud83d", "a".repeat(5000), "\u0000")) detector.language(odd, cyrillic)
    }

    @Test
    fun sentencesKeepAllOfTheText() {
        for (text in listOf("One. Two!\nThree", "1. Eins\n2. Zwei", "Version 2.5 is here... Yes", "\n\n", "z. B. so. 7", ""))
            assertEquals(text, TextPrep.sentences(text).joinToString(""))
        assertEquals(listOf("1. Eins\n", "2. Zwei"), TextPrep.sentences("1. Eins\n2. Zwei"))
        assertEquals(listOf("Hallo! ", "OK 7"), TextPrep.sentences("Hallo! OK 7"))
        assertEquals("Открой в", TextPrep.only("Открой Google в 5!", "Cyrillic"))
        assertEquals("Cyrillic", TextPrep.mostLettersIn("Открой Wi-Fi"))
    }
}
