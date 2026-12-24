package org.tinyvoca.fast

import android.os.Bundle
import android.os.SystemClock
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import java.util.Locale
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Test
import org.junit.runner.RunWith

/** On a phone or emulator with an English voice: how long a phrase is waited for. See README.md, "Tests". */
@RunWith(AndroidJUnit4::class)
class ResponsiveTest {
    private val context = InstrumentationRegistry.getInstrumentation().targetContext
    private val long = "the quick brown fox jumps over the lazy dog and ".repeat(8)

    /** A screen reader cuts phrases off all the time: the next one must not wait until the model has read the last one. */
    @Test
    fun aPhraseDoesNotWaitForTheInterruptedOne() {
        val ready = CountDownLatch(1)
        val tts = TextToSpeech(context, { ready.countDown() }, context.packageName)
        try {
            assertTrue(ready.await(30, TimeUnit.SECONDS))
            assumeTrue(tts.setLanguage(Locale.US) >= TextToSpeech.LANG_AVAILABLE)
            tts.setSpeechRate(2.7f)
            val heard = ConcurrentHashMap<String, Long>()
            val ended = ConcurrentHashMap<String, CountDownLatch>()
            tts.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
                override fun onStart(id: String) {}
                override fun onAudioAvailable(id: String, audio: ByteArray) { if (audio.size > 2) heard.putIfAbsent(id, SystemClock.elapsedRealtime()) }
                override fun onDone(id: String) { ended[id]?.countDown() }
                override fun onStop(id: String, interrupted: Boolean) { ended[id]?.countDown() }
                @Deprecated("Deprecated in Java") override fun onError(id: String) { ended[id]?.countDown() }
            })
            fun wait(id: String, text: String): Long {
                val end = CountDownLatch(1).also { ended[id] = it }
                val asked = SystemClock.elapsedRealtime()
                assertEquals(TextToSpeech.SUCCESS, tts.speak(text, TextToSpeech.QUEUE_FLUSH, Bundle(), id))
                assertTrue("$id did not end", end.await(20, TimeUnit.SECONDS))
                return (heard[id] ?: error("$id was not heard")) - asked
            }
            wait("warm", "Hello.")
            val alone = (1..8).map { wait("alone$it", "Settings.") }.sorted()[4]
            val after = (1..12).map {
                tts.speak(long, TextToSpeech.QUEUE_FLUSH, Bundle(), "long$it")
                Thread.sleep(60L + 40 * it)
                wait("after$it", "Settings.")
            }.sorted()
            android.util.Log.i("TinyVocaTime", "PHRASE alone $alone ms, after an interrupted one $after ms")
            assertTrue("alone $alone ms, after an interrupted one $after ms", after[9] < alone + 250)
        } finally {
            tts.shutdown()
        }
    }

    /** Arabic is given its vowels before it is read. That took up to minutes, could not be stopped, and all else waited. */
    @Test
    fun arabicCanBeInterruptedAndReadToTheEnd() {
        val app = App.of(context)
        val arabic = app.speech.installedSpeakers().firstOrNull { app.speech.language(it) == "ar" }
        assumeTrue(arabic != null)
        app.engine.preload(arabic!!)
        val sentence = "أعلنت وزارة الصحة اليوم أن عدد الحالات الجديدة انخفض بشكل ملحوظ خلال الأسبوع الماضي مقارنة بالأسابيع السابقة " +
            "وأن المستشفيات تعمل بكامل طاقتها لاستقبال المرضى من جميع أنحاء البلاد وتقديم الرعاية اللازمة لهم في أسرع وقت ممكن"
        fun ms(work: () -> Unit): Long { val t = SystemClock.elapsedRealtime(); work(); return SystemClock.elapsedRealtime() - t }
        // stopped as Android does it, at different moments of the work
        val stopped = (0 until 8).map { i ->
            val stops = Stops()
            val at = SystemClock.elapsedRealtime() + 30 + 90 * i
            val phrase = stops.phrase { false }
            val stopper = Thread { Thread.sleep(maxOf(0, at - SystemClock.elapsedRealtime())); stops.ask() }.apply { start() }
            app.speech.speak("$sentence $i ${"وقال الوزير إن العمل مستمر ".repeat(i + 1)}", arabic, 1f, 1f, 1f, phrase::isStopped, stops.interrupt) { !phrase.isStopped() }
            stopper.join()
            SystemClock.elapsedRealtime() - at
        }
        var size = 0
        val whole = ms { app.speech.speak("$sentence مرة أخرى", arabic, 1f, 1f, 1f, { false }) { size += it.size; true } }
        android.util.Log.i("TinyVocaTime", "ARABIC ended $stopped ms after the stop; all of ${size / 48} ms of sound in $whole ms")
        assertTrue("$stopped", stopped.max() < 1500)
        assertTrue("$size", size / 48 > 8000)
        assertTrue("$whole ms for ${size / 48} ms", whole < size / 48)
    }

    @Test
    fun aLongPhraseStartsSoon() {
        val app = App.of(context)
        val voice = app.speech.installedSpeakers().firstOrNull { app.speech.language(it) == "en" }
        assumeTrue(voice != null && app.settings.current.splitSentences)
        app.engine.preload(voice!!)
        fun first(text: String): Long {
            val asked = SystemClock.elapsedRealtime()
            var first = 0L
            app.speech.speak(text, voice, 2.7f, 1f, 1f, { false }) {
                if (first == 0L) first = SystemClock.elapsedRealtime() - asked
                false
            }
            return first
        }
        val times = (1..5).map { first(long) }.sorted()
        android.util.Log.i("TinyVocaTime", "PHRASE long one starts after $times ms")
        assertTrue("$times", times[2] < 900)
    }

    /** Long texts must not leave the app several hundred megabytes larger: a phone short of memory then slows it down. */
    @Test
    fun longTextsDoNotKeepMemory() {
        val app = App.of(context)
        val voices = app.speech.installedSpeakers().filter { app.speech.language(it) in listOf("en", "fr") }.distinctBy { it.packageId }.take(3)
        assumeTrue(voices.isNotEmpty())
        fun native() = android.os.Debug.MemoryInfo().also { android.os.Debug.getMemoryInfo(it) }.totalPss / 1024
        fun read(text: String, v: Speaker): Long {
            val t = SystemClock.elapsedRealtime()
            app.engine.speak(text, v, Engine.Options(rate = 2.7f), { false }) { true }
            return SystemClock.elapsedRealtime() - t
        }
        voices.forEach { app.engine.preload(it); read("Settings.", it) }
        val before = native()
        val long = voices.map { read(long, it); read(long, it) }
        val after = native()
        val short = (1..5).map { read("Settings.", voices[0]) }
        android.util.Log.i("TinyVocaTime", "PHRASE memory of ${voices.size} voices: $before MB, after long texts $after MB; long $long ms, then short $short ms")
        assertTrue("$before MB, then $after MB", after < before + 150)
    }

    /** Few characters, but long when said: ten equations, as a screen reader may give them, in lines or in one line. */
    @Test
    fun listsStartSoon() {
        val app = App.of(context)
        val voice = app.speech.installedSpeakers().firstOrNull { app.speech.language(it) == "en" }
        assumeTrue(voice != null)
        app.engine.preload(voice!!)
        val lines = "2x+y=5\ny=5-2x\n4x-y=13\nx--4+x=9\n3x=12-3\nx=3\ny=5-6\ny=-1\n-1+6=5\n0--5=5"
        val before = app.settings.current
        try {
            app.speech.warmUp(voice)
            val file = "some-app-20250310.apk\n31.207 MB 2025-03-10 09:40 \n64 下载"
            for (text in listOf(lines, lines.replace('\n', ' '), file, file.replace('\n', ' '))) for (split in listOf(true, false)) for (level in listOf("voice", "all")) {
                kotlinx.coroutines.runBlocking { app.settings.setSplitSentences(split); app.settings.setSymbolLevel(level) }
                Thread.sleep(300)
                val times = (1..3).map {
                    val asked = SystemClock.elapsedRealtime()
                    var first = 0L
                    app.engine.begin()
                    app.speech.speak(text, voice, 2.7f, 1f, 1f, { false }) {
                        if (first == 0L) first = SystemClock.elapsedRealtime() - asked
                        false
                    }
                    first
                }
                android.util.Log.i("TinyVocaTime", "PHRASE ${text.take(8).trim()}, lines ${'\n' in text}, split $split, symbols $level: $times ms (${app.engine.lastWork})")
                assertTrue("$times", times.sorted()[1] < 400)
            }
        } finally {
            kotlinx.coroutines.runBlocking { app.settings.setSplitSentences(before.splitSentences); app.settings.setSymbolLevel(before.symbolLevel) }
        }
    }
}
