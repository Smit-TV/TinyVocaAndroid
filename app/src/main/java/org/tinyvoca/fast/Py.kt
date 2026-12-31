package org.tinyvoca.fast

import android.content.Context
import com.chaquo.python.PyObject
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform
import java.io.File

/**
 * The text front ends, in Python (python/tvf/api.py). Started on first use; calls are serialized,
 * since the front ends (and eSpeak) are not made for two threads at once.
 */
object Py {
    private const val ESPEAK_VERSION = "1.52.0-1"
    @Volatile private var api: PyObject? = null

    @Synchronized
    fun api(context: Context): PyObject {
        api?.let { return it }
        val app = context.applicationContext
        val data = espeakData(app)
        JsFrontEnd.context = app
        if (!Python.isStarted()) Python.start(AndroidPlatform(app))
        val py = Python.getInstance()
        val environ = py.getModule("os").get("environ")!!
        environ.callAttr("__setitem__", "TVF_ESPEAK_LIB", File(app.applicationInfo.nativeLibraryDir, "libespeak-ng.so").path)
        environ.callAttr("__setitem__", "TVF_ESPEAK_ARZ_LIB", File(app.applicationInfo.nativeLibraryDir, "libespeak-arz.so").path)  // the Egyptian voice's
        environ.callAttr("__setitem__", "TVF_ESPEAK_DATA", data.path)
        val tmp = File(app.cacheDir, "py-tmp").apply { mkdirs() }
        environ.callAttr("__setitem__", "TMPDIR", tmp.path)
        environ.callAttr("__setitem__", "TVF_WRITABLE", listOf(app.filesDir, app.cacheDir, app.noBackupFilesDir).joinToString(":") { it.path })
        py.getModule("tvf.guard").callAttr("install")  // before any front end is imported: no network, programs or foreign libraries
        val module = py.getModule("tvf.api")
        module.callAttr("set_dictionary", File(File(app.filesDir, "voices"), "en-phonemizer/phonemizer").path)
        api = module
        return module
    }

    /** The eSpeak NG data, unpacked from the APK once per version. */
    private fun espeakData(context: Context): File {
        val base = File(context.filesDir, "espeak")
        val dir = File(base, "espeak-ng-data")
        val stamp = File(base, "version")
        if (stamp.exists() && stamp.readText() == ESPEAK_VERSION && dir.isDirectory) return dir
        base.deleteRecursively()
        copyAssets(context, "espeak/espeak-ng-data", dir)
        stamp.writeText(ESPEAK_VERSION)
        return dir
    }

    private fun copyAssets(context: Context, path: String, to: File) {
        val children = context.assets.list(path) ?: emptyArray()
        if (children.isEmpty()) {
            to.parentFile?.mkdirs()
            context.assets.open(path).use { input -> to.outputStream().use { input.copyTo(it) } }
            return
        }
        to.mkdirs()
        for (child in children) copyAssets(context, "$path/$child", File(to, child))
    }

    /**
     * Short texts read lately, as [encode] gave them. A phrase said before does not wait for the lock then, which is held
     * for seconds while the front end of another voice is loaded.
     */
    private val read = object : LinkedHashMap<List<Any?>, List<Pair<LongArray, LongArray>>>(64, 0.75f, true) {
        override fun removeEldestEntry(eldest: Map.Entry<List<Any?>, List<Pair<LongArray, LongArray>>>) = size > 300
    }

    /** A setting of the front ends has changed (the same text may be read in another way), or memory is low. */
    fun forgetRead() = synchronized(read) { read.clear() }

    /** The phrase was stopped while a front end worked on it. */
    class Stopped : RuntimeException()

    /**
     * Model inputs for `text`: pairs of token ids and stress marks, each short enough for the model. With `stop`, a stop
     * ends the models some front ends have (the Arabic vowels), and [Stopped] is thrown.
     */
    fun encode(context: Context, kind: String, config: String?, text: String, language: String,
               whole: Boolean, characterMode: Boolean, stop: PyOrt.Stop? = null): List<Pair<LongArray, LongArray>> {
        val key = listOf(kind, config, text, language, whole, characterMode)
        synchronized(read) { read[key] }?.let { return it }
        return synchronized(this) {
            val api = api(context)
            PyOrt.stop = stop
            val units = try {
                api.callAttr("encode", kind, config, text, language, whole, characterMode)
            } catch (e: com.chaquo.python.PyException) {
                throw if (stop?.stopped == true) Stopped() else e
            } finally {
                PyOrt.stop = null
            }
            val pairs = units.asList().map { unit ->
                val pair = unit.asList()
                pair[0].toJava(LongArray::class.java) to pair[1].toJava(LongArray::class.java)
            }
            if (text.length <= 120) synchronized(read) { read[key] = pairs }
            pairs
        }
    }

    /** Those of `words` that the front end has no sounds for. */
    @Synchronized
    fun unread(context: Context, kind: String, config: String?, words: List<String>, language: String): Set<String> =
        api(context).callAttr("unread", kind, config, words.toTypedArray(), language).asList().map { it.toString() }.toSet()

    @Volatile private var abbreviations: Boolean? = null

    /** Settings > Reading text > Abbreviations, for the front ends' own abbreviation lists. */
    fun setAbbreviations(context: Context, expand: Boolean) {
        if (abbreviations == expand) return  // asked before every phrase: without waiting for the lock
        synchronized(this) {
            api(context).callAttr("set_abbreviations", expand)
            forgetRead()
            abbreviations = expand
        }
    }

    @Volatile private var formulas: Boolean? = null

    /** Settings > Reading text > Improved math reading. */
    fun setFormulas(context: Context, on: Boolean) {
        if (formulas == on) return  // asked before every phrase: without waiting for the lock
        synchronized(this) {
            api(context).callAttr("set_formulas", on)
            forgetRead()
            formulas = on
        }
    }

    /** `text` with its formulas in the words of the language. */
    @Synchronized
    fun formulas(context: Context, text: String, language: String): String = api(context).callAttr("say_formulas", text, language).toString()

    /** The extra pronunciation dictionaries, as JSON ([Dictionaries.apply]). */
    @Synchronized
    fun setDictionaries(context: Context, config: String) {
        api(context).callAttr("set_dictionaries", config)
        forgetRead()
    }

    @Synchronized
    fun load(context: Context, kind: String, config: String?) {
        api(context).callAttr("load", kind, config)
    }

    /** The front end a model's model.json was trained with ("en", "ru", "fork:fr"...), or null. */
    @Synchronized
    fun detect(context: Context, config: File): String? =
        api(context).callAttr("detect", config.path)?.toString()?.takeIf { it != "None" }
}
