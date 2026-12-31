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
import kotlin.math.abs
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
        // The front ends of all languages together need more memory than a small emulator has: -e part 0/3, 1/3, 2/3.
        val (part, parts) = (InstrumentationRegistry.getArguments().getString("part") ?: "0/1").split("/").map { it.toInt() }
        val voices = app.speech.installedSpeakers().distinctBy { it.packageId }.filterIndexed { i, _ -> i % parts == part }
        for (v in voices) {
            val config = android.content.res.Configuration(context.resources.configuration)
            config.setLocale(Locale.forLanguageTag(app.speech.locale(v)))
            val res = context.createConfigurationContext(config).resources
            val own = ids.map { res.getString(it) }.filter { t -> t.any { it.isLetter() } && '%' !in t }.distinct().sortedBy { it.length }.take(20)
            // One letter or character, as when reading by characters: some models learned only from sentences and hardly said them.
            val single = when (app.speech.language(v)) {
                "zh" -> listOf("我", "有", "五", "饿", "一", "二", "A")
                "ja" -> listOf("あ", "う", "ん")
                "es" -> listOf("a", "e", "o", "sí", "ya")
                "ne" -> listOf("क", "आ", "ड", "हो", "र", "५", "a")
                "ml" -> listOf("അ", "ക", "ട")
                "en" -> listOf("a", "s", "b", "7")
                "th" -> listOf("ก", "่", "า", "ไป", "ค่ะ", "ๆ")
                else -> emptyList()
            }
            for (text in single + own + listOf("WhatsApp", "12", "Google Play 5", "Привет", "xD", "А. С. Пушкин", "user_name", "𝓱𝓮𝓵𝓵𝓸")) {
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

    /** With "Use only voices I assigned" no other voice reads by itself, whatever language is asked for. */
    @Test
    fun onlyAssignedVoicesRead() = kotlinx.coroutines.runBlocking {
        val app = App.of(context)
        val before = app.settings.current
        val all = app.speech.installedSpeakers()
        fun of(l: String) = all.filter { app.speech.language(it) == l }
        val en = of("en").first(); val ru = of("ru").firstOrNull(); val ja = of("ja"); val zh = of("zh")
        assumeTrue("Russian, Chinese and two Japanese voices are needed", ru != null && zh.isNotEmpty() && ja.size >= 2)
        fun who(text: String, asked: Speaker) = app.speech.runs(text, asked).map { it.first.id }.distinct()
        suspend fun set(only: Boolean, vararg voices: Pair<String, Speaker>) {
            for (script in listOf("Latin", "Cyrillic", "Kana", "Han", TextPrep.KAZAKH)) app.settings.setScriptVoice(script, voices.toMap()[script]?.id)
            app.settings.setOnlyAssigned(only)
            while (app.settings.current.let { it.onlyAssigned != only || it.scriptVoices != voices.associate { v -> v.first to v.second.id } }) Thread.sleep(10)
        }
        try {
            set(false)
            assertEquals(listOf(zh.first().id), who("東京", en))
            val mine = ja.last()
            set(true, "Kana" to mine)
            for (text in listOf("東京", "これは日本語です", "下载")) assertEquals(text, listOf(mine.id), who(text, en))
            assertEquals(listOf(mine.id), who("東京 これ", ja.first()))
            assertEquals(mine.id, app.speech.defaultVoice("ja")?.id)
            assertEquals(mine.id, app.speech.defaultVoice("zh")?.id)
            assertEquals("an unassigned voice reads", listOf(en.id), who("Привет", en))
            assertEquals("the phone would be silent", ru!!.id, app.speech.defaultVoice("ru")?.id)
            // no Japanese voice: the Chinese one reads the characters beside kana, whatever voice is asked for
            set(true, "Han" to zh.last())
            for (asked in listOf(en, zh.first())) {
                val read = app.speech.runs("日本語、さくら", asked).filter { (v, part) -> v.id == zh.last().id && "日本語" in part }
                assertEquals("asked for ${asked.id}", 1, read.size)
                assertTrue(heard(java.io.ByteArrayOutputStream().also { out -> app.speech.speak("日本語、さくら", asked, 1f, 1f, 1f, { false }) { out.write(it); true } }.toByteArray()).second > 300)
            }
            // a middle dot between Chinese words is no kana, half-width kana are
            set(false, "Kana" to mine, "Han" to zh.last())
            assertEquals(listOf(zh.last().id), who("约翰・史密斯", en))
            assertEquals(listOf(mine.id), who("東京ｶﾅ", en))
            // Android hands over the voice of another language where that is the assigned one
            set(true, "Kana" to mine)
            tts.setLanguage(Locale.CHINA)
            assertEquals(mine.id, tts.voice.name)
            set(true, "Kana" to mine, "Han" to zh.last(), "Cyrillic" to ru)
            assertEquals(listOf(mine.id), who("日本語、さくら", en))
            assertEquals(listOf(zh.last().id), who("下载", en))
            assertEquals(zh.last().id, app.speech.defaultVoice("zh")?.id)
            assertEquals(listOf(mine.id), who("東京", mine))
            assertEquals(listOf(ru.id), who("Привет", en))
            assertEquals(mine.id, tts.run { setLanguage(Locale.JAPAN); voice.name })
        } finally {
            set(before.onlyAssigned, *before.scriptVoices.mapNotNull { (k, id) -> all.firstOrNull { it.id == id }?.let { k to it } }.toTypedArray())
        }
    }

    /** "Voice for numbers": the voice of the chosen alphabet reads them, in any text; else that of the text around. */
    @Test
    fun numbersAreReadByTheChosenVoice() = kotlinx.coroutines.runBlocking {
        val app = App.of(context)
        val before = app.settings.current
        val all = app.speech.installedSpeakers()
        val en = all.first { app.speech.language(it) == "en" }; val ru = all.firstOrNull { app.speech.language(it) == "ru" }
        assumeTrue("a Russian voice is needed", ru != null)
        fun who(text: String, asked: Speaker, exactly: Boolean = false) = app.speech.runs(text, asked, exactly).map { it.first.id to it.second }
        suspend fun set(script: String, auto: Boolean = true) {
            app.settings.setNumbersScript(script); app.settings.setAutoSwitch(auto)
            while (app.settings.current.let { it.numbersScript != script || it.autoSwitch != auto }) Thread.sleep(10)
        }
        app.settings.setScriptVoice("Latin", en.id); app.settings.setScriptVoice("Cyrillic", ru!!.id)
        while (app.settings.current.scriptVoices.let { it["Latin"] != en.id || it["Cyrillic"] != ru.id }) Thread.sleep(10)
        try {
            set("")
            assertEquals(listOf(en.id to "Page 5 of 10"), who("Page 5 of 10", en))
            assertEquals(listOf(ru.id to "Страница 5 из 10"), who("Страница 5 из 10", en))
            set("Cyrillic")
            assertEquals(listOf(en.id to "Page", ru.id to "5", en.id to "of", ru.id to "10"), who("Page 5 of 10", en))
            assertEquals(listOf(ru.id to "15:04"), who("15:04", en))
            assertEquals(listOf(ru.id to "Страница 5 из 10"), who("Страница 5 из 10", en))
            assertEquals("a voice that is tried out", listOf(en.id to "Page 5"), who("Page 5", en, exactly = true))
            assertTrue(heard(java.io.ByteArrayOutputStream().also { out -> app.speech.speak("Page 5 of 10", en, 1f, 1f, 1f, { false }) { out.write(it); true } }.toByteArray()).second > 300)
            set("Latin")
            assertEquals(listOf(ru.id to "Страница", en.id to "5", ru.id to "из", en.id to "10"), who("Страница 5 из 10", en))
            assertEquals(listOf(en.id to "15:04"), who("15:04", ru))
            assertEquals(listOf(ru.id to "а", en.id to "1"), who("а1", ru))
            assertEquals(listOf(en.id to "5", ru.id to "г."), who("5г.", ru))
            assertEquals(listOf(en.id to "5", ru.id to "-й"), who("5-й", ru))
            set("Khmer")
            assertEquals("no voice for it", listOf(ru.id to "Страница 5"), who("Страница 5", en))
            set("Latin", auto = false)
            assertEquals(listOf(ru.id to "Страница 5"), who("Страница 5", ru))
        } finally {
            set(before.numbersScript, before.autoSwitch)
            for (script in listOf("Latin", "Cyrillic")) app.settings.setScriptVoice(script, before.scriptVoices[script])
        }
    }

    /** The voices chosen for emoji, symbols and single letters read them, whichever voice is asked for. */
    @Test
    fun emojiSymbolsAndLettersHaveTheirVoices() = kotlinx.coroutines.runBlocking {
        val app = App.of(context)
        val before = app.settings.current
        val all = app.speech.installedSpeakers()
        val en = all.first { app.speech.language(it) == "en" }; val ru = all.firstOrNull { app.speech.language(it) == "ru" }
        assumeTrue("a Russian voice is needed", ru != null)
        val other = all.firstOrNull { app.speech.language(it) == "en" && it.id != en.id } ?: en
        fun who(text: String, asked: Speaker, exactly: Boolean = false) = app.speech.runs(text, asked, exactly).map { it.first.id to it.second }
        suspend fun set(emoji: String, symbols: String, letters: Map<String, String>, level: String) {
            app.settings.setEmojiVoice(emoji); app.settings.setSymbolsVoice(symbols); app.settings.setSymbolLevel(level)
            for (x in listOf("Latin", "Cyrillic")) app.settings.setLetterVoice(x, letters[x].orEmpty())
            app.settings.setAutoSwitch(true); app.settings.setNumbersScript("")
            while (app.settings.current.let { it.emojiVoice != emoji || it.symbolsVoice != symbols || it.letterVoices != letters || it.symbolLevel != level || !it.autoSwitch || it.numbersScript != "" }) Thread.sleep(10)
        }
        app.settings.setScriptVoice("Latin", en.id); app.settings.setScriptVoice("Cyrillic", ru!!.id)
        while (app.settings.current.scriptVoices.let { it["Latin"] != en.id || it["Cyrillic"] != ru.id }) Thread.sleep(10)
        try {
            set("", "", emptyMap(), "voice")
            assertEquals(listOf(en.id to "👍"), who("👍", en)); assertEquals(listOf(ru.id to "👍"), who("👍", ru))
            set(ru.id, en.id, mapOf("Latin" to other.id, "Cyrillic" to ru.id), "voice")
            for (asked in listOf(en, ru)) {
                assertEquals(listOf(ru.id to "👍"), who("👍", asked))
                assertEquals(listOf(en.id to "★"), who("★", asked)); assertEquals(listOf(en.id to ","), who(",", asked))
                assertEquals(listOf(other.id to "b"), who("b", asked)); assertEquals(listOf(ru.id to "Ж"), who("Ж", asked))
            }
            assertEquals(listOf(en.id to "Good job", ru.id to "👍!"), who("Good job 👍!", en))
            assertEquals("the front end says it", listOf(en.id to "Hello, world!"), who("Hello, world!", en))
            assertEquals("a voice that is tried out", listOf(en.id to "👍"), who("👍", en, exactly = true))
            set(ru.id, ru.id, emptyMap(), "all")
            assertEquals(listOf(en.id to "Hello", ru.id to ",", en.id to "world", ru.id to "!"), who("Hello, world!", en))
            assertEquals(listOf(en.id to "It is 5% of 3.5"), who("It is 5% of 3.5", en))
            for (text in listOf("👍", "★", "Hello, 👍")) assertTrue(text, heard(java.io.ByteArrayOutputStream().also { out ->
                app.speech.speak(text, en, 1f, 1f, 1f, { false }) { out.write(it); true } }.toByteArray()).second > 200)
        } finally {
            set(before.emojiVoice, before.symbolsVoice, before.letterVoices, before.symbolLevel)
            app.settings.setNumbersScript(before.numbersScript); app.settings.setAutoSwitch(before.autoSwitch)
            for (script in listOf("Latin", "Cyrillic")) app.settings.setScriptVoice(script, before.scriptVoices[script])
        }
    }

    /** Languages of one alphabet are told apart once that is turned on; the model is downloaded as in the app. */
    @Test
    fun languagesOfOneAlphabetHaveTheirVoices() = kotlinx.coroutines.runBlocking {
        val app = App.of(context)
        val before = app.settings.current
        val all = app.speech.installedSpeakers()
        fun voice(l: String) = all.firstOrNull { app.speech.language(it) == l }
        val en = voice("en"); val ru = voice("ru"); val de = voice("de"); val kk = voice("kk")
        assumeTrue("English, Russian, German and Kazakh voices are needed", listOf(en, ru, de, kk).none { it == null })
        if (!app.store.isInstalled(Detector.PACKAGE.id)) app.store.install(Detector.PACKAGE.id, { _, _ -> }, { false })
        suspend fun set(on: Boolean, choices: Map<String, String>) {
            app.settings.setDetectLanguages(on)
            for (l in listOf("de", "kk", "fr", "en", "ru")) app.settings.setLanguageVoice(l, choices[l].orEmpty())
            while (app.settings.current.let { it.detectLanguages != on || it.languageVoices != choices }) Thread.sleep(10)
        }
        fun who(text: String, asked: Speaker = en!!, exactly: Boolean = false) = app.speech.runs(text, asked, exactly).map { app.speech.language(it.first) to it.second }
        val german = "Bitte schließen Sie das Fenster."; val kazakh = "барлық дауыстар"
        app.settings.setAutoSwitch(true); app.settings.setOnlyAssigned(false); app.settings.setNumbersScript("")
        app.settings.setScriptVoice("Latin", en!!.id); app.settings.setScriptVoice("Cyrillic", ru!!.id); app.settings.setScriptVoice(TextPrep.KAZAKH, null)
        while (app.settings.current.let { it.scriptVoices["Latin"] != en.id || it.scriptVoices["Cyrillic"] != ru.id || it.onlyAssigned || !it.autoSwitch }) Thread.sleep(10)
        try {
            set(false, emptyMap())
            assertEquals(listOf("en" to german), who(german)); assertEquals(listOf("ru" to "дауыстар"), who("дауыстар"))
            set(true, emptyMap())
            for (asked in listOf(en, de!!, ru)) {
                assertEquals(listOf("de" to german), who(german, asked))
                assertEquals(listOf("kk" to "дауыстар"), who("дауыстар", asked)); assertEquals(listOf("ru" to "Настройки"), who("Настройки", asked))
                assertEquals(listOf("en" to "Settings"), who("Settings", asked))
            }
            assertEquals(listOf("en" to "Please open the door.", "de" to german + " Danke schön!", "en" to "Thank you very much."),
                who("Please open the door. $german Danke schön! Thank you very much."))
            assertEquals(listOf("ru" to "Откройте окно, пожалуйста.", "kk" to "Терезені ашыңыз.", "de" to german), who("Откройте окно, пожалуйста. Терезені ашыңыз. $german"))
            assertEquals("a voice that is tried out", listOf("en" to german), who(german, en, exactly = true))
            suspend fun sure(words: Int, texts: Int) { app.settings.setDetectWords(words); app.settings.setDetectTexts(texts)
                while (app.settings.current.let { it.detectWords != words || it.detectTexts != texts }) Thread.sleep(10) }
            val word = "Zeile"
            val least = Detector.SURENESS.last { percent -> sure(percent, 95); who(word).single().first == "de" }
            android.util.Log.i("TinyVocaLoud", "$word is German up to $least percent")
            sure(before.detectWords, before.detectTexts)
            val kk2 = all.last { app.speech.language(it) == "kk" }
            set(true, mapOf("kk" to kk2.id))
            for (text in listOf("дауыстар", "Қосымша", "Терезені ашыңыз.")) assertEquals("one Kazakh voice", listOf(kk2.id to text), app.speech.runs(text, en).map { it.first.id to it.second })
            set(true, mapOf("kk" to SettingsState.NOT_READ))
            for (text in listOf("дауыстар", "Қосымша")) assertEquals("not switched to", listOf("ru" to text), who(text))
            set(true, mapOf("de" to SettingsState.NOT_READ))
            assertEquals(listOf("en" to german), who(german)); assertEquals("kk", who(kazakh).single().first)
            set(true, emptyMap())
            app.settings.setOnlyAssigned(true); while (!app.settings.current.onlyAssigned) Thread.sleep(10)
            assertEquals("nobody was assigned", listOf("en" to german), who(german))
            set(true, mapOf("de" to de.id))
            assertEquals(listOf("de" to german), who(german))
            val long = (1..200).joinToString(" ") { "Sentence $it is here, and $it more words. $german" }
            val start = System.nanoTime(); val parts = who(long); val ms = (System.nanoTime() - start) / 1e6
            assertEquals(400, parts.size)
            android.util.Log.i("TinyVocaLoud", "400 sentences in $ms ms")
            assertTrue("$ms ms", ms < 1500)
            val began = System.nanoTime(); repeat(200) { who("Settings") }; android.util.Log.i("TinyVocaLoud", "a word in ${(System.nanoTime() - began) / 2e8} ms")
            assertTrue(heard(java.io.ByteArrayOutputStream().also { out -> app.speech.speak(german, en, 1f, 1f, 1f, { false }) { out.write(it); true } }.toByteArray()).second > 800)
        } finally {
            set(before.detectLanguages, before.languageVoices)
            app.settings.setNumbersScript(before.numbersScript); app.settings.setAutoSwitch(before.autoSwitch); app.settings.setOnlyAssigned(before.onlyAssigned)
            for (script in listOf("Latin", "Cyrillic", TextPrep.KAZAKH)) app.settings.setScriptVoice(script, before.scriptVoices[script])
        }
    }

    /** Whatever the settings, and however odd the text: every letter, digit and sign goes to some voice, once and in its order. */
    @Test
    fun nothingIsLostBetweenTheVoices() = kotlinx.coroutines.runBlocking {
        val app = App.of(context)
        val before = app.settings.current
        val all = app.speech.installedSpeakers()
        val random = java.util.Random(7)
        val words = listOf("Hello", "world!", "Bitte", "schließen", "Настройки", "дауыстар", "Қосымша", "мүмкін.", "إعدادات", "مرحبا،", "115", "3.5%", "Rooms115", "5-й", "м²", "15:04", "https://a.org/b?c=1",
            "https", "👍", "👍🏽!", "❤️", "👨‍👩‍👧", "🇰🇿", "★", "...", "—", "C++", "(", ")", "«", "»", "x", "Ж", "z.", "B.", "\n", "\n\n", "\t", "don't", "and/or", "e\u0301te\u0301", "\u200f", "\ud83d", "#1", "1️⃣", "ﬁ", "\u00a0", "ʻoʻ", "7x", "=", "10", "日本", "ひ", "\u200c")
        val wrong = ArrayList<String>()
        fun plain(t: String) = t.filter { !it.isWhitespace() }
        val ids = listOf("") + all.map { it.id }
        fun <T> any(of: List<T>) = of[random.nextInt(of.size)]
        try {
            repeat(24) { round ->
                val emoji = any(ids); val symbols = any(ids); val words1 = any(Detector.SURENESS); val on = round % 3 != 0; val level = any(SymbolLevel.entries).id
                app.settings.setAutoSwitch(true); app.settings.setEmojiVoice(emoji); app.settings.setSymbolsVoice(symbols); app.settings.setSymbolLevel(level); app.settings.setDetectLanguages(on)
                app.settings.setLetterVoice("Latin", any(ids)); app.settings.setLetterVoice("Cyrillic", any(ids)); app.settings.setNumbersScript(any(listOf("", "Latin", "Cyrillic", "Arabic")))
                app.settings.setDetectTexts(any(Detector.SURENESS)); app.settings.setOnlyAssigned(random.nextInt(4) == 0); app.settings.setDetectWords(words1)
                app.settings.setLanguageVoice("de", any(listOf("", "-") + all.filter { app.speech.language(it) == "de" }.map { it.id }))
                while (app.settings.current.let { it.detectWords != words1 || it.emojiVoice != emoji || it.symbolsVoice != symbols || it.detectLanguages != on || it.symbolLevel != level }) Thread.sleep(5)
                repeat(150) {
                    val text = (0..random.nextInt(9)).joinToString(any(listOf(" ", " ", " ", ""))) { any(words) }
                    val got = runCatching { app.speech.runs(text, any(all)) }
                    if (got.isFailure) wrong += "$text: ${got.exceptionOrNull()}"
                    else if (plain(got.getOrThrow().joinToString("") { it.second }) != plain(text)) wrong += "${text.replace("\n", "/")} -> ${got.getOrThrow().map { it.second }}"
                }
            }
        } finally {
            app.settings.setEmojiVoice(before.emojiVoice); app.settings.setSymbolsVoice(before.symbolsVoice); app.settings.setSymbolLevel(before.symbolLevel); app.settings.setDetectLanguages(before.detectLanguages)
            for (l in listOf("Latin", "Cyrillic")) app.settings.setLetterVoice(l, before.letterVoices[l].orEmpty())
            app.settings.setNumbersScript(before.numbersScript); app.settings.setDetectTexts(before.detectTexts); app.settings.setDetectWords(before.detectWords)
            app.settings.setOnlyAssigned(before.onlyAssigned); app.settings.setAutoSwitch(before.autoSwitch); app.settings.setLanguageVoice("de", before.languageVoices["de"].orEmpty())
        }
        assertEquals("${wrong.size}: ${wrong.sortedBy { it.length }.take(12).joinToString("\n")}", 0, wrong.size)
    }

    /** A screen reader asks for the language of the phone, and leaves an engine that says "not supported": another voice speaks then. */
    @Test
    fun speaksOnAPhoneWithoutAVoiceOfItsLanguage() {
        val speech = App.of(context).speech
        val installed = speech.installedSpeakers()
        val (phone, other) = listOf("is", "el", "fi", "cs", "hu", "sv").filter { l -> installed.none { speech.language(it) == l } }
        val before = Locale.getDefault()
        try {
            Locale.setDefault(Locale(phone))
            val voice = speech.standIn()!!
            assertTrue("$phone is refused", tts.isLanguageAvailable(Locale(phone)) >= TextToSpeech.LANG_AVAILABLE)
            assertTrue(tts.setLanguage(Locale(phone)) >= TextToSpeech.LANG_AVAILABLE)
            assertEquals(speech.language(voice), speech.language(installed.first { it.id == tts.voice.name }))
            assertEquals("another missing language", TextToSpeech.LANG_NOT_SUPPORTED, tts.isLanguageAvailable(Locale(other)))
            // the voice that reads the alphabet of the language goes first
            speech.voiceForScript("Cyrillic")?.let { assertEquals(it.id, speech.standIn(installed, "uk")?.id) }
            assertEquals(null, speech.standIn(emptyList(), phone))
        } finally {
            Locale.setDefault(before)
            tts.setLanguage(before)
        }
    }

    /** An installed dictionary changes how the voices of its language say its words, and nothing else. */
    @Test
    fun wordsOfDictionariesAreRespelled() = kotlinx.coroutines.runBlocking {
        val app = App.of(context)
        val before = app.settings.current
        val had = app.dictionaries.installed.value
        val packages = app.speech.installedSpeakers().map { it.packageId }.distinct().mapNotNull { app.catalog.packages[it] }
            .filter { p -> app.dictionaries.forLanguage(p.language).any { it.kind == "respell" } }
        // words that the voices read wrong without the dictionary of their own language
        val native = mapOf("pl" to "popcorn", "fr" to "algorithme", "hi" to "धर्मनिरपेक्षता", "nl" to "compagnie", "bn" to "অনলাইনের", "zh" to "不战而降", "pt" to "tranquilamente")
        assumeTrue(packages.isNotEmpty())
        suspend fun choose(language: String, choice: DictionaryChoice) {
            app.settings.setDictionaryChoice(language, choice)
            while (app.settings.current.dictionaryChoice(language) != choice) kotlinx.coroutines.delay(10)
            app.dictionaries.apply(app.settings.current)
        }
        try {
            for (p in packages) {
                val config = java.io.File(app.store.dir(p.id), "model.json").takeIf { it.exists() }?.path
                fun said(text: String) = Py.encode(context, p.frontend ?: "en", config, text, p.language, false, false).flatMap { it.first.toList() }
                val own = "15 " + context.createConfigurationContext(android.content.res.Configuration().apply { setLocale(java.util.Locale(p.language)) }).getString(R.string.settings_pronunciation)
                val english = app.dictionaries.forLanguage(p.language).any { it.id.contains("-english-") }
                val word = native[p.language]?.takeIf { app.dictionaries.forLanguage(p.language).any { d -> d.id.endsWith("-native-words") } }
                choose(p.language, DictionaryChoice(enabled = false))
                val without = said("people government"); val ownWithout = said(own); val wordWithout = word?.let { said(it) }
                val all = app.dictionaries.forLanguage(p.language).filter { it.kind == "respell" }
                for (d in all) app.dictionaries.install(d, { _, _ -> }) { false }
                choose(p.language, DictionaryChoice(enabled = true, id = all.first().id))
                val with = said("people government")
                android.util.Log.i("TVF", "${p.id}: $without -> $with")
                if (english) assertTrue(p.id, with.isNotEmpty() && with != without)
                if (word != null) assertTrue("$word ${p.id}", said(word).isNotEmpty() && said(word) != wordWithout)
                assertEquals(p.id, ownWithout, said(own))
                val speaker = app.speech.installedSpeakers().first { it.packageId == p.id }
                if (english) assertTrue(p.id, app.engine.unread(listOf("people"), speaker).isEmpty())
                // switched off: all of the language, each one, and all but the one for this word
                choose(p.language, DictionaryChoice(enabled = false, id = all.first().id))
                assertEquals(p.id, without, said("people government"))
                choose(p.language, DictionaryChoice(off = all.map { it.id }.toSet()))
                assertEquals(p.id, without, said("people government"))
                choose(p.language, DictionaryChoice(off = all.map { it.id }.filter { !it.contains("-english-") }.toSet()))
                if (english) assertEquals(p.id, with, said("people government"))
                if (word != null) assertEquals(p.id, wordWithout, said(word))
            }
        } finally {
            for (p in packages) choose(p.language, before.dictionaryChoice(p.language))
            app.dictionaries.remove(packages.flatMap { p -> app.dictionaries.forLanguage(p.language).map { it.id } }.filter { it !in had })
            app.dictionaries.apply(app.settings.current)
        }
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
        for (v in app.speech.installedSpeakers().filter { app.speech.language(it) == "en" }.distinctBy { it.packageId }) // before the symbols setting names the signs
            assertEquals(v.packageId, Py.formulas(context, "7x + 3 = 24", "en"), app.engine.formulas("7x + 3 = 24", v))
        for (v in app.speech.installedSpeakers().distinctBy { it.packageId }) {  // every language has its own words for the signs
            val heard = app.engine.formulas("7x + 3 = 24", v)
            assertTrue("${v.packageId}: $heard", '+' !in heard && '=' !in heard && "24" in heard)
        }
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

    /** Five signs in a row are "5 backslash", whatever the front end does with signs and formulas. */
    @Test
    fun repeatedSignsAreCountedInEveryVoice() {
        val app = App.of(context)
        for (v in app.speech.installedSpeakers().distinctBy { it.packageId }) {
            val lang = app.speech.language(v)
            for (level in listOf(SymbolLevel.VOICE, SymbolLevel.SOME, SymbolLevel.ALL)) {
                fun read(text: String): String {
                    val r = Repeats()
                    val reads = { a: String, b: String -> app.engine.reads(a, b, v) }
                    val marked = app.engine.formulas(TextRules.countSigns(context, text, lang, level, null, r, reads), v)
                    return r.words(TextRules.symbols(context, TextPrep.emoji(context, marked, lang, true, level != SymbolLevel.VOICE, r), lang, level, null, reads))
                }
                for (c in "\\*=-+$/") {
                    val name = TextRules.nameOf(context, c, lang)
                    val said = read("$c$c$c$c$c")
                    if (level == SymbolLevel.ALL) assertEquals("${v.id} $level", "5 $name", said.trim())
                    assertTrue("${v.id} $level \"$said\"", said.trim() == "5 $name" || "$c$c$c$c$c" in said)
                }
                android.util.Log.i("SymbolNames", "$lang $level: " + listOf("\\\\\\\\\\", "a ===== b", "x+++2", "-----", "2***3", "wait...", "!!!!", "😂😂😂", "###").joinToString(" | ") { read(it) })
            }
        }
    }

    /** A letter typed in the Arabic alphabet is said by its name, which is much longer than its bare sound. */
    @Test
    fun arabicLettersAreSaidByName() {
        val app = App.of(context)
        val voices = app.speech.installedSpeakers().filter { app.speech.language(it) in setOf("ar", "fa", "ur") }.distinctBy { it.packageId }
        assumeTrue(voices.isNotEmpty())
        for (v in voices) for (letter in "ابتثجحخدذرزسشصضطظعغفقكلمنهويءأإآؤئىة\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652\u0653\u0654\u0655\u0670".map { "$it" } + "\u0651\u064e" + "ب\u0651\u064e") {
            var bytes = 0
            assertTrue(app.speech.speak(letter, v, 1f, 1f, 1f, { false }) { bytes += it.size; true })
            assertTrue("${v.id} ${letter.map { it.code.toString(16) }}: ${bytes / 48} ms", bytes / 48 > 150)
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

    /** The level that the loudest tenth of the speech exceeds, in dB. */
    private fun level(pcm: ByteArray): Double {
        val x = java.nio.ByteBuffer.wrap(pcm).order(java.nio.ByteOrder.LITTLE_ENDIAN).asShortBuffer()
        val power = DoubleArray(x.limit() / 480) { b -> Math.sqrt((0 until 480).sumOf { val v = x.get(b * 480 + it) / 32768.0; v * v } / 480) }
        val speech = power.filter { it > 0.1 * power.max() }.sorted()
        return 20 * Math.log10(speech[speech.size * 9 / 10])
    }

    private fun sample(v: Speaker): ByteArray {
        val app = App.of(context)
        val pcm = java.io.ByteArrayOutputStream()
        app.speech.speak(GetSampleText.SAMPLES.getValue(app.speech.language(v)), v, 1f, 1f, 1f, { false }, exactly = true) { pcm.write(it); true }
        return pcm.toByteArray()
    }

    /** When memory is low, voices not in use are closed, the one in use stays, and all of them read afterwards, also while memory is freed. */
    @Test
    fun speechGoesOnAfterMemoryIsFreed() {
        val app = App.of(context)
        val voices = app.speech.installedSpeakers().distinctBy { it.packageId }.filter { app.catalog.packages[it.packageId]?.model == null }.take(3)
        assumeTrue("three voices are needed", voices.size == 3)
        fun loud(v: Speaker) = assertTrue("${v.id} is not heard", heard(sample(v)).first > 0.01f)
        voices.forEach { loud(it) }
        val last = voices.last().packageId
        app.engine.freeMemory()
        assertTrue("a voice just used was closed: ${app.engine.loadedPackages()}", app.engine.loadedPackages().containsAll(voices.map { it.packageId }))
        app.engine.freeMemory(idle = -1)
        assertEquals(setOf(last), app.engine.loadedPackages())
        voices.forEach { loud(it) }
        var done = false
        val freeing = thread { while (!done) { app.engine.freeMemory(idle = -1); Thread.sleep(20) } }
        try { repeat(3) { voices.forEach { loud(it) } } } finally { done = true; freeing.join() }
    }

    /** No voice is much quieter than the others by itself. */
    @Test
    fun voicesAreAboutEquallyLoud() {
        val app = App.of(context)
        val levels = app.speech.installedSpeakers().filter { app.catalog.packages[it.packageId]?.imported == false && app.settings.current.voice(it.id) == VoiceSettings() }
            .associate { it.id to level(sample(it)) }
        android.util.Log.i("TinyVocaLoud", levels.entries.joinToString { "${it.key} %.1f".format(it.value) })
        assertTrue("$levels", levels.values.all { it > -16.5 })
    }

    @Test
    fun everyVoiceHasItsOwnVolumePitchAndRate() = kotlinx.coroutines.runBlocking {
        val app = App.of(context)
        val (v, other) = app.speech.installedSpeakers().filter { app.speech.language(it) == "en" }.also { assumeTrue(it.size >= 2) }
        val before = listOf(v, other).associateWith { app.settings.current.voice(it.id) }
        suspend fun set(who: Speaker, own: VoiceSettings) {
            app.settings.changeVoice(who.id) { own }
            while (app.settings.current.voice(who.id) != own) kotlinx.coroutines.delay(10)
        }
        try {
            set(v, VoiceSettings()); set(other, VoiceSettings())
            val usual = sample(v)
            val others = sample(other).size
            set(v, VoiceSettings(volume = 50))
            assertEquals(level(usual) - 6, level(sample(v)), 0.7)
            set(v, VoiceSettings(volume = 200))
            assertTrue(level(sample(v)) > level(usual) + 1.5)
            set(v, VoiceSettings(rate = 200))
            assertEquals(0.5, sample(v).size / usual.size.toDouble(), 0.12)
            assertEquals(1.0, sample(other).size / others.toDouble(), 0.03)
            set(v, VoiceSettings(pitch = 130))
            val high = sample(v)
            assertEquals(1.0, high.size / usual.size.toDouble(), 0.1)
            assertEquals(1.25, pitch(high) / pitch(usual), 0.15)
            set(v, VoiceSettings(pitch = 40))
            assertEquals(0.4, pitch(sample(v)) / pitch(usual), 0.1)
            set(v, VoiceSettings(inflection = 0))
            assertTrue(spread(sample(v)) < 0.75 * spread(usual))
        } finally { before.forEach { (who, own) -> set(who, own) } }
    }

    /** The neural Arabic and German models have no input for the pitch (Engine.runStandard): it changes all the same, and the length does not. */
    @Test
    fun neuralVoicesChangeTheirPitch() {
        val app = App.of(context)
        val voices = app.speech.installedSpeakers().filter { it.packageId.endsWith("-neural") || "aula" in it.packageId }.groupBy { it.packageId }.flatMap { it.value.take(3) }
        assumeTrue("no neural voice is installed", voices.isNotEmpty())
        val wrong = ArrayList<String>()
        fun middle(values: List<Double>) = values.sorted()[values.size / 2]
        for (v in voices) {
            fun say(pitch: Float, rate: Float = 1f): ByteArray {
                val pcm = java.io.ByteArrayOutputStream()
                app.engine.forgetSaid()
                app.engine.speak(GetSampleText.SAMPLES.getValue(app.speech.language(v)), v, Engine.Options(rate = rate, pitch = pitch), { false }) { pcm.write(it); true }
                return pcm.toByteArray()
            }
            // these models draw noise, and one of them its lengths, anew each time: the middle of five
            for (rate in listOf(1f, 2.5f)) {
                val usual = List(5) { say(1f, rate) }
                for (pitch in listOf(0.7f, 1.3f)) {
                    val made = List(5) { say(pitch, rate) }
                    val height = middle(made.map { pitch(it).toDouble() }) / middle(usual.map { pitch(it).toDouble() })
                    val length = middle(made.map { it.size.toDouble() }) / middle(usual.map { it.size.toDouble() })
                    val line = "${v.id} rate $rate pitch $pitch: ${"%.2f".format(height)}, length ${"%.2f".format(length)}"
                    android.util.Log.i("TinyVocaLoud", line)
                    if (rate == 1f && abs(height - pitch) > 0.12) wrong += line  // Sonic leaves too little of a period to measure
                    if (abs(length - 1) > 0.12) wrong += line
                }
            }
        }
        assertEquals(emptyList<String>(), wrong)
    }

    /** Inflection: at 0 the pitch hardly moves, at 2 more than usual; the length and the height stay. Only where the voice screen offers it. */
    @Test
    fun inflectionMovesThePitch() {
        val app = App.of(context)
        val wrong = ArrayList<String>()
        for (v in app.speech.installedSpeakers().distinctBy { it.packageId }.filter { app.catalog.packages.getValue(it.packageId).takesInflection }) {
            // Sentence by sentence: some voices (Yamato) say each at a height of its own, which stays when nothing moves.
            val sentences = GetSampleText.SAMPLES.getValue(app.speech.language(v)).split(Regex("(?<=[.!?。！？।]) *")).filter { it.length > 5 }
            fun say(inflection: Float): List<ByteArray> = sentences.map { text ->
                val pcm = java.io.ByteArrayOutputStream()
                app.engine.speak(text, v, Engine.Options(inflection = inflection), { false }, onMore = { pcm.write(it); true }) { pcm.write(it); true }
                pcm.toByteArray()
            }
            val said = listOf(0f, 1f, 2f).map { say(it) }
            val (flat, usual, lively) = said.map { all -> all.map { spread(it) }.average() }
            val (shorter, length, longer) = said.map { all -> all.sumOf { it.size }.toDouble() }
            val line = "${v.id} spread ${listOf(flat, usual, lively).map { "%.1f".format(it) }}, length ${"%.2f".format(shorter / length)} ${"%.2f".format(longer / length)}"
            android.util.Log.i("TinyVocaLoud", line)
            if (flat > 0.75 * usual || lively < usual) wrong += line
            if (abs(shorter / length - 1) > 0.1 || abs(longer / length - 1) > 0.1) wrong += line
        }
        assertEquals(emptyList<String>(), wrong)
    }

    /** The Sakhiya voices have four models: a zip has to have them all, and is then read as the voice from the list is. */
    @Test
    fun aVoiceOfFourPartsIsImported() {
        val app = App.of(context)
        val packages = app.catalog.packages.values.filter { it.chained && !it.imported && app.store.isInstalled(it.id) }
        assumeTrue("No such voice is installed", packages.isNotEmpty())
        for (p in packages) {
            fun zip(name: String, without: String?) = java.io.File(context.cacheDir, name).apply {
                java.util.zip.ZipOutputStream(outputStream()).use { z ->
                    for (f in p.files.map { it.dest }.filter { it != without }) {
                        z.putNextEntry(java.util.zip.ZipEntry(f)); java.io.File(app.store.dir(p.id), f).inputStream().use { it.copyTo(z) }; z.closeEntry()
                    }
                }
            }
            for (part in Engine.CHAIN) {
                val broken = zip("broken.zip", part)
                assertTrue("${p.id} without $part", runCatching { app.store.import(android.net.Uri.fromFile(broken)) { Py.detect(app, it) } }.isFailure)
                broken.delete()
            }
            val whole = zip("four-parts.zip", null)
            val got = app.store.import(android.net.Uri.fromFile(whole)) { Py.detect(app, it) }
            try {
                assertEquals(listOf(p.frontend, p.language, p.requires.toList()), listOf(got.frontend, got.language, got.requires.toList()))
                val pcm = java.io.ByteArrayOutputStream()
                app.speech.speak(GetSampleText.SAMPLES.getValue(p.language), got.speakers.single(), 1f, 1f, 1f, { false }) { pcm.write(it); true }
                val (level, ms) = heard(pcm.toByteArray())
                assertTrue("${p.id}: level $level, $ms ms", level > 0.04f && ms > 1500)
            } finally { app.store.remove(got.id); whole.delete() }
        }
    }

    /** One switch gives every voice the sound it has with a switch of its own; the voices without a use for Vocos stay as they are. */
    @Test
    fun vocosForAllVoices() = kotlinx.coroutines.runBlocking {
        val app = App.of(context)
        assumeTrue("Vocos is not installed", app.store.isInstalled(Engine.VOCOS))
        val before = app.settings.current
        suspend fun set(all: Boolean, voice: Speaker? = null) {
            app.settings.setVocosForAll(all)
            for (v in app.speech.installedSpeakers().distinctBy { it.packageId }) app.settings.changeVoice(v.id) { it.copy(vocos = v == voice) }
            while (app.settings.current.let { it.vocosForAll != all || voice != null && !it.voice(voice.id).vocos }) Thread.sleep(10)
        }
        try {
            for (v in app.speech.installedSpeakers().distinctBy { it.packageId }) {
                val text = GetSampleText.SAMPLES.getValue(app.speech.language(v)).substringBefore(' ')
                fun say(): ByteArray { val pcm = java.io.ByteArrayOutputStream()
                    app.speech.speak(text, v, 1f, 1f, 1f, { false }, exactly = true) { pcm.write(it); true }; return pcm.toByteArray() }
                // most models draw noise anew each time; a phrase said the same way is kept, and comes back byte for byte
                app.engine.forgetSaid()
                set(false); val plain = say()
                assertTrue("${v.id} is not kept", say().contentEquals(plain))
                set(true); val all = say()
                if (!app.catalog.packages.getValue(v.packageId).takesVocos) { assertTrue(v.id, plain.contentEquals(all)); continue }
                assertTrue(v.id, !plain.contentEquals(all))
                set(false, v); assertTrue(v.id, say().contentEquals(all))
                android.util.Log.i("TinyVocaLoud", "${v.id}: Vocos for all is heard")
            }
        } finally {
            app.settings.setVocosForAll(before.vocosForAll)
            for (v in app.speech.installedSpeakers().distinctBy { it.packageId }) app.settings.changeVoice(v.id) { before.voice(v.id) }
        }
    }

    /** Vocos changes how speech sounds, not what is said, how long it is or how loud. */
    @Test
    fun vocosKeepsTheSpeech() {
        val app = App.of(context)
        assumeTrue("Vocos is not installed", app.store.isInstalled(Engine.VOCOS))
        val wrong = ArrayList<String>()
        for (v in app.speech.installedSpeakers().distinctBy { it.packageId }.filter { app.catalog.packages.getValue(it.packageId).takesVocos }) {
            val hello = GetSampleText.SAMPLES.getValue(app.speech.language(v))
            app.engine.speak(hello, v, Engine.Options(vocos = true), { false }) { true }  // loads the models
            for ((what, text) in listOf("long" to hello.replace(Regex("[.!?,]"), "") + " " + hello, "short" to hello.substringBefore(' '))) for (rate in listOf(1f, 2.7f)) {
                fun say(vocos: Boolean): Triple<ByteArray, Long, Long> {
                    app.engine.forgetSaid()
                    val pcm = java.io.ByteArrayOutputStream(); val start = System.nanoTime(); var first = 0L
                    app.engine.speak(text, v, Engine.Options(rate = rate, vocos = vocos), { false }, onMore = { pcm.write(it); true }) { if (first == 0L) first = System.nanoTime() - start; pcm.write(it); true }
                    return Triple(pcm.toByteArray(), first / 1_000_000, (System.nanoTime() - start) / 1_000_000)
                }
                val (a, firstA, allA) = say(false)
                val (b, firstB, allB) = say(true)
                val line = "${v.id} $what $rate: length %.3f, level %+.1f dB, first $firstA -> $firstB ms, all $allA -> $allB ms".format(b.size / a.size.toFloat(), level(b) - level(a))
                android.util.Log.i("TinyVocaLoud", line)
                if (a.contentEquals(b) || b.size / a.size.toFloat() !in 0.9f..1.1f || Math.abs(level(b) - level(a)) > if (what == "long") 2.5 else 4.0) wrong += line  // the Nepali voices lose most: 2.4 and 3.6
            }
        }
        assertTrue("$wrong", wrong.isEmpty())
    }

    /** Very slow speech is as long as it should be: long phrases are not cut off where a model has to stop. */
    @Test
    fun slowSpeechIsReadToTheEnd() {
        val app = App.of(context)
        val wrong = ArrayList<String>()
        val text = mapOf("en" to "the garden behind the old house was full of apple trees and children who came there to play every summer afternoon until it became dark and cold",
            "ru" to "в саду за старым домом росли яблони и каждое лето туда приходили дети которые играли до самого вечера пока не становилось темно и холодно")
        for (v in app.speech.installedSpeakers().distinctBy { it.packageId }.filter { app.speech.language(it) in text }) for (method in listOf(Speedup.Method.SONIC, Speedup.Method.MODEL)) {
            fun bytes(rate: Float): Int { var n = 0
                app.engine.speak(text.getValue(app.speech.language(v)), v, Engine.Options(rate = rate, speedMethod = method), { false }, onMore = { n += it.size; true }) { n += it.size; true }
                return n }
            val usual = bytes(1f)
            for (rate in listOf(0.5f, 0.2f)) { val ratio = bytes(rate) * rate / usual
                android.util.Log.i("TinyVocaLoud", "${v.id} $method $rate: $ratio")
                if (ratio !in 0.85f..1.2f) wrong += "${v.id} $method $rate: $ratio" }
        }
        assertTrue("$wrong", wrong.isEmpty())
    }

    /** The middle pitch of the voiced parts, in Hz. */
    /** Semitones between the pitch of the lower and the higher parts of the speech */
    private fun spread(pcm: ByteArray): Double {
        val step = Engine.SAMPLE_RATE / 5 * 2  // a fifth of a second
        val heights = (0 until pcm.size - step step step / 2).map { pitch(pcm.copyOfRange(it, it + step)).toDouble() }.filter { it > 60 && it < 580 }.sorted()
        return if (heights.size < 4) 0.0 else 12 * kotlin.math.ln(heights[heights.size * 5 / 6] / heights[heights.size / 6]) / kotlin.math.ln(2.0)
    }

    private fun pitch(pcm: ByteArray): Double {
        val b = java.nio.ByteBuffer.wrap(pcm).order(java.nio.ByteOrder.LITTLE_ENDIAN).asShortBuffer()
        val x = FloatArray(b.limit()) { b.get(it) / 32768f }
        val found = ArrayList<Double>()
        for (from in 0 until x.size - 1600 step 600) {
            fun alike(lag: Int): Float { var ab = 0f; var a = 1e-6f; var c = 1e-6f
                for (i in from until from + 960) { ab += x[i] * x[i + lag]; a += x[i] * x[i]; c += x[i + lag] * x[i + lag] }
                return if (a < 0.5f) 0f else ab / kotlin.math.sqrt(a * c) }
            val all = FloatArray(341) { if (it < 40) 0f else alike(it) }
            val peaks = (41..339).filter { all[it] > 0.8f && all[it] >= all[it - 1] && all[it] >= all[it + 1] }
            val most = peaks.maxOfOrNull { all[it] } ?: continue
            found += Engine.SAMPLE_RATE / peaks.first { all[it] > 0.92f * most }.toDouble()
        }
        return if (found.isEmpty()) 0.0 else found.sorted()[found.size / 2]
    }
}
