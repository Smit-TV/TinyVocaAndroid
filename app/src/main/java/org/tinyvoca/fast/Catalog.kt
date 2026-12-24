package org.tinyvoca.fast

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.util.Locale

/** One file of a voice package: where it is in the Hugging Face repository (or its whole address) and in the package folder. */
data class PackageFile(val src: String, val dest: String, val size: Long, val sha256: String)

/** A speaker of a model: `index` is the model's voice input. */
data class Speaker(val id: String, val name: String, val gender: String, val index: Int, val packageId: String)

/**
 * A voice package: one ONNX model (with one or more speakers), or the English pronunciation
 * dictionary, which is `hidden` and installed with the English voices that need it.
 */
data class VoicePackage(
    val id: String,
    val repo: String,
    val rev: String,
    val language: String,
    val locale: String,
    val name: String,
    val license: String,
    val frontend: String?,
    val hidden: Boolean,
    val requires: List<String>,
    val files: List<PackageFile>,
    val size: Long,
    val speakers: List<Speaker>,
    val imported: Boolean,
    /** reads Latin words itself (Tiny Vanya), so its text is not split by alphabet */
    val bilingual: Boolean = false,
    /** makes up for a model that speaks much more quietly than the others */
    val gain: Float = 1f,
    /** added to the logarithm of the pitch, where the model's author says that its voice sounds right only so */
    val pitch: Float = 0f,
) {
    val genders: List<String> get() = speakers.map { it.gender }.distinct()
}

/**
 * The packages the app knows: those in the APK's catalog (pinned to one revision of their Hugging
 * Face repository, every file with its SHA-256) and the ones the user imported from zip files.
 */
class Catalog(private val context: Context) {
    @Volatile var packages: Map<String, VoicePackage> = emptyMap()
        private set

    private val importedFile get() = File(context.filesDir, "imported.json")

    init { reload() }

    fun reload() {
        val all = LinkedHashMap<String, VoicePackage>()
        val builtIn = context.assets.open("catalog.json").use { JSONObject(it.reader().readText()) }
        parse(builtIn.getJSONObject("packages"), imported = false, into = all)
        if (importedFile.exists()) {
            runCatching { parse(JSONObject(importedFile.readText()), imported = true, into = all) }
        }
        packages = all
    }

    fun saveImported(id: String, entry: JSONObject) {
        val all = if (importedFile.exists()) JSONObject(importedFile.readText()) else JSONObject()
        all.put(id, entry)
        importedFile.writeText(all.toString(1))
        reload()
    }

    fun forgetImported(id: String) {
        if (!importedFile.exists()) return
        val all = JSONObject(importedFile.readText())
        all.remove(id)
        importedFile.writeText(all.toString(1))
        reload()
    }

    /** Every speaker, in catalog order. */
    val speakers: List<Speaker> get() = packages.values.flatMap { it.speakers }

    fun speaker(id: String?): Speaker? = if (id == null) null else speakers.firstOrNull { it.id == id }

    private fun parse(json: JSONObject, imported: Boolean, into: MutableMap<String, VoicePackage>) {
        for (id in json.keys()) {
            val p = json.getJSONObject(id)
            val language = p.getString("language")
            val files = p.optJSONArray("files") ?: JSONArray()
            val voices = p.optJSONArray("voices") ?: JSONArray()
            into[id] = VoicePackage(
                id = id,
                repo = p.optString("repo"),
                rev = p.optString("rev"),
                language = language,
                locale = p.optString("locale", defaultLocale(language)),
                name = p.optString("name", id),
                license = p.optString("license"),
                frontend = p.optString("frontend").ifEmpty { null },
                hidden = p.optBoolean("hidden"),
                requires = p.optJSONArray("requires")?.let { a -> List(a.length()) { a.getString(it) } } ?: emptyList(),
                files = List(files.length()) {
                    val f = files.getJSONObject(it)
                    PackageFile(f.getString("src"), f.getString("dest"), f.getLong("size"), f.getString("sha256"))
                },
                size = p.optLong("size"),
                speakers = List(voices.length()) {
                    val v = voices.getJSONArray(it)
                    Speaker(v.getString(0), v.getString(1), v.getString(2), v.getInt(3), id)
                },
                imported = imported,
                bilingual = p.optBoolean("bilingual"),
                gain = p.optDouble("gain", 1.0).toFloat(),
                pitch = p.optDouble("pitch", 0.0).toFloat(),
            )
        }
    }

    companion object {
        private val LOCALES = mapOf(
            "en" to "en-US", "ru" to "ru-RU", "fr" to "fr-FR", "es" to "es-ES", "nl" to "nl-NL",
            "tr" to "tr-TR", "si" to "si-LK", "lg" to "lg-UG", "kk" to "kk-KZ", "ar" to "ar-001",
            "pt" to "pt-BR", "pt_br" to "pt-BR", "pt_pt" to "pt-PT", "de" to "de-DE", "it" to "it-IT", "gu" to "gu-IN",
            "mg" to "mg-MG", "he" to "he-IL", "zh" to "zh-CN", "sw" to "sw-KE", "fa" to "fa-IR", "vi" to "vi-VN",
            "uz" to "uz-UZ", "ur" to "ur-PK", "el" to "el-GR", "hi" to "hi-IN", "te" to "te-IN", "pl" to "pl-PL",
            "ko" to "ko-KR", "ja" to "ja-JP", "bn" to "bn-BD", "sa" to "sa-IN", "ml" to "ml-IN", "be" to "be-BY",
        )

        fun defaultLocale(language: String) = LOCALES[language] ?: language

        /** "English United States", in the phone's language. */
        fun displayName(locale: String): String {
            val l = Locale.forLanguageTag(locale)
            val ui = Locale.getDefault()
            val language = l.getDisplayLanguage(ui).replaceFirstChar { it.titlecase(ui) }
            val country = l.getDisplayCountry(ui)
            return if (country.isEmpty()) language else "$language $country"
        }
    }
}
