package org.tinyvoca.fast

import android.net.Uri
import android.os.SystemClock
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import java.io.File
import kotlin.math.abs
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Test
import org.junit.runner.RunWith

/** A voice that is made in parts, from files/streaming.zip of the app (see README.md, "Tests"). */
@RunWith(AndroidJUnit4::class)
class StreamingOnPhoneTest {
    private val app = App.of(InstrumentationRegistry.getInstrumentation().targetContext)
    private val kazakh = "Кеше кешке біз өзен жағасында ұзақ серуендеп жүріп қараңғы түскен соң ғана соңғы автобуспен қаладағы үйімізге қайтып келдік."
    private val english = "The committee has reviewed all of the documents that were submitted before the end of the month and it will publish the results on its website next Friday."

    @Test
    fun aLongSentenceIsHeardBeforeAllOfItIsMade() {
        val zips = app.filesDir.listFiles { f -> f.name.startsWith("streaming") && f.name.endsWith(".zip") }!!.sorted()
        assumeTrue(zips.isNotEmpty())
        zips.forEach { check(it) }
    }

    private fun check(zip: File) {
        val p = app.store.import(Uri.fromFile(zip)) { Py.detect(app, it) }
        assertTrue(p.files.any { it.dest == Streaming.DECODER })
        if (p.requires.any { !app.store.isInstalled(it) }) app.store.install(p.id, { _, _ -> }, { false })
        val long = if (p.language == "kk") kazakh else english
        p.speakers.forEach { check(p, it, long) }
        app.catalog.forgetImported(p.id)
    }

    private fun check(p: VoicePackage, voice: Speaker, long: String) {
        app.engine.preload(voice)
        fun say(text: String, rate: Float, method: Speedup.Method, stopAfter: Int = 99, again: Boolean = false): Triple<Long, Long, List<ByteArray>> {
            if (!again) app.engine.forgetSaid()
            val t = SystemClock.elapsedRealtime()
            var first = 0L
            val parts = ArrayList<ByteArray>()
            val take = { b: ByteArray -> if (first == 0L) first = SystemClock.elapsedRealtime() - t; parts += b; parts.size < stopAfter }
            app.engine.speak(text, voice, Engine.Options(rate = rate, speedMethod = method), { false }, onMore = take, onAudio = take)
            return Triple(first, SystemClock.elapsedRealtime() - t, parts)
        }
        fun size(parts: List<ByteArray>) = parts.sumOf { it.size } / 2
        for ((rate, method) in listOf(1f to Speedup.Method.SONIC, 2.7f to Speedup.Method.SONIC, 5f to Speedup.Method.SONIC, 2.7f to Speedup.Method.MODEL)) {
            val runs = (1..5).map { say(long, rate, method) }
            val (first, all, parts) = runs.sortedBy { it.first }[2]
            android.util.Log.i("TinyVocaTime", "STREAM ${voice.name} x$rate ${method.id}: first $first ms, all $all ms, ${parts.size} parts, ${size(parts) * 1000 / Engine.SAMPLE_RATE} ms of sound")
            assertTrue("$first of $all", parts.size > 2 && first < all * 0.7)
            File(app.filesDir, "stream-${voice.id}-$rate-${method.id}.pcm").outputStream().use { o -> parts.forEach { o.write(it) } }
        }
        // the finer Rubber Band needs all of the sound: one part, and as long as Sonic's
        val whole = say(long, 2.7f, Speedup.Method.RUBBERBAND).third
        assertEquals(1, whole.size)
        val sonic = size(say(long, 2.7f, Speedup.Method.SONIC).third)
        assertTrue("$sonic ${size(whole)}", abs(sonic - size(whole)) < sonic * 0.06)
        // enough in the first part for Android to begin with, at any speed
        for (rate in listOf(1f, 1.8f, 2.7f, 4f)) {
            val had = say(long, rate, Speedup.Method.SONIC).third[0].size
            android.util.Log.i("TinyVocaTime", "STREAM x$rate first part ${had / 2} samples")
            assertTrue("$rate $had", had >= 8192)
        }
        // short phrases, and the same again from memory: the same sound to the last bit
        for (text in listOf("Settings.", "Install, button.", "Six.", "Double tap to activate.", "A.")) for (rate in listOf(1f, 2.7f)) {
            val runs = (1..5).map { say(text, rate, Speedup.Method.SONIC) }
            val made = runs.sortedBy { it.first }[2]
            val again = say(text, rate, Speedup.Method.SONIC, again = true)
            android.util.Log.i("TinyVocaTime", "SHORT \"$text\" x$rate: first ${made.first} ms in ${made.third.size} parts, again ${again.first} ms, ${size(made.third) * 1000 / Engine.SAMPLE_RATE} ms of sound")
            fun all(parts: List<ByteArray>) = parts.fold(ByteArray(0)) { a, b -> a + b }
            org.junit.Assert.assertArrayEquals(all(runs.last().third), all(again.third))
        }
        assertEquals(2, say(long, 1f, Speedup.Method.SONIC, stopAfter = 2).third.size)
        // what was stopped halfway is not remembered as if it was all
        assertTrue(say(long, 1f, Speedup.Method.SONIC, again = true).third.size > 2)
        // through Speech, as the system asks for it: no pause may be put between the parts
        app.engine.forgetSaid()
        var said = 0
        app.speech.speak(long, voice, 1f, 1f, 1f, { false }) { said += it.size / 2; true }
        val once = size(say(long, 1f, Speedup.Method.SONIC).third)
        assertTrue("$said $once", abs(said - once) < Engine.SAMPLE_RATE / 20)
    }
}
