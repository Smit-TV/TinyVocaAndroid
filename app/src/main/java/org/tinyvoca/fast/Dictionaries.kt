package org.tinyvoca.fast

import android.content.Context
import org.json.JSONObject
import java.io.File
import java.security.MessageDigest

/** One extra pronunciation dictionary (assets/dictionaries/index.json, made by scripts/make_dictionaries.py). */
data class PronunciationDictionary(
    val id: String,
    val language: String,
    val name: String,
    val nameRu: String,
    val license: String,
    val author: String,
    val url: String,
    val entries: Int,
    val size: Long,
    val sha256: String,
) {
    fun displayName(context: Context): String =
        if (context.resources.configuration.locales[0].language == "ru" && nameRu.isNotEmpty()) nameRu else name
}

/** What the user chose for one language in Settings > Pronunciation dictionaries. */
data class DictionaryChoice(
    val enabled: Boolean = false,
    /** a [PronunciationDictionary] id; empty: the language's first (most accurate) one */
    val id: String = "",
    /** use it before the built-in dictionary, not only for the words that one lacks */
    val prefer: Boolean = false,
)

/**
 * The extra pronunciation dictionaries of English and Russian. They ship in the APK (data only:
 * words and pronunciations) and are copied to the app's files the first time one is used, since the
 * Python front ends read them by path. The copy is checked against the SHA-256 of the index.
 */
object Dictionaries {
    val LANGUAGES = listOf("en", "ru")

    @Volatile private var all: List<PronunciationDictionary>? = null
    private var applied: String? = null
    private var appliedChoice: String? = null

    fun all(context: Context): List<PronunciationDictionary> {
        all?.let { return it }
        val list = runCatching {
            val json = JSONObject(context.assets.open("dictionaries/index.json").bufferedReader().use { it.readText() })
            val dictionaries = json.getJSONObject("dictionaries")
            dictionaries.keys().asSequence().map { id ->
                val d = dictionaries.getJSONObject(id)
                PronunciationDictionary(
                    id = id, language = d.getString("language"), name = d.getString("name"), nameRu = d.optString("name_ru"),
                    license = d.optString("license"), author = d.optString("author"), url = d.optString("url"),
                    entries = d.optInt("entries"), size = d.optLong("size"), sha256 = d.getString("sha256"),
                )
            }.toList()
        }.getOrElse { emptyList() }
        all = list
        return list
    }

    fun forLanguage(context: Context, language: String) = all(context).filter { it.language == language }

    /** The dictionary `choice` names, else the language's first one. */
    fun chosen(context: Context, language: String, choice: DictionaryChoice): PronunciationDictionary? {
        val options = forLanguage(context, language)
        return options.firstOrNull { it.id == choice.id } ?: options.firstOrNull()
    }

    private fun dir(context: Context) = File(context.filesDir, "dictionaries")

    /** The dictionary's file, copied out of the APK if it is not there yet (or not the same). */
    @Synchronized
    fun file(context: Context, d: PronunciationDictionary): File {
        val file = File(dir(context), "${d.id}.tvd")
        val stamp = File(dir(context), "${d.id}.sha256")
        if (file.length() == d.size && stamp.exists() && stamp.readText() == d.sha256) return file
        dir(context).mkdirs()
        val tmp = File(dir(context), "${d.id}.tvd.part")
        val digest = MessageDigest.getInstance("SHA-256")
        context.assets.open("dictionaries/${d.id}.tvd").use { input ->
            tmp.outputStream().use { out ->
                val buffer = ByteArray(1 shl 16)
                while (true) {
                    val n = input.read(buffer)
                    if (n < 0) break
                    digest.update(buffer, 0, n)
                    out.write(buffer, 0, n)
                }
            }
        }
        val sha = digest.digest().joinToString("") { "%02x".format(it) }
        if (sha != d.sha256) { tmp.delete(); error("${d.id}: the dictionary in the APK is damaged") }
        if (!tmp.renameTo(file)) { file.delete(); tmp.renameTo(file) }
        stamp.writeText(d.sha256)
        return file
    }

    /** Remove the copies of dictionaries no longer chosen (they come back from the APK when chosen again). */
    fun prune(context: Context, s: SettingsState) {
        val keep = LANGUAGES.mapNotNull { lang ->
            s.dictionaryChoice(lang).takeIf { it.enabled }?.let { chosen(context, lang, it)?.id }
        }.toSet()
        dir(context).listFiles()?.forEach { f ->
            if (f.name.substringBefore('.') !in keep) f.delete()
        }
    }

    /** Tell the front ends which dictionaries to use; does nothing when that has not changed. */
    @Synchronized
    fun apply(context: Context, s: SettingsState) {
        // Called before every phrase: when the choice is the same as last time, nothing is checked again.
        val wanted = LANGUAGES.map { s.dictionaryChoice(it) }.toString()
        if (wanted == appliedChoice) return
        val config = JSONObject()
        for (lang in LANGUAGES) {
            val choice = s.dictionaryChoice(lang)
            if (!choice.enabled) continue
            val d = chosen(context, lang, choice) ?: continue
            val path = runCatching { file(context, d).path }.getOrElse {
                android.util.Log.w("TinyVocaFast", "dictionary ${d.id} is not usable", it); null
            } ?: continue
            config.put(lang, JSONObject().put("path", path).put("prefer", choice.prefer))
        }
        val text = config.toString()
        if (text != applied) {
            Py.setDictionaries(context, text)
            applied = text
        }
        appliedChoice = wanted
        if (BuildConfig.DEBUG) android.util.Log.d("TinyVoca", "dictionaries: $text")
    }
}
