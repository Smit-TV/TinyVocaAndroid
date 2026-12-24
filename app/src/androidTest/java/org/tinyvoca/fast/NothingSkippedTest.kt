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
    fun latinWordsHaveSoundsInEveryVoice() {
        val app = App.of(context)
        val lost = ArrayList<String>()
        for (v in app.speech.installedSpeakers().distinctBy { it.packageId }) {
            val script = TextPrep.scriptOfLanguage(app.speech.language(v))
            for (word in TextPrep.foreignWords("Google Wi-Fi Bluetooth", script)) {
                if (app.engine.unread(listOf(word), v).isEmpty()) continue
                val written = Transliteration.into(word, script)
                if (app.engine.unread(listOf(written), v).isNotEmpty()) lost += "${v.id}: $word as $written"
            }
        }
        assertTrue("no sounds: $lost", lost.isEmpty())
    }

    /** A voice reads its own language: an alphabet without a voice is left out, and the phrase still ends as others do. */
    @Test
    fun alphabetsWithoutAVoiceAreNotRead() {
        val app = App.of(context)
        val voice = app.speech.installedSpeakers().first { it.packageId == "en-tinyvoca" }
        assumeTrue(listOf("Han", "Kana", "Hangul").all { app.speech.voiceForScript(it) == null })
        fun bytes(text: String): Int {
            var n = 0
            assertTrue(app.speech.speak(text, voice, 1f, 1f, 1f, { false }) { n += it.size; true })
            return n
        }
        for (text in listOf("下载", "下", "《中文》，中文。", "こんにちは", "안녕하세요")) assertEquals(text, 0, bytes(text))
        assertEquals(bytes("64").toDouble(), bytes("64 下载").toDouble(), 200.0)
        assertTrue(bytes("Привет") > 0)  // it has a voice
        val id = "chinese"
        assertTrue("it did not end", say(id, "下载", TextToSpeech.QUEUE_FLUSH).await(5, TimeUnit.SECONDS))
        assertEquals("done", ended[id])
    }

    /** "7x" is "seven x", not "seven times" (tvf/formulas.py). */
    @Test
    fun formulasAreReadAsTheyAreSaid() {
        val app = App.of(context)
        assumeTrue(app.store.isInstalled("en-tinyvoca"))
        val config = java.io.File(app.store.dir("en-tinyvoca"), "model.json").takeIf { it.exists() }?.path
        fun said(text: String) = Py.encode(context, "en", config, text, "en", false, false).flatMap { it.first.toList() }
        assertEquals(said("seven x plus three equals twenty four"), said("7x + 3 = 24"))
        assertEquals(said("x squared minus five"), said("x^2 - 5"))
        assertEquals(said("ten times faster"), said("10x faster"))
        // the setting's own explanation, as a screen reader joins it
        val summary = context.getString(R.string.math_reading) + "\n" + context.getString(R.string.math_reading_summary) + "\nSwitch Checked"
        val heard = app.engine.formulas(summary, app.speech.installedSpeakers().first { it.packageId == "en-tinyvoca" })
        assertTrue(heard, "times" !in heard)
        val voice = app.speech.installedSpeakers().first { it.packageId == "en-tinyvoca" }
        for (level in SymbolLevel.entries) {  // signs of a formula are not named one by one ("caret")
            val text = TextRules.symbols(context, app.engine.formulas("x^2 - 5", voice), "en", level) { _, _ -> true }
            assertEquals("$level", said("x squared minus five"), said(text))
        }
        try {
            Py.setFormulas(context, false)
            assertEquals(said("seven times"), said("7x"))
        } finally {
            Py.setFormulas(context, true)
        }
    }

    /** "C++" is "C plus plus" and "C#" "C sharp", with every symbols setting but "none", whatever the front end does with the signs. */
    @Test
    fun plusPlusIsReadInEveryVoice() {
        val app = App.of(context)
        for (v in app.speech.installedSpeakers().distinctBy { it.packageId }) {
            val lang = app.speech.language(v)
            for (level in listOf(SymbolLevel.VOICE, SymbolLevel.SOME, SymbolLevel.ALL)) {
                fun read(text: String) = TextRules.symbols(context, app.engine.formulas(text, v), lang, level) { a, b -> app.engine.reads(a, b, v) }
                val plus = TextRules.nameOf(context, '+', lang)
                assertEquals("${v.id} $level", "C $plus $plus", read("C++"))
                val dot = TextRules.symbols(context, "a.b", lang, SymbolLevel.ALL) { _, _ -> false }.removePrefix("a ").removeSuffix(" b")
                for ((name, end) in listOf("mysite" to "kz", "place" to "rf", "town" to "su", "example" to "com")) {
                    val said = read("$name.$end")  // by name, or by the front end itself
                    assertTrue("${v.id} $level: $said", said == "$name $dot $end" || said == "$name.$end" && app.engine.reads(said, "$name $end", v))
                }
                assertTrue("${v.id} $level", read("C#").matches(Regex("C [\\p{L}\\p{M}]+")))
                android.util.Log.i("SymbolNames", "$lang $level: " + listOf("C++", "C#", "-5", "a + b = c", "user@example.com", "my_file.txt", "2 + 2 = 4", "15:04", "node.js", "mysite.kz", "place.rf", "town.su", "user@example.kz", "https://mysite.kz/news", "www.mysite.kz", "mysite.kz/news", "mail.mysite.kz", "https://example.com/a-b", "#5", "x - y").joinToString(" | ") { read(it) })
            }
            assertTrue(v.id, app.engine.unread(listOf(TextRules.nameOf(context, '+', lang)), v).isEmpty())
        }
    }

    /** A letter typed in the Arabic alphabet is said by its name, which is much longer than its bare sound. */
    @Test
    fun arabicLettersAreSaidByName() {
        val app = App.of(context)
        val voices = app.speech.installedSpeakers().filter { app.speech.language(it) in setOf("ar", "fa", "ur") }.distinctBy { it.packageId }
        assumeTrue(voices.isNotEmpty())
        for (v in voices) for (letter in "ابتثجحخدذرزسشصضطظعغفقكلمنهويءأإآؤئىة\u064e\u0651") {
            var bytes = 0
            assertTrue(app.speech.speak("$letter", v, 1f, 1f, 1f, { false }) { bytes += it.size; true })
            assertTrue("${v.id} U+${letter.code.toString(16)}: ${bytes / 48} ms", bytes / 48 > 150)
        }
    }

    /** Random mixtures of words, numbers and signs, with every symbols setting: nothing fails, and what has words is heard. */
    @Test
    fun oddTextsAreRead() {
        val app = App.of(context)
        val voices = app.speech.installedSpeakers().filter { it.packageId in listOf("en-tinyvoca", "ru-tinyvoca") }.distinctBy { it.packageId }
        assumeTrue(voices.size == 2)
        val parts = listOf("x", "a", "word", "слово", "7", "12.5", "2025-03-10", "09:40", "app-2.apk", "7x", "=", "+", "-", "/", "*", "^", "(", ")", "²", "½",
            "!", "%", "$", "下载", "かな", "π", "👍", "№", "«", "»", "&", "@", "#", "\n", " ", " ", " ", " ", ", ", ". ")
        val random = java.util.Random(7)
        val before = app.settings.current
        val lost = ArrayList<String>()
        try {
            for (level in SymbolLevel.entries) {
                kotlinx.coroutines.runBlocking { app.settings.setSymbolLevel(level.id); app.settings.setSplitSentences(level != SymbolLevel.SOME) }
                Thread.sleep(300)
                repeat(45) { n ->
                    val text = (1..1 + random.nextInt(9)).joinToString("") { parts[random.nextInt(parts.size)] }
                    var bytes = 0
                    val ok = runCatching { app.speech.speak(text, voices[n % 2], 2.7f, 1f, 1f, { false }) { bytes += it.size; true } }
                    if (ok.isFailure || bytes == 0 && Regex("word|слово|\\d").containsMatchIn(text)) lost += "$level ${voices[n % 2].packageId} [$text] $ok"
                }
            }
        } finally {
            kotlinx.coroutines.runBlocking { app.settings.setSymbolLevel(before.symbolLevel); app.settings.setSplitSentences(before.splitSentences) }
        }
        assertTrue("${lost.size}: $lost", lost.isEmpty())
    }

    /** Rubber Band takes 22 seconds at once: what is longer must be sped up to its end. */
    @Test
    fun longSoundsAreSpedUpToTheEnd() {
        for (seconds in listOf(1, 11, 21, 23, 32)) {
            val wave = FloatArray(seconds * Engine.SAMPLE_RATE) { 0.4f * kotlin.math.sin(it * 0.04f) }
            for (method in Speedup.Method.entries.filter { it != Speedup.Method.MODEL }) {
                val out = Speedup.apply(method, wave, 2.5f)
                assertEquals("$method, $seconds s", wave.size / 2.5, out.size.toDouble(), wave.size * 0.02)
                assertTrue("$method, $seconds s: the end is silent", out.takeLast(4000).take(2000).any { kotlin.math.abs(it) > 0.2f })
            }
        }
    }
}
