package org.tinyvoca.fast

import org.junit.Assert.assertEquals
import org.junit.Test
import java.util.Locale

class LanguageOrderTest {
    private val all = listOf("ru-RU" to "Russian", "en-US" to "English US", "en-GB" to "English UK", "de-DE" to "German", "he-IL" to "Hebrew",
        "ar-SA" to "Arabic Saudi", "ar-001" to "Arabic World", "cs-CZ" to "Čeština", "da-DK" to "Danish")

    private fun order(phone: String, vararg installed: String) =
        Catalog.ordered(all, phone.split(" ").map { Locale.forLanguageTag(it) }, installed.toSet(), Locale.ENGLISH).joinToString(" ") { it.first }

    @Test fun phoneThenInstalledThenAlphabet() =
        assertEquals("en-US ru-RU da-DK he-IL ar-SA ar-001 cs-CZ en-GB de-DE", order("en-US ru-RU", "he-IL", "da-DK", "ru-RU"))

    @Test fun anotherCountryTakesTheUsualEntry() {
        assertEquals("ar-001 en-US en-GB ar-SA cs-CZ da-DK de-DE he-IL ru-RU", order("ar-MA en-AU en-GB"))
        assertEquals("he-IL", order("iw-IL").substringBefore(' '))
    }

    @Test fun aLanguageWithoutVoicesIsLeftOut() = assertEquals("ru-RU", order("is-IS ru-KZ en-US").substringBefore(' '))

    @Test fun japaneseHasTwoAlphabets() {
        assertEquals(listOf("Kana", "Han"), TextPrep.scriptsOfLanguage("ja"))
        assertEquals(listOf("Cyrillic"), TextPrep.scriptsOfLanguage("ru"))
    }
}
