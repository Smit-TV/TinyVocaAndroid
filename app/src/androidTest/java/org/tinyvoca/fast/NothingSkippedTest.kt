package org.tinyvoca.fast

import android.os.Bundle
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import java.util.Collections
import java.util.Locale
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import kotlin.concurrent.thread
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

/**
 * On a phone or emulator with voices installed: the app is used as other apps use it, through Android's
 * text-to-speech, and every phrase asked for has to give sound. See README.md, "Tests".
 */
@RunWith(AndroidJUnit4::class)
class NothingSkippedTest {
    private val context = InstrumentationRegistry.getInstrumentation().targetContext
    private lateinit var tts: TextToSpeech
    private val sound = ConcurrentHashMap<String, Int>()            // phrase -> bytes of sound
    private val ended = Collections.synchronizedMap(HashMap<String, String>())
    private val latches = ConcurrentHashMap<String, CountDownLatch>()

    @Before
    fun connect() {
        val ready = CountDownLatch(1)
        var status = TextToSpeech.ERROR
        tts = TextToSpeech(context, { status = it; ready.countDown() }, context.packageName)
        assertTrue("the engine did not start", ready.await(30, TimeUnit.SECONDS))
        assertEquals(TextToSpeech.SUCCESS, status)
        tts.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
            override fun onStart(id: String) {}
            override fun onAudioAvailable(id: String, audio: ByteArray) { sound.merge(id, audio.size, Int::plus) }
            private fun end(id: String, how: String) { ended[id] = how; latches[id]?.countDown() }
            override fun onDone(id: String) = end(id, "done")
            override fun onStop(id: String, interrupted: Boolean) = end(id, "stopped")
            @Deprecated("Deprecated in Java") override fun onError(id: String) = end(id, "error")
            override fun onError(id: String, code: Int) = end(id, "error $code")
        })
        assumeTrue("no English voice is installed", tts.setLanguage(Locale.US) >= TextToSpeech.LANG_AVAILABLE)
    }

    @After
    fun disconnect() = tts.shutdown()

    private fun say(id: String, text: String, queue: Int): CountDownLatch {
        val latch = CountDownLatch(1).also { latches[id] = it }
        assertEquals(TextToSpeech.SUCCESS, tts.speak(text, queue, Bundle(), id))
        return latch
    }

    /** As a screen reader does: each phrase cuts off the one before; the last one is heard to its end. */
    @Test
    fun phraseAfterAnInterruptedOneIsRead() {
        tts.setSpeechRate(3f)
        val lost = ArrayList<String>()
        repeat(40) { n ->
            say("cut$n", "This is a longer phrase number $n, which is about to be cut off by the next one.", TextToSpeech.QUEUE_FLUSH)
            Thread.sleep((n * 13L) % 160)
            val id = "kept$n"
            assertTrue("$id did not end", say(id, "Ok.", TextToSpeech.QUEUE_FLUSH).await(20, TimeUnit.SECONDS))
            if ((sound[id] ?: 0) < 2000 || ended[id] != "done") lost += "$id: ${ended[id]}, ${sound[id] ?: 0} bytes"
        }
        assertTrue("${lost.size} of 40 phrases were skipped: $lost", lost.isEmpty())
    }

    /** Models are unloaded to make room for others; not while they speak. */
    @Test
    fun loadingOtherVoicesDoesNotSkipPhrases() {
        val app = App.of(context)
        val voices = app.speech.installedSpeakers().distinctBy { it.packageId }
        assumeTrue("needs four voice packages", voices.size >= 4)
        var on = true
        val loader = thread { while (on) voices.forEach { if (on) app.engine.preload(it) } }
        val lost = ArrayList<String>()
        try {
            repeat(4) { round ->
                for (v in voices) {
                    val text = GetSampleText.SAMPLES[app.speech.language(v)] ?: "12345"
                    var bytes = 0
                    val ok = runCatching { app.engine.speak(text, v, Engine.Options(), { false }) { bytes += it.size; true } }
                    if (ok.isFailure || bytes < 20000) lost += "${v.id} in round $round: $bytes bytes ${ok.exceptionOrNull() ?: ""}"
                }
            }
        } finally { on = false; loader.join() }
        assertTrue("skipped: $lost", lost.isEmpty())
    }

    /** The level of the loud parts of 16-bit sound, and its length. */
    private fun heard(pcm: ByteArray): Pair<Float, Int> {
        val x = FloatArray(pcm.size / 2) { ((pcm[2 * it].toInt() and 255) or (pcm[2 * it + 1].toInt() shl 8)) / 32768f }
        val frames = x.toList().chunked(240) { f -> kotlin.math.sqrt(f.fold(0f) { a, v -> a + v * v } / f.size) }.sorted()
        return (frames.getOrNull(frames.size * 9 / 10) ?: 0f) to x.size / 24
    }

    /** Short phrases are what a screen reader says all day: every voice has to say every one loud enough to hear. */
    @Test
    fun everyVoiceReadsShortPhrasesAloud() {
        val app = App.of(context)
        val ids = R.string::class.java.fields.map { it.getInt(null) }
        val lost = ArrayList<String>()
        for (v in app.speech.installedSpeakers().distinctBy { it.packageId }) {
            val config = android.content.res.Configuration(context.resources.configuration)
            config.setLocale(Locale.forLanguageTag(app.speech.locale(v)))
            val res = context.createConfigurationContext(config).resources
            val own = ids.map { res.getString(it) }.filter { t -> t.any { it.isLetter() } && '%' !in t }.distinct().sortedBy { it.length }.take(20)
            for (text in own + listOf("WhatsApp", "12", "Google Play 5", "Привет", "xD", "А. С. Пушкин", "user_name", "𝓱𝓮𝓵𝓵𝓸")) {
                val pcm = java.io.ByteArrayOutputStream()
                app.speech.speak(text, v, 1f, 1f, 1f, { false }) { pcm.write(it); true }
                val (level, ms) = heard(pcm.toByteArray())
                if (level < 0.04f || ms < 100) lost += "${v.id} \"$text\": level $level, $ms ms"
            }
        }
        assertTrue("${lost.size} not heard: $lost", lost.isEmpty())
    }

    /** Words of another alphabet, when no voice for it is installed. */
    @Test
    fun wordsOfOtherAlphabetsHaveSounds() {
        val app = App.of(context)
        val lost = ArrayList<String>()
        for (v in app.speech.installedSpeakers().distinctBy { it.packageId }) {
            val script = TextPrep.scriptOfLanguage(app.speech.language(v))
            for (word in TextPrep.foreignWords("Google Привет қазақ العربية שלום हिन्दी 한국어 中文 ελληνικά ქართული ไทย", script)) {
                if (app.engine.unread(listOf(word), v).isEmpty()) continue
                val written = Transliteration.into(word, script)
                if (app.engine.unread(listOf(written), v).isNotEmpty()) lost += "${v.id}: $word as $written"
            }
        }
        assertTrue("no sounds: $lost", lost.isEmpty())
    }
}
