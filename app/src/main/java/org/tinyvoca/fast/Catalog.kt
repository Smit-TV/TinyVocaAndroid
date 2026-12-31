package org.tinyvoca.fast

import android.app.LocaleManager
import android.content.Context
import android.content.res.Resources
import android.os.Build
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.text.Collator
import java.util.Locale

/** Java's Locale still gives the old codes of Hebrew and Indonesian on some versions of Android. */
/** The languages chosen in the phone's settings, the most wanted first. The app may have one of its own: Locale.getDefault(). */
internal fun phoneLocales(context: Context): List<Locale> {
    val list = (if (Build.VERSION.SDK_INT >= 33) runCatching { context.getSystemService(LocaleManager::class.java).systemLocales }.getOrNull() else null)
        ?: Resources.getSystem().configuration.locales
    return List(list.size()) { list[it] }
}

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
    /** Four models one after the other make its sound: see Engine.runChain. */
    val chained: Boolean get() = files.any { it.dest == LENGTHS }
    val takesVocos: Boolean get() = !hidden && (chained || files.none { it.dest == Streaming.DECODER }) && !Regex("-(hd\\d*|neural)$").containsMatchIn(id)

    /** Has its model an input for how much the pitch moves (Engine.runStandard)? The neural voices and those made elsewhere have none, or do not follow it. */
    val takesInflection: Boolean get() = !hidden && !Regex("(?<!small)-neural$|-(pocket\\d*|aula|glas)(-|$)").containsMatchIn(id)

    val genders: List<String> get() = speakers.map { it.gender }.distinct()

    companion object {
        const val LENGTHS = "lengths.onnx"
    }
}

/**
 * The packages the app knows: those in the APK's catalog (pinned to one revision of their Hugging
 * Face repository, every file with its SHA-256) or, once it is newer, in the published [VoiceList], and
 * the ones the user imported from zip files. An installed voice stays usable whatever the lists say.
 */
class Catalog(private val context: Context) {
    @Volatile var packages: Map<String, VoicePackage> = emptyMap()
        private set

    /** The samples' index of the published list, while that list is in use. */
    @Volatile var samples: JSONObject? = null
        private set

    /** The dictionaries of the published list, while that list is in use and has any. */
    @Volatile var dictionaries: JSONObject? = null
        private set

    private var entries: Map<String, JSONObject> = emptyMap()

    /** Installed voices that the lists have no more, or have with other files. */
    private var kept: Set<String> = emptySet()

    private val importedFile get() = File(context.filesDir, "imported.json")
    private val publishedFile get() = File(context.filesDir, "voices.json")

    private val abilities by lazy {
        val a = JSONObject(asset("abilities.json"))
        a.keys().asSequence().associateWith { a.getInt(it) }
    }

    init { reload() }

    private fun asset(name: String) = context.assets.open(name).use { it.reader().readText() }

    private fun head(stream: java.io.InputStream) = stream.use { VoiceList.version(ByteArray(200).let { b -> String(b, 0, maxOf(it.read(b), 0)) }) }

    /** The published list that was downloaded, if it is newer than the app's own. */
    private fun published(): JSONObject? {
        if (!publishedFile.exists() || head(publishedFile.inputStream()) <= head(context.assets.open("catalog.json"))) return null
        return runCatching { VoiceList.checked(publishedFile.readText()) }.onFailure {
            Logs.problem("The downloaded voice list cannot be read", it)
            publishedFile.delete()  // it is downloaded again
        }.getOrNull()
    }

    val hasPublished: Boolean get() = publishedFile.exists()

    /** Keeps a downloaded list, if it is in order and newer than the last one, and uses it if it is newer than the app's own; returns how many speakers are new. IOException: it is not in order. */
    @Synchronized fun accept(text: String): Int {
        val list = VoiceList.checked(text)
        try { parse(list.getJSONObject("packages").let { p -> p.keys().asSequence().associateWith { p.getJSONObject(it) } }, false, HashMap()) }
        catch (e: org.json.JSONException) { throw java.io.IOException("the voice list is wrong: ${e.message}", e) }
        if (publishedFile.exists() && list.getLong("version") <= head(publishedFile.inputStream())) return 0
        val before = speakers.map { it.id }.toSet()
        val part = File(publishedFile.path + ".part")
        part.writeText(text)
        if (!part.renameTo(publishedFile)) throw java.io.IOException("cannot save the voice list")
        reload()
        return speakers.count { it.id !in before }
    }

    /** Beside the files of an installed voice: the entry it was installed with. */
    fun storeEntry(id: String, folder: File) {
        entries[id]?.let { File(folder, ENTRY).writeText(it.toString()) }
    }

    /** The files of `id` were deleted. */
    fun removed(id: String) { if (id in kept) reload() }

    /** Has this app what an entry of a list "needs"? */
    fun canRead(entry: JSONObject) = VoiceList.fits(entry, abilities)

    fun hasEntry(folder: File) = File(folder, ENTRY).exists()

    @Synchronized fun reload() {
        fun builtIn() = JSONObject(asset("catalog.json")).getJSONObject("packages")
        val list = published()
        val now = list?.let { VoiceList.usable(it.getJSONObject("packages"), abilities, ::builtIn) }
            ?: builtIn().let { p -> p.keys().asSequence().associateWithTo(LinkedHashMap()) { p.getJSONObject(it) } }
        val old = HashSet<String>()
        for (folder in File(context.filesDir, "voices").listFiles().orEmpty().sorted()) {
            val entry = File(folder, ENTRY)
            if (folder.name in VoiceStore.GONE || folder.name.endsWith(".partial") || !entry.exists()) continue
            runCatching {
                val stored = JSONObject(entry.readText())
                if (VoiceList.mustKeep(stored, now[folder.name])) {
                    now[folder.name] = stored
                    old += folder.name
                }
            }.onFailure { Logs.problem("The entry of ${folder.name} cannot be read", it) }
        }
        val all = LinkedHashMap<String, VoicePackage>()
        parse(now, imported = false, into = all)
        all[Detector.PACKAGE.id] = Detector.PACKAGE
        entries = now
        kept = old
        samples = list?.getJSONObject("samples")
        dictionaries = list?.optJSONObject("dictionaries")
        if (importedFile.exists()) {
            runCatching { JSONObject(importedFile.readText()).let { p -> parse(p.keys().asSequence().associateWith { p.getJSONObject(it) }, imported = true, into = all) } }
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

    private fun parse(entries: Map<String, JSONObject>, imported: Boolean, into: MutableMap<String, VoicePackage>) {
        for ((id, p) in entries) {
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
        private const val ENTRY = ".package.json"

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
            "ar_hd" to "ar-001", "es_mx" to "es-MX", "en_au" to "en-GB", "en_em" to "en-GB", "es_au" to "es-US", "pt_au" to "pt-BR", "zh_yq" to "zh-CN", "zh_cz" to "zh-CN", "id" to "id-ID", "th" to "th-TH", "ne" to "ne-NP", "ne_bi" to "ne-NP", "zh_mi" to "zh-CN", "ml_ja" to "ml-IN",
            "de_kf" to "de-DE", "fa_od" to "fa-IR", "uz_na" to "uz-UZ", "es_sm" to "es-ES", "fr_sm" to "fr-FR", "de_sm" to "de-DE", "ar_sm" to "ar-001", "zh_sm" to "zh-CN", "uz_ga" to "uz-UZ",
            "ta" to "ta-IN", "kn" to "kn-IN", "mr" to "mr-IN", "pa" to "pa-IN", "or" to "or-IN", "sd" to "sd-IN", "mni" to "mni-IN",
            "ckb" to "ckb-IQ", "ku" to "ku-IQ",
        )

        fun defaultLocale(language: String) = LOCALES[language] ?: language

        /**
         * The languages of a list, (locale, name): the preferred ones first, in their order, then those with an installed voice, then
         * the others, both by alphabet. A preferred language has one place: the entry of its country, else the usual one of the language.
         */
        fun ordered(languages: List<Pair<String, String>>, preferred: List<Locale>, installed: Set<String>, ui: Locale = Locale.getDefault()): List<Pair<String, String>> {
            val sorted = languages.sortedWith(compareBy(Collator.getInstance(ui)) { it.second })
            val first = preferred.mapNotNull { p ->
                val language = currentCode(p.language)
                val same = sorted.filter { it.first.substringBefore('-') == language }
                same.firstOrNull { it.first.equals("$language-${p.country}", true) } ?: same.firstOrNull { it.first == defaultLocale(language) } ?: same.firstOrNull()
            }.distinct()
            return first + (sorted - first.toSet()).partition { it.first in installed }.let { (here, others) -> here + others }
        }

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
