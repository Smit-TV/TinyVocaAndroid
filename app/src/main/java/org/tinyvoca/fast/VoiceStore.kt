package org.tinyvoca.fast

import android.content.Context
import android.net.Uri
import android.provider.OpenableColumns
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL
import java.security.MessageDigest
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean
import java.util.concurrent.atomic.AtomicReference
import java.util.concurrent.locks.ReentrantLock
import java.util.zip.ZipInputStream
import kotlin.concurrent.thread
import kotlin.coroutines.cancellation.CancellationException

/**
 * Installed voice packages, in files/voices/<package>/, each with a marker (.installed.json) that
 * names the revision and the files' hashes, as the Linda add-on keeps them. A downloaded file is
 * kept only if its SHA-256 matches the catalog.
 */
class VoiceStore(private val context: Context, val catalog: Catalog) {
    val root = File(context.filesDir, "voices")

    init {
        // Packages the app no longer has: nothing can use or remove them any more, and they take up to 140 MB.
        val gone = GONE.filter { it !in catalog.packages && dir(it).exists() }
        if (gone.isNotEmpty()) Thread({ gone.forEach { dir(it).deleteRecursively(); Logs.info("Removed $it, which the app no longer uses") } }, "tvf-gone").start()
    }

    private val _installed = MutableStateFlow(scan())

    init {
        // voices installed before the app kept their entries
        val without = _installed.value.filter { catalog.packages[it]?.imported == false && !catalog.hasEntry(dir(it)) }
        if (without.isNotEmpty()) runCatching { without.forEach { catalog.storeEntry(it, dir(it)) } }
            .onFailure { Logs.problem("Could not keep the entries of the installed voices", it) }
    }

    /** Ids of the installed packages; changes when one is installed or removed. */
    val installed: StateFlow<Set<String>> = _installed

    fun dir(id: String) = File(root, id)

    fun isInstalled(id: String): Boolean = id in _installed.value

    private fun scan(): Set<String> = catalog.packages.values.filter { markerMatches(it) }.map { it.id }.toSet()

    fun refresh() {
        _installed.value = scan()
    }

    private fun markerMatches(p: VoicePackage): Boolean {
        val marker = File(dir(p.id), MARKER)
        if (!marker.exists()) return false
        return runCatching {
            val m = JSONObject(marker.readText())
            val files = m.getJSONArray("files")
            files.length() == p.files.size &&
                p.files.indices.all { files.getString(it) == p.files[it].sha256 }
        }.getOrDefault(false)
    }

    /** The package and what it needs, dependencies first. */
    fun required(id: String): List<String> {
        val order = ArrayList<String>()
        fun visit(p: String) {
            catalog.packages[p]?.requires?.forEach { visit(it) }
            if (p !in order) order += p
        }
        visit(id)
        return order
    }

    /** Bytes still to download to use `id`. */
    fun downloadSize(id: String): Long =
        required(id).filterNot { isInstalled(it) }.sumOf { catalog.packages[it]?.size ?: 0L }

    private val locks = ConcurrentHashMap<String, ReentrantLock>()

    /** Download `id` and what it needs. progress(done, total) is called often. */
    fun install(id: String, progress: (Long, Long) -> Unit, cancelled: () -> Boolean) {
        if (catalog.packages[id]?.frontend?.removePrefix("fork:") in JsFrontEnd.LANGUAGES && !JsFrontEnd.supported())
            throw IOException(context.getString(R.string.needs_webview))
        val todo = required(id).filterNot { isInstalled(it) }.mapNotNull { catalog.packages[it] }
        val total = todo.sumOf { it.size }
        var done = 0L
        progress(done, total)
        for (p in todo) {
            // Two English voices downloaded at once both need the dictionary: the second waits for it.
            val lock = locks.getOrPut(p.id) { ReentrantLock() }
            while (!lock.tryLock(200, TimeUnit.MILLISECONDS)) if (cancelled()) throw CancellationException()
            try {
                if (isInstalled(p.id)) { done += p.size; progress(done, total) }
                else done = installOne(p, done, total, progress, cancelled)
                refresh()
            } finally {
                lock.unlock()
            }
        }
    }

    private fun installOne(p: VoicePackage, start: Long, total: Long, progress: (Long, Long) -> Unit,
                           cancelled: () -> Boolean): Long {
        val target = dir(p.id)
        val staging = File(root, p.id + ".partial").apply { mkdirs() }
        var done = start
        for (f in p.files) {
            val dest = File(staging, f.dest)
            if (dest.isFile && dest.length() == f.size && sha256(dest) == f.sha256) {
                done += f.size  // left from an interrupted download
                progress(done, total)
                continue
            }
            // a whole address for the few projects that publish on GitHub, else a path in the Hugging Face repository
            val url = if (f.src.startsWith("https://")) f.src else "https://huggingface.co/${p.repo}/resolve/${p.rev}/${f.src}"
            done = download(url, dest, f, done, total, progress, cancelled)
        }
        catalog.storeEntry(p.id, staging)
        writeMarker(staging, p.rev, p.files.map { it.sha256 })
        target.deleteRecursively()
        if (!staging.renameTo(target)) throw IOException("cannot move ${p.id} into place")
        return done
    }

    internal fun download(url: String, dest: File, f: PackageFile, start: Long, total: Long,
                         progress: (Long, Long) -> Unit, cancelled: () -> Boolean): Long {
        dest.parentFile?.mkdirs()
        val part = File(dest.path + ".part")
        var lastError: Exception? = null
        repeat(3) { attempt ->
            var done = start
            try {
                val digest = MessageDigest.getInstance("SHA-256")
                val connection = (URL(url).openConnection() as HttpURLConnection).apply {
                    connectTimeout = 30_000
                    readTimeout = 60_000
                    setRequestProperty("User-Agent", "TinyVocaFast-Android")
                }
                untilCancelled(connection, cancelled) { left ->
                    connection.inputStream.use { input ->
                        if (left()) throw CancellationException()
                        part.outputStream().use { out ->
                            val buffer = ByteArray(256 * 1024)
                            while (true) {
                                if (left()) throw CancellationException()
                                val n = input.read(buffer)
                                if (n < 0) break
                                out.write(buffer, 0, n)
                                digest.update(buffer, 0, n)
                                done += n
                                if (done - start > f.size) throw IOException("${f.dest}: the download does not match the catalog")
                                progress(done, total)
                            }
                        }
                    }
                }
                val hash = digest.digest().joinToString("") { "%02x".format(it) }
                if (hash != f.sha256 || part.length() != f.size) throw IOException("${f.dest}: the download does not match the catalog")
                if (!part.renameTo(dest)) throw IOException("cannot save ${f.dest}")
                return done
            } catch (e: CancellationException) {
                part.delete()
                throw e
            } catch (e: IOException) {
                part.delete()
                if (cancelled()) throw CancellationException()
                progress(start, total)
                lastError = e
                if (attempt < 2) Thread.sleep(1000L * (attempt + 1))
            }
        }
        throw IOException(lastError?.message ?: "download failed", lastError)
    }

    /** Run `read`, which waits for the network; when it is cancelled the connection is closed, so that the wait ends at once. */
    private fun untilCancelled(connection: HttpURLConnection, cancelled: () -> Boolean, read: (left: () -> Boolean) -> Unit) {
        val left = AtomicBoolean()
        val finished = CountDownLatch(1)
        val outcome = AtomicReference<Throwable?>()
        // connecting cannot be interrupted, so it is another thread that waits, and is left behind
        thread(name = "download", isDaemon = true) {
            try { read(left::get) } catch (e: Throwable) { outcome.set(e) } finally { finished.countDown() }
        }
        while (!finished.await(200, TimeUnit.MILLISECONDS)) {
            if (!cancelled()) continue
            left.set(true)
            thread(isDaemon = true) { runCatching { connection.disconnect() } }
            finished.await(1, TimeUnit.SECONDS)
            throw CancellationException()
        }
        outcome.get()?.let { throw it }
    }

    /** Remove every installed voice, the imported ones and the shared packages too. */
    fun removeAll() {
        for (p in catalog.packages.values.filter { it.imported }) catalog.forgetImported(p.id)
        root.listFiles()?.forEach { it.deleteRecursively() }
        catalog.reload()
        refresh()
    }

    /** Delete the package, and the hidden ones (the English dictionary) nothing installed needs any more. Vocos and the language detector are for any voice, and stay. */
    fun remove(id: String) {
        dir(id).deleteRecursively()
        File(root, "$id.partial").deleteRecursively()
        if (catalog.packages[id]?.imported == true) catalog.forgetImported(id) else catalog.removed(id)
        refresh()
        val needed = _installed.value.filter { catalog.packages[it]?.hidden == false }.flatMap { required(it) }.toSet()
        for (p in _installed.value) {
            if (catalog.packages[p]?.hidden == true && p !in needed && p != Engine.VOCOS && p != Detector.PACKAGE.id) dir(p).deleteRecursively()
        }
        refresh()
    }

    /**
     * Install a voice from a zip (or anything holding model.onnx and model.json, as tvf_install_voice.py
     * takes them). The model's language is found from its model.json by [detect]. Returns the package.
     */
    fun import(uri: Uri, detect: (File) -> String?): VoicePackage {
        val displayName = context.contentResolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)
            ?.use { if (it.moveToFirst()) it.getString(0) else null } ?: "voice.zip"
        val base = displayName.substringBeforeLast('.').ifBlank { "voice" }
        val staging = File(context.cacheDir, "import").apply { deleteRecursively(); mkdirs() }
        try {
            val found = HashMap<String, File>()
            context.contentResolver.openInputStream(uri).use { stream ->
                ZipInputStream(stream ?: throw IOException("cannot open the file")).use { zip ->
                    while (true) {
                        val entry = zip.nextEntry ?: break
                        val name = entry.name.substringAfterLast('/')
                        if (entry.isDirectory || name !in setOf("model.onnx", "model.json", *Engine.CHAIN.toTypedArray()) || name in found) continue
                        val out = File(staging, name)
                        out.outputStream().use { zip.copyTo(it) }
                        found[name] = out
                    }
                }
            }
            val model = found["model.onnx"] ?: throw IOException(context.getString(R.string.import_no_model))
            val config = found["model.json"] ?: throw IOException(context.getString(R.string.import_no_model))
            val chained = JSONObject(config.readText()).optString("arch").startsWith("sakhiya-laya")
            if (chained) Engine.CHAIN.firstOrNull { it !in found }?.let { throw IOException("${context.getString(R.string.import_no_model)} ($it)") }
            if (!chained) found.keys.retainAll(setOf("model.onnx", "model.json", Streaming.DECODER))
            // half of a voice that is made in parts: its numbers would be played as sound, a loud noise
            if (Streaming.DECODER !in found && runCatching { Ort.env.createSession(model.path).use { "frames" in it.outputNames } }.getOrDefault(false))
                throw IOException("${context.getString(R.string.import_no_model)} (${Streaming.DECODER})")
            val frontend = detect(config) ?: throw IOException(context.getString(R.string.import_unknown_language))
            val folder = frontend.removePrefix("fork:")  // "pt_br" is Portuguese as spoken in Brazil
            val language = folder.substringBefore('_').let { if (it == "arz") "ar" else it }
            val meta = JSONObject(config.readText())
            val names = meta.optJSONArray("voices") ?: meta.optJSONArray("speakers") ?: JSONArray().put(base)
            var id = importedId(base)
            if (catalog.packages[id]?.imported == false) id += "-2"
            val files = (listOf(model, config) + Engine.CHAIN.mapNotNull { found[it] }).map {
                PackageFile(it.name, it.name, it.length(), sha256(it))
            }
            val voices = JSONArray()
            for (i in 0 until names.length()) {
                val n = names.getString(i)
                voices.put(JSONArray().put("$id-$i").put(if (names.length() == 1) base else "$base $n").put(guessGender(n)).put(i))
            }
            val rev = "import-" + files[0].sha256.take(12)
            val entry = JSONObject()
                .put("repo", "local").put("rev", rev).put("language", language)
                .put("locale", Catalog.defaultLocale(folder)).put("name", base)
                .put("license", context.getString(R.string.import_license))
                .put("frontend", frontend).put("voices", voices)
                .put("size", files.sumOf { it.size })
                .put("files", JSONArray(files.map {
                    JSONObject().put("src", it.src).put("dest", it.dest).put("size", it.size).put("sha256", it.sha256)
                }))
            (HELPERS[folder] ?: HELPERS[language])?.let { entry.put("requires", JSONArray(it)) }
            val target = dir(id)
            target.deleteRecursively()
            target.mkdirs()
            for (f in found.values) {
                f.copyTo(File(target, f.name), overwrite = true)
            }
            writeMarker(target, rev, files.map { it.sha256 })
            catalog.saveImported(id, entry)
            refresh()
            return catalog.packages.getValue(id)
        } finally {
            staging.deleteRecursively()
        }
    }

    /** "FR_F1", "F2", "female", "Женский" -> female; "M2", "male" -> male (by whole name parts). */
    private fun guessGender(name: String): String {
        val parts = name.lowercase().split(Regex("[^\\p{L}\\d]+")).filter { it.isNotEmpty() }
        for (part in parts.reversed()) {
            when {
                part == "female" || part == "woman" || part.startsWith("жен") || Regex("f\\d*").matches(part) -> return "female"
                part == "male" || part == "man" || part.startsWith("муж") || Regex("m\\d*").matches(part) -> return "male"
            }
        }
        return "unknown"
    }

    private fun writeMarker(dir: File, rev: String, hashes: List<String>) {
        File(dir, MARKER).writeText(
            JSONObject().put("rev", rev).put("files", JSONArray(hashes)).put("time", System.currentTimeMillis() / 1000).toString()
        )
    }

    companion object {
        const val MARKER = ".installed.json"
        val GONE = listOf("homam-tts", "ckb-homam-neural", "ku-homam-neural", "ku-piper-neural")

        /** The package that voices of a language read their text with. */
        private val HELPERS = mapOf("en" to listOf("en-phonemizer"), "ar" to listOf("ar-diacritizer"),
            "ar_sa" to listOf("ar-diacritizer", "en-phonemizer"), "ar_lv" to listOf("ar-diacritizer", "en-phonemizer"), "ar_cs" to listOf("ar-diacritizer", "en-phonemizer"),
            "arz" to listOf("arz-g2p", "en-phonemizer"),
            "ar_hb" to listOf("ar-diacritizer"), "ar_hd" to listOf("ar-diacritizer"), "zh_mx" to listOf("en-phonemizer"), "ne" to listOf("ne-words"), "he" to listOf("he-g2p"), "fa" to listOf("fa-g2p"), "da" to listOf("da-g2p"), "de_ap" to listOf("de-g2p"), "de_at" to listOf("de-g2p"), "de_fr" to listOf("de-words", "de-g2p"), "ja_ch" to listOf("ja-yomi"), "ja_ga" to listOf("ja-yomi"), "ja_ms" to listOf("ja-yomi"))

        /** The package id of an imported file. Names in other alphabets keep apart by a hash: all of "Дауыс" would be left out. */
        fun importedId(name: String): String {
            val latin = name.lowercase().replace(Regex("[^a-z0-9]+"), "-").trim('-')
            if (name.all { it.code < 128 || !it.isLetterOrDigit() } && latin.isNotEmpty()) return "imported-$latin"
            val hash = MessageDigest.getInstance("SHA-256").digest(name.toByteArray()).take(4).joinToString("") { "%02x".format(it) }
            return listOf("imported", latin, hash).filter { it.isNotEmpty() }.joinToString("-")
        }

        fun sha256(file: File): String {
            val digest = MessageDigest.getInstance("SHA-256")
            file.inputStream().use { input ->
                val buffer = ByteArray(1 shl 20)
                while (true) {
                    val n = input.read(buffer)
                    if (n < 0) break
                    digest.update(buffer, 0, n)
                }
            }
            return digest.digest().joinToString("") { "%02x".format(it) }
        }
    }
}
