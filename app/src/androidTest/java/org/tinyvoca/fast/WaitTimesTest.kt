package org.tinyvoca.fast

import android.os.Bundle
import android.os.SystemClock
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

/** How long a screen reader waits, through Android's own TextToSpeech: for the first sound, and for the end after "stop". The log has it: "WAIT". */
@RunWith(AndroidJUnit4::class)
class WaitTimesTest {
    private val context = InstrumentationRegistry.getInstrumentation().targetContext
    private val heard = ConcurrentHashMap<String, Long>()
    private val ended = ConcurrentHashMap<String, Long>()
    private val latches = ConcurrentHashMap<String, CountDownLatch>()
    private var count = 0

    @Test
    fun waits() {
        val ready = CountDownLatch(1)
        val tts = TextToSpeech(context, { ready.countDown() }, context.packageName)
        try {
            assertTrue(ready.await(30, TimeUnit.SECONDS))
            tts.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
                private fun end(id: String) { ended[id] = SystemClock.elapsedRealtime(); latches[id]?.countDown() }
                override fun onStart(id: String) {}
                override fun onAudioAvailable(id: String, audio: ByteArray) { if (audio.size > 2) heard.putIfAbsent(id, SystemClock.elapsedRealtime()) }
                override fun onDone(id: String) = end(id)
                override fun onStop(id: String, interrupted: Boolean) = end(id)
                @Deprecated("Deprecated in Java") override fun onError(id: String) = end(id)
            })
            val app = App.of(context)
            val rows = listOf(
                "en-F2" to mapOf("letters" to "bcdfghjklm".map { "$it" }, "words" to "Settings|Messages|Camera|Clock|Gallery|Phone|Calendar|Files|Music|Weather".split("|"),
                    "items" to (1..10).map { "Folder ${it * 7}, ${it + 2} files, double tap to open" }, "sentences" to (1..10).map { "The train number $it to the old harbour leaves from the second platform a little later than usual today." }),
                "ru-F" to mapOf("letters" to "бгджзклмнп".map { "$it" }, "words" to "Настройки|Сообщения|Камера|Часы|Галерея|Телефон|Календарь|Файлы|Музыка|Погода".split("|"),
                    "items" to (1..10).map { "Папка ${it * 7}, файлов: ${it + 2}, нажмите дважды, чтобы открыть" }, "sentences" to (1..10).map { "Поезд номер $it до старой гавани отправляется сегодня со второй платформы немного позже обычного." }),
            )
            for ((voice, kinds) in rows) {
                tts.voice = tts.voices.first { it.name == voice }
                tts.setSpeechRate(2.8f)
                say(tts, "Привет. Hello.", null); say(tts, "Ещё раз. Again.", null)
                for ((kind, texts) in kinds) {
                    app.engine.forgetSaid()
                    val new = texts.map { say(tts, it, null).first }.sorted()
                    val again = texts.map { say(tts, it, null).first }.sorted()
                    app.engine.forgetSaid()
                    val stopped = texts.mapIndexed { k, t -> say(tts, t, 20L + 15 * k).second }.sorted()
                    android.util.Log.i("TinyVocaTime", "WAIT $voice $kind: new ${new[5]} (worst ${new.last()}), again ${again[5]} (worst ${again.last()}), ended after stop ${stopped[5]} (worst ${stopped.last()})")
                }
            }
        } finally {
            tts.shutdown()
        }
    }

    /** ms to the first sound, and from the stop (`stopAfter` ms) to the end. */
    private fun say(tts: TextToSpeech, text: String, stopAfter: Long?): Pair<Long, Long> {
        val id = "w${count++}"
        latches[id] = CountDownLatch(1)
        val asked = SystemClock.elapsedRealtime()
        tts.speak(text, TextToSpeech.QUEUE_FLUSH, Bundle(), id)
        var stop = asked
        if (stopAfter != null) { Thread.sleep(stopAfter); stop = SystemClock.elapsedRealtime(); tts.stop() }
        assertTrue("$text did not end", latches[id]!!.await(20, TimeUnit.SECONDS))
        return ((heard[id] ?: ended[id]!!) - asked) to (ended[id]!! - stop)
    }
}
