package org.tinyvoca.fast

import android.content.Context
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.io.IOException

/** One extra pronunciation dictionary: from the published [VoiceList], or from assets/dictionaries/index.json. */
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
    /** where it is downloaded from */
    val src: String,
    /** how it is used (tvf/api.py): "" for pronunciations in the notation of the front end */
    val kind: String,
) {
    fun displayName(context: Context): String =
        if (context.resources.configuration.locales[0].language == "ru" && nameRu.isNotEmpty()) nameRu else name
}

/** What the user chose for one language in Settings > Pronunciation dictionaries. */
data class DictionaryChoice(
    /** off: the installed ones stay, and none of them is used */
    val enabled: Boolean = true,
    /** the default [PronunciationDictionary] of the language, by id */
    val id: String = "",
    /** use it before the built-in dictionary, not only for the words that one lacks */
    val prefer: Boolean = false,
    /** installed ones that are not used, by id */
    val off: Set<String> = emptySet(),
)

/**
 * The extra pronunciation dictionaries (data only: words and pronunciations). They are downloaded when the user installs them,
 * into files/dictionaries: ID.tvd, ID.sha256, which says that it is whole, and ID.json, its entry of the list. Any number
 * of a language can be installed: the default one is used, and the others for the words it lacks; the user can switch off each one, or all of a language.
 */
class Dictionaries(private val context: Context, private val catalog: Catalog, private val store: VoiceStore) {
    private val dir = File(context.filesDir, "dictionaries")
    private var applied: String? = null
    private var appliedChoice: String? = null

    @Volatile private var known: Pair<Any?, List<PronunciationDictionary>>? = null
    private val _installed = MutableStateFlow(scan())
    val installed: StateFlow<Set<String>> = _installed

    private fun scan() = dir.list().orEmpty().filter { it.endsWith(".sha256") }.map { it.removeSuffix(".sha256") }
        .filter { File(dir, "$it.tvd").length() > 0 }.toSet()

    /** Those of the lists, and installed ones that the lists have no more. */
    fun all(): List<PronunciationDictionary> {
        val published = catalog.dictionaries
        known?.let { (of, list) -> if (of === published) return list }
        val json = published ?: JSONObject(context.assets.open("dictionaries/index.json").use { it.reader().readText() }).getJSONObject("dictionaries")
        val listed = json.keys().asSequence().map { it to json.getJSONObject(it) }.filter { catalog.canRead(it.second) }.map { (id, d) -> parse(id, d) }.toList()
        val ids = listed.map { it.id }.toSet()
        val kept = scan().filter { it !in ids }.mapNotNull { id ->
            runCatching { parse(id, JSONObject(File(dir, "$id.json").readText())) }.getOrNull()
        }
        return (listed + kept).also { known = published to it }
    }

    private fun parse(id: String, d: JSONObject) = PronunciationDictionary(
        id = id, language = d.getString("language"), name = d.getString("name"), nameRu = d.optString("name_ru"),
        license = d.optString("license"), author = d.optString("author"), url = d.optString("url"),
        entries = d.optInt("entries"), size = d.optLong("size"), sha256 = d.getString("sha256"), src = d.getString("src"), kind = d.optString("kind"),
    )

    private fun json(d: PronunciationDictionary) = JSONObject().put("language", d.language).put("name", d.name).put("name_ru", d.nameRu)
        .put("license", d.license).put("author", d.author).put("url", d.url).put("entries", d.entries).put("size", d.size)
        .put("sha256", d.sha256).put("src", d.src).put("kind", d.kind)

    fun forLanguage(language: String) = all().filter { it.language == language }

    /** Those that are used for the language while its dictionaries are enabled, the default one first. */
    fun used(language: String, choice: DictionaryChoice): List<PronunciationDictionary> =
        forLanguage(language).filter { it.id in _installed.value && it.id !in choice.off }.sortedBy { it.id != choice.id }

    fun install(d: PronunciationDictionary, progress: (Long, Long) -> Unit, cancelled: () -> Boolean) {
        dir.mkdirs()
        val file = File(dir, "${d.id}.tvd")
        store.download(d.src, file, PackageFile(d.src, file.name, d.size, d.sha256), 0, d.size, progress, cancelled)
        File(dir, "${d.id}.json").writeText(json(d).toString())
        File(dir, "${d.id}.sha256").writeText(d.sha256)
        appliedChoice = null
        _installed.value = scan()
    }

    @Synchronized
    fun remove(ids: Collection<String>) {
        for (id in ids) for (end in listOf("sha256", "json", "tvd", "tvd.part")) File(dir, "$id.$end").delete()
        appliedChoice = null
        known = null
        _installed.value = scan()
    }

    /** Tell the front ends which dictionaries to use; does nothing when that has not changed. */
    @Synchronized
    fun apply(s: SettingsState) {
        // Called before every phrase: when the choice is the same as last time, nothing is checked again.
        val wanted = s.dictionaries.toString()
        if (wanted == appliedChoice) return
        val config = JSONObject()
        for (language in all().filter { it.id in _installed.value }.map { it.language }.distinct()) {
            val choice = s.dictionaryChoice(language)
            val used = if (choice.enabled) used(language, choice) else emptyList()
            if (used.isNotEmpty()) config.put(language, JSONArray(used.map { d ->
                JSONObject().put("path", File(dir, "${d.id}.tvd").path).put("prefer", choice.prefer).put("kind", d.kind)
            }))
        }
        val text = config.toString()
        if (text != applied) {
            try {
                Py.setDictionaries(context, text)
            } catch (e: com.chaquo.python.PyException) {  // a damaged file: the voices read without it
                Logs.problem("A pronunciation dictionary is not usable", e, message = true)
            }
            applied = text
        }
        appliedChoice = wanted
        if (BuildConfig.DEBUG) android.util.Log.d("TinyVoca", "dictionaries: $text")
    }
}
