package org.tinyvoca.fast

import java.text.Normalizer
import java.util.Locale

/** What the search screen is asked for; `locale` and `gender` null: any. */
data class VoiceFilter(val query: String = "", val locale: String? = null, val gender: String? = null, val installed: Boolean = false)

/**
 * Finds voice packages by the names of the voices and languages. Each word of the query has to begin a word of the same
 * speaker ("male" does not find "female"), without regard to capitals and accents.
 */
class VoiceSearch(packages: Collection<VoicePackage>, ui: Locale = Locale.getDefault()) {
    private class Entry(val pack: VoicePackage, val speakers: List<Pair<String, String>>)  // gender, text to search

    private val entries = packages.filter { !it.hidden }.map { p ->
        val l = Locale.forLanguageTag(p.locale)
        val shared = listOf(p.name, p.locale, Catalog.displayName(p.locale), l.getDisplayName(ui), l.getDisplayName(Locale.ENGLISH), l.getDisplayName(l))
            .joinToString(" ")
        Entry(p, p.speakers.map { gender(it.gender) to plain("$shared ${it.name}") })
    }

    /** The genders that voices have, in the order of the menu. */
    val genders: List<String> = entries.flatMap { e -> e.speakers.map { it.first } }.toSet().let { found -> GENDERS.filter { it in found } }

    /** The packages with a voice that fits, each with the number of such voices. */
    fun find(filter: VoiceFilter, installed: Set<String>): List<Pair<VoicePackage, Int>> {
        val words = plain(filter.query).split(' ').filter { it.isNotEmpty() }
        return entries.filter { (filter.locale == null || it.pack.locale == filter.locale) && (!filter.installed || it.pack.id in installed) }
            .map { e -> e.pack to e.speakers.count { (gender, text) -> (filter.gender == null || gender == filter.gender) && words.all { begins(text, it) } } }
            .filter { it.second > 0 }
    }

    companion object {
        const val UNKNOWN = "unknown"
        private val GENDERS = listOf("male", "female", "neutral", UNKNOWN)
        private val MARKS = Regex("[\u0300-\u036f\u064b-\u0652\u0670]")
        private val SPACES = Regex("\\s+")
        private val ALIKE = mapOf('ł' to 'l', 'ı' to 'i', 'ø' to 'o', 'đ' to 'd')

        fun gender(value: String) = if (value in GENDERS) value else UNKNOWN

        private fun plain(text: String): String {
            val bare = Normalizer.normalize(text, Normalizer.Form.NFKD).lowercase(Locale.ROOT).replace(MARKS, "")
            return SPACES.replace(String(CharArray(bare.length) { ALIKE[bare[it]] ?: bare[it] }), " ").trim()
        }

        /** Does every word of the query begin a word of the text, or of the names of the language? */
        fun languageMatches(query: String, locale: String, name: String): Boolean {
            val l = Locale.forLanguageTag(locale)
            val text = plain("$name $locale ${l.getDisplayName(Locale.ENGLISH)} ${l.getDisplayName(l)}")
            return plain(query).split(' ').all { it.isEmpty() || begins(text, it) }
        }

        /** Chinese and Japanese have no spaces: there a word may be found anywhere. */
        private fun begins(text: String, word: String): Boolean {
            val anywhere = word[0].code in 0x3040..0x30ff || Character.isIdeographic(word.codePointAt(0))
            var at = text.indexOf(word)
            while (at >= 0) {
                if (anywhere || at == 0 || !text[at - 1].isLetterOrDigit()) return true
                at = text.indexOf(word, at + 1)
            }
            return false
        }
    }
}
