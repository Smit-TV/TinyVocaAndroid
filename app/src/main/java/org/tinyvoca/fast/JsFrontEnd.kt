package org.tinyvoca.fast

import android.content.Context
import android.util.Log
import androidx.javascriptengine.IsolateStartupParameters
import androidx.javascriptengine.JavaScriptIsolate
import androidx.javascriptengine.JavaScriptSandbox
import org.json.JSONObject
import java.util.concurrent.TimeUnit

/**
 * The Korean and Japanese text front ends, which their project publishes in JavaScript (assets/js). They run
 * in Android's JavaScript sandbox: a separate process of the system WebView with no network, files or Android
 * API, which only takes a text and gives back numbers. Python (tvf/js.py) calls [read].
 */
object JsFrontEnd {
    private const val TIMEOUT = 20L
    private var sandbox: JavaScriptSandbox? = null
    private val isolates = HashMap<String, JavaScriptIsolate>()

    /** Set by [Py] before any front end is used. */
    @Volatile var context: Context? = null

    val LANGUAGES = setOf("ko", "ja")

    /** False where the system WebView is missing or too old. */
    fun supported(): Boolean = runCatching { JavaScriptSandbox.isSupported() }.getOrDefault(false)

    private fun isolate(language: String): JavaScriptIsolate = isolates.getOrPut(language) {
        val app = context!!.applicationContext
        val box = sandbox ?: JavaScriptSandbox.createConnectedInstanceAsync(app).get(TIMEOUT, TimeUnit.SECONDS).also { sandbox = it }
        if (!box.isFeatureSupported(JavaScriptSandbox.JS_FEATURE_EVALUATE_WITHOUT_TRANSACTION_LIMIT))
            throw IllegalStateException("Android System WebView is too old")  // it could not take scripts this long
        box.createIsolate(IsolateStartupParameters()).also { isolate ->
            for (file in listOf("$language/normalize.js", "$language/g2p.js", "tvf.js")) {
                val code = app.assets.open("js/$file").use { it.reader().readText() }
                isolate.evaluateJavaScriptAsync("$code\n;''").get(TIMEOUT, TimeUnit.SECONDS)
            }
        }
    }

    /** `text` as the model's inputs, in JSON (assets/js/tvf.js). */
    @JvmStatic
    @Synchronized
    fun read(language: String, text: String): String {
        val call = "tvfRead(${JSONObject.quote(language)}, ${JSONObject.quote(text)})"
        return try {
            isolate(language).evaluateJavaScriptAsync(call).get(TIMEOUT, TimeUnit.SECONDS)
        } catch (e: Exception) {
            // Android may end the sandbox's process to free memory: started again once.
            Log.w("TinyVocaFast", "JavaScript sandbox: started again", e)
            close()
            isolate(language).evaluateJavaScriptAsync(call).get(TIMEOUT, TimeUnit.SECONDS)
        }
    }

    @Synchronized
    fun close() {
        isolates.values.forEach { runCatching { it.close() } }
        isolates.clear()
        runCatching { sandbox?.close() }
        sandbox = null
    }
}
