package org.tinyvoca.fast

import android.content.Context
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL

/** A release newer than this app: its version and the page to download it from. */
data class Update(val version: String, val page: String)

/** Looks at the app's releases page on GitHub. Nothing is sent but the request for the page, and nothing is downloaded or installed. */
object Updates {
    private const val RELEASES = "https://github.com/Smit-TV/TinyVocaAndroid/releases"
    private const val DAY = 24 * 60 * 60 * 1000L
    private val TAG = Regex("v?(\\d+(?:\\.\\d+)*)[\\w.-]*")

    /** The newest release if it is newer than [current], else null. GitHub answers for "latest" with the address of that release. */
    fun find(current: String = BuildConfig.VERSION_NAME): Update? {
        val connection = (URL("$RELEASES/latest").openConnection() as HttpURLConnection).apply {
            instanceFollowRedirects = false
            requestMethod = "HEAD"
            connectTimeout = 15_000
            readTimeout = 15_000
            setRequestProperty("User-Agent", "TinyVocaFast-Android")
        }
        try {
            val code = connection.responseCode
            return release(connection.getHeaderField("Location"), current) { throw IOException("GitHub: $code") }
        } finally {
            connection.disconnect()
        }
    }

    internal fun release(page: String?, current: String, unknown: () -> Nothing): Update? {
        val tag = page?.takeIf { it.startsWith("$RELEASES/tag/") }?.removePrefix("$RELEASES/tag/") ?: unknown()
        val version = TAG.matchEntire(tag)?.groupValues?.get(1) ?: unknown()
        return if (newer(version, current)) Update(version, page) else null
    }

    /** By numbers: 1.10.0 is newer than 1.9.2, and 1.7 is the same as 1.7.0. */
    internal fun newer(version: String, current: String): Boolean {
        fun numbers(s: String) = s.split('.').map { part -> part.takeWhile { it in '0'..'9' }.toLongOrNull() ?: 0 }
        val (a, b) = numbers(version) to numbers(current)
        for (i in 0 until maxOf(a.size, b.size)) {
            val (x, y) = a.getOrElse(i) { 0 } to b.getOrElse(i) { 0 }
            if (x != y) return x > y
        }
        return false
    }

    private fun answers(context: Context) = context.getSharedPreferences("updates", Context.MODE_PRIVATE)

    /** The ETag of the voice list that was downloaded last: GitHub does not send the same one again. */
    fun listTag(context: Context): String? = answers(context).getString("list", null)
    fun setListTag(context: Context, tag: String?) = answers(context).edit().putString("list", tag).apply()

    /** "Later": the automatic check is silent about this version for a day. */
    fun later(context: Context, version: String) =
        answers(context).edit().putString("version", version).putLong("time", System.currentTimeMillis()).apply()

    fun putOff(context: Context, version: String): Boolean = answers(context).let {
        it.getString("version", null) == version && System.currentTimeMillis() - it.getLong("time", 0) in 0 until DAY
    }
}
