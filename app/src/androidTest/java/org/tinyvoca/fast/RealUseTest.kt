package org.tinyvoca.fast

import android.net.Uri
import android.os.Bundle
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import android.util.Log
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import java.io.File
import java.util.Locale
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.zip.ZipEntry
import java.util.zip.ZipOutputStream
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

/** What a user of a screen reader does all day, through Android's text-to-speech. */
@RunWith(AndroidJUnit4::class)
class RealUseTest {
    private val context = InstrumentationRegistry.getInstrumentation().targetContext
    private val app = App.of(context)
    private lateinit var tts: TextToSpeech
    private val ended = ConcurrentHashMap<String, String>()
    private val latches = ConcurrentHashMap<String, CountDownLatch>()

    @Before
    fun connect() {
        val ready = CountDownLatch(1)
        tts = TextToSpeech(context, { ready.countDown() }, context.packageName)
        assertTrue(ready.await(30, TimeUnit.SECONDS))
        tts.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
            private fun end(id: String, how: String) { ended[id] = how; latches[id]?.countDown() }
            override fun onStart(id: String) {}
            override fun onDone(id: String) = end(id, "done")
            override fun onStop(id: String, interrupted: Boolean) = end(id, "stopped")
            @Deprecated("Deprecated in Java") override fun onError(id: String) = end(id, "error")
            override fun onError(id: String, code: Int) = end(id, "error $code")
        })
    }

    @After
    fun leave() = tts.shutdown()

    private fun wait(id: String, start: () -> Int): String {
        val latch = CountDownLatch(1).also { latches[id] = it }
        assertEquals(TextToSpeech.SUCCESS, start())
        return if (latch.await(60, TimeUnit.SECONDS)) ended.getValue(id) else "no end"
    }

    /** Voices come and go, and settings change, while one phrase cuts off the other. */
    @Test
    fun voicesAreChangedWhileItReads() {
        val voices = app.store.installed.value.mapNotNull { app.catalog.packages[it] }.filter { !it.hidden && !it.imported && !it.id.startsWith("ar") }.take(6)
        assumeTrue(voices.size >= 2)
        val texts = listOf("Settings, button", "नमस्ते, मेरो नाम राम हो।", "Wi-Fi 75%", "a", "क", "https://www.example.com/a?b=1", "Настройки, кнопка", "3 + 4 = 7", "😀 OK", "15:04",
            "A longer sentence that is nearly always cut off by the next one, because the finger moves on over the screen.")
        val wrong = ConcurrentHashMap.newKeySet<String>()
        val worker = Thread {
            try {
                repeat(3) { round ->
                    for (p in voices) {
                        val zip = File(context.cacheDir, "copy-${p.id}.zip")
                        ZipOutputStream(zip.outputStream()).use { z -> for (f in p.files) { z.putNextEntry(ZipEntry(f.dest)); File(app.store.dir(p.id), f.dest).inputStream().use { it.copyTo(z) }; z.closeEntry() } }
                        val got = runCatching { app.store.import(Uri.fromFile(zip)) { Py.detect(app, it) } }.getOrNull() ?: continue
                        app.engine.close(got.id)
                        app.engine.preload(got.speakers.first())
                        Thread.sleep(300)
                        app.engine.close(got.id)
                        app.store.remove(got.id)
                        zip.delete()
                    }
                    kotlinx.coroutines.runBlocking { app.settings.setMathReading(round % 2 == 1) }
                }
            } catch (e: Exception) { wrong += "worker: $e"; Log.e("RealUse", "worker", e) }
        }
        val math = app.settings.current.mathReading
        worker.start()
        var i = 0
        while (worker.isAlive) {
            // also the voices that are just being removed: Android may ask for one that is gone
            app.speech.installedSpeakers().random().let { s -> tts.voices?.firstOrNull { it.name == s.id }?.let { tts.voice = it } }
            tts.speak(texts.random(), if (i % 4 == 0) TextToSpeech.QUEUE_ADD else TextToSpeech.QUEUE_FLUSH, Bundle(), "phrase${i++}")
            Thread.sleep((40L..350L).random())
        }
        worker.join()
        kotlinx.coroutines.runBlocking { app.settings.setMathReading(math) }
        assertEquals("done", wait("last") { tts.speak("The end.", TextToSpeech.QUEUE_ADD, Bundle(), "last") })
        wrong += ended.filter { it.value.startsWith("error") }.map { "${it.key}: ${it.value}" }
        Log.i("RealUse", "$i phrases, ${ended.values.groupingBy { it }.eachCount()}")
        assertEquals(emptySet<String>(), wrong)
    }

    /** Reads the lines of files/say.txt (voice, tab, text) into files/said-N.wav, to be listened to. */
    @Test
    fun linesOfAFileAreSaid() {
        val lines = File(app.filesDir, "say.txt").takeIf { it.isFile }?.readLines()?.filter { it.isNotBlank() }
        assumeTrue(lines != null)
        for ((i, line) in lines!!.withIndex()) {
            val (voice, text) = line.split("\t", limit = 2)
            if (voice.length == 2) tts.language = Locale.forLanguageTag(voice) else tts.voice = tts.voices.first { it.name == voice }
            assertEquals(line, "done", wait("line$i") { tts.synthesizeToFile(text, Bundle(), File(app.filesDir, "said-%02d.wav".format(i)), "line$i") })
        }
    }
}
