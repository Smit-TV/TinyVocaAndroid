package org.tinyvoca.fast

import android.app.ActivityManager
import android.app.ApplicationExitInfo
import android.content.Context
import android.content.Intent
import android.os.Build
import android.util.Log
import androidx.core.content.FileProvider
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit

/**
 * What the speech engine did and what went wrong, kept in the app's own files (Settings > System > Logs). It leaves
 * the phone only when the user shares it. The text that is read is never written, nor the names of imported voices:
 * the message of an exception is left out wherever it could quote them.
 */
object Logs {
    private const val TAG = "TinyVocaFast"
    private var file: LogFile? = null
    /** One thread writes, so that speaking never waits for the storage. */
    private val writer = Executors.newSingleThreadExecutor { Thread(it, "tvf-logs").apply { isDaemon = true; priority = Thread.MIN_PRIORITY } }

    fun start(app: App) {
        val log = LogFile(File(app.filesDir, "logs"))
        file = log
        val before = Thread.getDefaultUncaughtExceptionHandler()
        Thread.setDefaultUncaughtExceptionHandler { thread, e ->
            // written at once: the process is about to end
            runCatching { log.add(line("Crash in ${thread.name}: ${describe(e, message = false, frames = 20)}")) }
            before?.uncaughtException(thread, e)
        }
        info("Started: version ${BuildConfig.VERSION_NAME}, Android ${Build.VERSION.RELEASE}")
        writer.execute { runCatching { lastExits(app, log) } }
    }

    fun info(what: String) = add(what)

    /** `message`: the exception's message is about models, files or the network and cannot hold text that was read. */
    fun problem(what: String, e: Throwable? = null, message: Boolean = false) {
        val text = if (e == null) what else "$what: ${describe(e, message)}"
        Log.w(TAG, withoutNames(text))
        add(text)
    }

    private fun add(what: String) {
        val log = file ?: return
        val line = line(what)
        writer.execute { runCatching { log.add(line) } }
    }

    private fun line(what: String) =
        SimpleDateFormat("yyyy-MM-dd HH:mm:ss.SSS", Locale.US).format(Date()) + " " + withoutNames(what)

    fun withoutNames(what: String) = what.replace(Regex("imported-[a-z0-9-]+"), "imported voice")

    /** Why Android ended the app since the log was last written: crashes in native code and ends for lack of memory leave no other trace. */
    private fun lastExits(app: App, log: LogFile) {
        if (Build.VERSION.SDK_INT < 30) return
        val seen = File(app.filesDir, "logs/last-exit")
        val since = seen.takeIf { it.isFile }?.readText()?.toLongOrNull() ?: 0L
        val manager = app.getSystemService(Context.ACTIVITY_SERVICE) as ActivityManager
        val exits = manager.getHistoricalProcessExitReasons(app.packageName, 0, 10).filter { it.timestamp > since }.sortedBy { it.timestamp }
        for (e in exits) {
            val at = SimpleDateFormat("yyyy-MM-dd HH:mm:ss", Locale.US).format(Date(e.timestamp))
            log.add(line("Android ended the app at $at: ${reason(e.reason)}, status ${e.status}"))
        }
        exits.lastOrNull()?.let { seen.writeText(it.timestamp.toString()) }
    }

    private fun reason(reason: Int) = when (reason) {
        ApplicationExitInfo.REASON_ANR -> "it did not respond"
        ApplicationExitInfo.REASON_CRASH -> "crash"
        ApplicationExitInfo.REASON_CRASH_NATIVE -> "crash in native code"
        ApplicationExitInfo.REASON_EXCESSIVE_RESOURCE_USAGE -> "it used too much"
        ApplicationExitInfo.REASON_EXIT_SELF -> "it ended itself"
        ApplicationExitInfo.REASON_LOW_MEMORY -> "low memory"
        ApplicationExitInfo.REASON_SIGNALED -> "signal"
        ApplicationExitInfo.REASON_USER_REQUESTED -> "stopped by the user or an update"
        16 -> "the app was updated"  // REASON_PACKAGE_UPDATED, API 34
        else -> "reason $reason"
    }

    /** The exception, its causes and where they happened. */
    fun describe(e: Throwable, message: Boolean, frames: Int = 8): String = buildString {
        var cause: Throwable? = e
        var depth = 0
        while (cause != null && depth < 4) {
            if (depth > 0) append("\n  caused by ")
            append(cause.javaClass.name)
            val said = cause.message.orEmpty()
            if (message) said.lineSequence().first().take(300).let { if (it.isNotEmpty()) append(": ").append(it) }
            // Python's own exceptions all arrive as PyException: "KeyError: 'word'", of which only the kind is kept
            else if (cause.javaClass.simpleName == "PyException") Regex("^[A-Za-z_.]+(?=:|$)").find(said)?.let { append(" ").append(it.value) }
            cause.stackTrace.take(frames).forEach { append("\n    at ").append(it.toString()) }
            cause = cause.cause.takeIf { it !== cause }
            depth++
        }
    }

    /** The entries, the oldest first; an entry may have several lines. */
    fun entries(): List<String> {
        flush()
        return file?.entries().orEmpty()
    }

    fun clear() {
        flush()
        file?.clear()
    }

    private fun flush() { runCatching { writer.submit {}.get(3, TimeUnit.SECONDS) } }

    /** The phone, the app and its settings: what is needed to make sense of the entries. */
    fun about(app: App): String {
        val s = app.settings.current
        val power = app.getSystemService(Context.POWER_SERVICE) as android.os.PowerManager
        val webView = if (Build.VERSION.SDK_INT >= 26) runCatching { android.webkit.WebView.getCurrentWebViewPackage()?.versionName }.getOrNull() else null
        return withoutNames(listOf(
            "Tiny Voca Fast ${BuildConfig.VERSION_NAME} (${BuildConfig.VERSION_CODE})",
            "Phone: ${Build.MANUFACTURER} ${Build.MODEL}, Android ${Build.VERSION.RELEASE} (API ${Build.VERSION.SDK_INT}), ${Build.SUPPORTED_ABIS.firstOrNull()}",
            "Android System WebView: ${webView ?: "none"}",
            "Unrestricted battery use: ${if (power.isIgnoringBatteryOptimizations(app.packageName)) "on" else "off"}",
            "Voices: ${app.store.installed.value.sorted().joinToString().ifEmpty { "none" }}",
            "Settings: language switching ${s.autoSwitch}, only assigned voices ${s.onlyAssigned}, languages detected ${s.detectLanguages} (${s.detectWords}, ${s.detectTexts}), emoji ${s.readEmoji}, repeats counted ${s.countRepeats}, long numbers ${s.longNumbers}, math ${s.mathReading}, sentences ${s.splitSentences}, " +
                "speed ${s.speedMethod}, symbols ${s.symbolLevel}, capitals ${s.capitals}, abbreviations ${s.expandAbbreviations}, " +
                "equalizer ${s.eqEnabled}, Vocos for all ${s.vocosForAll}, processor ${s.processor}, own dictionary entries ${s.dictionaryEntries.size}",
        ).joinToString("\n"))
    }

    /** Hands the logs, as a text file, to the app the user picks. */
    fun share(app: App): Intent {
        val folder = File(app.cacheDir, "logs").apply { deleteRecursively(); mkdirs() }
        val name = "tiny-voca-fast-logs-" + SimpleDateFormat("yyyy-MM-dd-HHmm", Locale.US).format(Date()) + ".txt"
        val shared = File(folder, name)
        shared.writeText(about(app) + "\n\n" + entries().joinToString("\n") + "\n")
        val uri = FileProvider.getUriForFile(app, "${app.packageName}.logs", shared)
        return Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_STREAM, uri).putExtra(Intent.EXTRA_SUBJECT, name)
            .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION).apply { clipData = android.content.ClipData.newRawUri(name, uri) }
    }
}

/** The log in two files: when the newer is full it takes the place of the older, so the log never grows past twice `most`. */
class LogFile(private val folder: File, private val most: Long = 256 * 1024) {
    private val newer = File(folder, "log.txt")
    private val older = File(folder, "log-older.txt")

    @Synchronized
    fun add(line: String) {
        folder.mkdirs()
        if (newer.length() > most) { older.delete(); newer.renameTo(older) }
        newer.appendText(line + "\n")
    }

    /** An entry starts with its date; the lines without one belong to the entry before. */
    @Synchronized
    fun entries(): List<String> {
        val out = ArrayList<String>()
        for (f in listOf(older, newer)) if (f.isFile) f.forEachLine {
            if (out.isEmpty() || START.containsMatchIn(it)) out += it else out[out.lastIndex] = out.last() + "\n" + it
        }
        return out
    }

    @Synchronized
    fun clear() { older.delete(); newer.delete() }

    private companion object { val START = Regex("^\\d{4}-\\d\\d-\\d\\d \\d\\d:\\d\\d:\\d\\d") }
}
