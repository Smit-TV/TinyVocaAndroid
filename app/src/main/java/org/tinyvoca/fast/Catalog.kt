package org.tinyvoca.fast

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.util.Locale

/** Java's Locale still gives the old codes of Hebrew and Indonesian on some versions of Android. */
internal fun currentCode(language: String) = when (language) { "iw" -> "he"; "in" -> "id"; else -> language }

/** One file of a voice package: where it is in the Hugging Face repository (or its whole address) and in the package folder. */
data class PackageFile(val src: String, val dest: String, val size: Long, val sha256: String)

/** A speaker of a model: `index` is the model's voice input, `gain` makes up for speech that is quieter than that of the other voices. */
data class Speaker(val id: String, val name: String, val gender: String, val index: Int, val packageId: String, val gain: Float = 1f)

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
    /** added to the logarithm of the pitch, where the model's author says that its voice sounds right only so */
    val pitch: Float = 0f,
    /** samples a second of the model's sound; [Engine] makes [Engine.SAMPLE_RATE] of it */
    val rate: Int = Engine.SAMPLE_RATE,
    /** the package with the model of this one, where one model speaks several languages; one of [requires] */
    val model: String? = null,
    /** processor threads for the model: more than one only where it is too slow with one */
    val threads: Int = 1,
) {
    /** Can Vocos make its sound smoother? The HD and neural voices have something like it inside. */
    val takesVocos: Boolean get() = !hidden && files.none { it.dest == Streaming.DECODER } && !Regex("-(hd\\d*|neural)$").containsMatchIn(id)

    /** Has its model an input for how much the pitch moves (Engine.runStandard)? The neural voices and those made elsewhere have none, or do not follow it. */
    val takesInflection: Boolean get() = !hidden && !Regex("(?<!small)-neural$|-(pocket\\d*|aula|glas)(-|$)").containsMatchIn(id)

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
            val language = p.getString("language").let { if (it == "arz") "ar" else it }  // Egyptian voices that were imported: Arabic, which has an alphabet
            val files = p.optJSONArray("files") ?: JSONArray()
            val voices = p.optJSONArray("voices") ?: JSONArray()
            val gain = p.optDouble("gain", 1.0)  // of a speaker that has none of its own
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
                    Speaker(v.getString(0), v.getString(1), v.getString(2), v.getInt(3), id, v.optDouble(4, gain).toFloat())
                },
                imported = imported,
                bilingual = p.optBoolean("bilingual"),
                pitch = p.optDouble("pitch", 0.0).toFloat(),
                rate = p.optInt("rate", Engine.SAMPLE_RATE),
                model = p.optString("model").ifEmpty { null },
                threads = p.optInt("threads", 1).coerceIn(1, 4),
            )
        }
    }

    companion object {
        private val LOCALES = mapOf(
            "en" to "en-US", "ru" to "ru-RU", "fr" to "fr-FR", "es" to "es-ES", "nl" to "nl-NL", "da" to "da-DK", "fi" to "fi-FI", "bg" to "bg-BG", "sr" to "sr-RS",
            "tr" to "tr-TR", "si" to "si-LK", "lg" to "lg-UG", "kk" to "kk-KZ", "ar" to "ar-001",
            "ar_sa" to "ar-SA", "ar_lv" to "ar-LB", "pt" to "pt-BR", "pt_br" to "pt-BR", "pt_pt" to "pt-PT", "de" to "de-DE", "it" to "it-IT", "gu" to "gu-IN",
            "mg" to "mg-MG", "he" to "he-IL", "zh" to "zh-CN", "sw" to "sw-KE", "fa" to "fa-IR", "vi" to "vi-VN",
            "uz" to "uz-UZ", "ur" to "ur-PK", "el" to "el-GR", "hi" to "hi-IN", "te" to "te-IN", "pl" to "pl-PL",
            "ko" to "ko-KR", "ja" to "ja-JP", "ja_ch" to "ja-JP", "ja_ga" to "ja-JP", "ja_ms" to "ja-JP", "bn" to "bn-BD", "sa" to "sa-IN", "ml" to "ml-IN", "be" to "be-BY",
            "es_mv" to "es-ES", "tr_cl" to "tr-TR", "pt_bc" to "pt-BR", "pt_sf" to "pt-BR", "fr_ym" to "fr-FR",
            "es_al" to "es-AR", "zh_so" to "zh-CN", "zh_wa" to "zh-CN", "zh_al" to "zh-CN", "ar_cs" to "ar-001", "arz" to "ar-EG",
            "es_la" to "es-US", "es_lt" to "es-US", "zh_mx" to "zh-CN", "bn_sh" to "bn-BD", "ar_hb" to "ar-001",
            "ar_hd" to "ar-001", "es_mx" to "es-MX", "en_au" to "en-GB", "en_em" to "en-GB", "es_au" to "es-US", "pt_au" to "pt-BR", "zh_yq" to "zh-CN", "zh_cz" to "zh-CN", "id" to "id-ID",
            "de_kf" to "de-DE", "fa_od" to "fa-IR", "uz_na" to "uz-UZ", "es_sm" to "es-ES", "fr_sm" to "fr-FR", "de_sm" to "de-DE", "ar_sm" to "ar-001", "zh_sm" to "zh-CN", "uz_ga" to "uz-UZ",
            "ta" to "ta-IN", "kn" to "kn-IN", "mr" to "mr-IN", "pa" to "pa-IN", "or" to "or-IN", "sd" to "sd-IN", "mni" to "mni-IN",
            "ckb" to "ckb-IQ", "ku" to "ku-IQ",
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
