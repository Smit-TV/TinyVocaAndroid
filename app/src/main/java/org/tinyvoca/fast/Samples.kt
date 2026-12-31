package org.tinyvoca.fast

import android.content.Context
import org.json.JSONObject
import java.io.File
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL
import java.security.MessageDigest

/**
 * The voices' samples: recordings on the project's GitHub (assets/samples.json has the address, pinned to one
 * commit, each file's SHA-256, and under "elsewhere" the address for voices of another repository), downloaded
 * when first played and kept in the cache. The published [VoiceList] has the same index for its voices.
 */
class Samples(private val context: Context, private val catalog: Catalog) {
    private val builtIn by lazy { context.assets.open("samples.json").use { JSONObject(it.reader().readText()) } }

    /** The recording of a speaker; null when there is none (imported voices). Throws IOException without network. */
    fun file(speaker: String): File? {
        val index = catalog.samples?.takeIf { it.getJSONObject("sha256").has(speaker) } ?: builtIn
        val hash = index.getJSONObject("sha256").optString(speaker).ifEmpty { return null }
        val folder = File(context.cacheDir, "samples").apply { mkdirs() }
        val file = File(folder, "$hash.ogg")
        if (file.isFile) return file
        val base = index.optJSONObject("elsewhere")?.optString(speaker).orEmpty().ifEmpty { index.getString("base") }
        val connection = (URL(base + speaker + ".ogg").openConnection() as HttpURLConnection).apply {
            connectTimeout = 10_000
            readTimeout = 20_000
            setRequestProperty("User-Agent", "TinyVocaFast-Android")
        }
        val data = connection.inputStream.use { it.readBytes() }
        val got = MessageDigest.getInstance("SHA-256").digest(data).joinToString("") { "%02x".format(it) }
        if (got != hash) throw IOException("the sample does not match the catalog")
        val part = File.createTempFile("sample", null, folder)
        part.writeBytes(data)
        if (!part.renameTo(file)) throw IOException("cannot save the sample")
        return file
    }
}
