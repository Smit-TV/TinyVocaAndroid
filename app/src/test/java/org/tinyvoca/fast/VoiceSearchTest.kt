package org.tinyvoca.fast

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.util.Locale

class VoiceSearchTest {
    private fun pack(id: String, locale: String, name: String, vararg voices: Pair<String, String>, hidden: Boolean = false) = VoicePackage(
        id, "", "", locale.take(2), locale, name, "", null, hidden, emptyList(), emptyList(), 0,
        voices.mapIndexed { i, (voice, gender) -> Speaker("$id-$i", voice, gender, i, id) }, false)

    private val search = VoiceSearch(listOf(
        pack("pl", "pl-PL", "Polski: słyszę głosy", "Polski, Agata" to "female", "Polski, Jan" to "male"),
        pack("us", "en-US", "English: one", "English, Emma (female)" to "female"),
        pack("sa", "ar-SA", "العربية", "صوت" to "male"),
        pack("eg", "ar-EG", "العربية", "صوت" to ""),
        pack("zh", "zh-CN", "中文和英文", "中文，播音员" to "male"),
        pack("dictionary", "en-US", "English dictionary", hidden = true),
    ), Locale.ENGLISH)

    private fun ids(query: String = "", locale: String? = null, gender: String? = null, installed: Boolean = false) =
        search.find(VoiceFilter(query, locale, gender, installed), setOf("us", "sa", "dictionary")).joinToString(" ") { it.first.id }

    @Test fun everythingIsShownAtFirst() = assertEquals("pl us sa eg zh", ids())

    @Test fun namesAndLanguagesAreFound() {
        assertEquals("pl", ids("agata"))
        assertEquals("pl", ids("  GLOSY slysze "))
        assertEquals("sa eg", ids("arabic"))
        assertEquals("sa", ids("arabic saudi"))
        assertEquals("us", ids("en-us"))
        assertEquals("zh", ids("播音员"))
        assertEquals("", ids("agata jan"))
        assertEquals("", ids("male"))  // not in "female"
        assertEquals("", ids("nothing"))
    }

    @Test fun filtersWorkTogether() {
        assertEquals("sa", ids(locale = "ar-SA"))
        assertEquals("pl sa zh", ids(gender = "male"))
        assertEquals("eg", ids(gender = VoiceSearch.UNKNOWN))
        assertEquals("us sa", ids(installed = true))
        assertEquals("sa", ids("arabic", gender = "male", installed = true))
        assertEquals("", ids("agata", gender = "male"))  // the man of this package is not Agata
        assertEquals(listOf("male", "female", VoiceSearch.UNKNOWN), search.genders)
    }

    @Test fun onlyVoicesThatFitAreCounted() {
        fun count(filter: VoiceFilter) = search.find(filter, emptySet()).sumOf { it.second }
        assertEquals(6, count(VoiceFilter()))
        assertEquals(1, count(VoiceFilter("agata")))
        assertEquals(2, count(VoiceFilter("polish")))
        assertEquals(1, count(VoiceFilter("polish", gender = "male")))
        assertEquals(0, count(VoiceFilter("nothing")))
    }

    @Test fun languagesAreFoundByAnyOfTheirNames() {
        fun found(query: String) = VoiceSearch.languageMatches(query, "ru-RU", "Russisch (Russland)")
        for (query in listOf("", " ", "russ", "Russian", "русс", "ru", "russland russ", "Росс")) assertTrue(query, found(query))
        for (query in listOf("french", "ussian", "russian french")) assertFalse(query, found(query))
    }
}
