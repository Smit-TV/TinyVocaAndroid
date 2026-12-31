package org.tinyvoca.fast

import org.json.JSONException
import org.json.JSONObject
import java.io.ByteArrayOutputStream
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL

/**
 * The voice list published on GitHub, by which new voices come without a new version of the app: the catalog and the samples'
 * index in one file, {"format": 1, "version": number, "packages": as in catalog.json, "samples": as in samples.json,
 * "dictionaries": as in dictionaries/index.json}. It is data only, and is refused as a whole if anything in it is not as it should be. scripts/publish_list.py makes it.
 */
object VoiceList {
    const val ADDRESS = "https://raw.githubusercontent.com/Smit-TV/TinyVocaAndroid/voices/voices.json"
    private const val LIMIT = 8 * 1024 * 1024

    private val ID = Regex("[A-Za-z0-9][A-Za-z0-9_.-]*")
    private val HASH = Regex("[0-9a-f]{64}")
    private val VERSION = Regex("\"version\"\\s*:\\s*(\\d{1,18})")

    /** The published list and its ETag, or null if there is none or it is still the one of [etag]. */
    fun download(etag: String?, address: String = ADDRESS): Pair<String, String?>? {
        val connection = (URL(address).openConnection() as HttpURLConnection).apply {
            connectTimeout = 15_000
            readTimeout = 30_000
            setRequestProperty("User-Agent", "TinyVocaFast-Android")
            etag?.let { setRequestProperty("If-None-Match", it) }
        }
        try {
            val code = connection.responseCode
            if (code == HttpURLConnection.HTTP_NOT_MODIFIED || code == HttpURLConnection.HTTP_NOT_FOUND) return null
            if (code != HttpURLConnection.HTTP_OK) throw IOException("GitHub: $code")
            val out = ByteArrayOutputStream()
            connection.inputStream.use { input ->
                val buffer = ByteArray(64 * 1024)
                while (true) {
                    val n = input.read(buffer)
                    if (n < 0) break
                    out.write(buffer, 0, n)
                    if (out.size() > LIMIT) throw IOException("the voice list is too big")
                }
            }
            return out.toString("UTF-8") to connection.getHeaderField("ETag")
        } finally {
            connection.disconnect()
        }
    }

    /** The number of a list, from its first lines: "version" stands before the packages. */
    fun version(head: String): Long = VERSION.find(head.substringBefore("\"packages\""))?.groupValues?.get(1)?.toLong() ?: 0

    /** The list, if everything in it is in order; else IOException. */
    fun checked(text: String): JSONObject {
        fun need(ok: Boolean, what: String) { if (!ok) throw IOException("the voice list is wrong: $what") }
        fun path(s: String) = s.isNotEmpty() && !s.startsWith("/") && '\\' !in s && ':' !in s && s.split('/').none { it.isEmpty() || it == "." || it == ".." }
        try {
            val list = JSONObject(text)
            need(list.getInt("format") == 1, "format")
            need(version(text) > 0 && version(text) == list.getLong("version"), "version")
            val packages = list.getJSONObject("packages")
            need(packages.length() > 0, "empty")
            for (id in packages.keys()) {
                need(ID.matches(id) && !id.startsWith("imported-"), id)
                val p = packages.getJSONObject(id)
                val files = p.getJSONArray("files")
                need(files.length() > 0 && p.getString("language").isNotEmpty() && p.getLong("size") > 0, id)
                for (i in 0 until files.length()) {
                    val f = files.getJSONObject(i)
                    val src = f.getString("src")
                    need(path(f.getString("dest")) && (src.startsWith("https://") || path(src)), "$id: file")
                    need(f.getLong("size") > 0 && HASH.matches(f.getString("sha256")), "$id: file")
                }
                p.optJSONArray("requires")?.let { r -> for (i in 0 until r.length()) need(ID.matches(r.getString(i)), "$id: requires") }
                val voices = p.optJSONArray("voices")
                need(p.optBoolean("hidden") || voices != null && voices.length() > 0, "$id: voices")
                for (v in speakers(p)) need(ID.matches(v), "$id: voices")
                p.optJSONObject("needs")?.let { n -> for (name in n.keys()) n.getInt(name) }
            }
            val samples = list.getJSONObject("samples")
            need(samples.getString("base").startsWith("https://"), "samples")
            samples.optJSONObject("elsewhere")?.let { e -> for (v in e.keys()) need(e.getString(v).startsWith("https://"), "samples") }
            samples.getJSONObject("sha256").let { h -> for (v in h.keys()) need(ID.matches(v) && HASH.matches(h.getString(v)), "samples") }
            list.optJSONObject("dictionaries")?.let { all ->
                for (id in all.keys()) {
                    val d = all.getJSONObject(id)
                    need(ID.matches(id) && Regex("[a-z]{2,3}").matches(d.getString("language")) && d.getString("name").isNotEmpty(), "dictionary $id")
                    need(d.getString("src").startsWith("https://") && d.getLong("size") > 0 && HASH.matches(d.getString("sha256")), "dictionary $id")
                    d.optJSONObject("needs")?.let { n -> for (name in n.keys()) n.getInt(name) }
                }
            }
            return list
        } catch (e: JSONException) {
            throw IOException("the voice list is wrong: ${e.message}", e)
        }
    }

    /**
     * What this app can use of the published packages. [abilities]: the front ends it has, and "engine", each with its level; a package
     * says what else than level 1 of its front end it "needs". In place of one that asks for more is the app's own of the same id.
     */
    fun usable(published: JSONObject, abilities: Map<String, Int>, builtIn: () -> JSONObject): LinkedHashMap<String, JSONObject> {
        val own by lazy(builtIn)
        val all = LinkedHashMap<String, JSONObject>()
        for (id in published.keys()) {
            val p = published.getJSONObject(id)
            val known = p.optBoolean("hidden") || p.optString("frontend").ifEmpty { "en" } in abilities
            (if (known && fits(p, abilities)) p else own.optJSONObject(id))?.let { all[id] = it }
        }
        while (all.values.removeAll { p -> strings(p, "requires").any { it !in all } }) { /* what needed those goes too */ }
        return all
    }

    fun fits(entry: JSONObject, abilities: Map<String, Int>): Boolean =
        entry.optJSONObject("needs")?.let { n -> n.keys().asSequence().all { n.getInt(it) <= (abilities[it] ?: 0) } } ?: true

    /** Must an installed voice stay with the entry it was installed with, as the [new] one would leave it without its files or speakers? */
    fun mustKeep(stored: JSONObject, new: JSONObject?): Boolean = new == null || hashes(stored) != hashes(new) ||
        strings(stored, "requires").toSet() != strings(new, "requires").toSet() ||
        listOf("frontend", "model").any { stored.optString(it) != new.optString(it) } || !speakers(new).containsAll(speakers(stored))

    private fun hashes(p: JSONObject) = p.getJSONArray("files").let { a -> List(a.length()) { a.getJSONObject(it).run { getString("dest") to getString("sha256") } } }

    private fun strings(p: JSONObject, key: String) = p.optJSONArray(key)?.let { a -> List(a.length()) { a.getString(it) } } ?: emptyList()

    private fun speakers(p: JSONObject) = p.optJSONArray("voices")?.let { a -> List(a.length()) { a.getJSONArray(it).getString(0) } } ?: emptyList()
}
