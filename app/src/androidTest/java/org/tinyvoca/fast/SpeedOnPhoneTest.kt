package org.tinyvoca.fast

import android.os.SystemClock
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import org.junit.Test
import org.junit.runner.RunWith

/** How long a voice takes to load, and phrases to be heard the first and the second time. The numbers are in the log: "SPEED". */
@RunWith(AndroidJUnit4::class)
class SpeedOnPhoneTest {
    private val app = App.of(InstrumentationRegistry.getInstrumentation().targetContext)
    private fun log(s: String) = android.util.Log.i("TinyVocaTime", "SPEED $s")
    private inline fun ms(block: () -> Unit): Long { val t = SystemClock.elapsedRealtimeNanos(); block(); return (SystemClock.elapsedRealtimeNanos() - t) / 100_000 }

    @Test
    fun times() {
        val phrases = mapOf(
            "en-tinyvoca" to listOf("Settings", "Double tap to activate", "Messages, 3 new notifications", "Install, button, 25% off"),
            "ru-tinyvoca" to listOf("Настройки", "Нажмите дважды, чтобы открыть", "Сообщения, 3 новых уведомления"),
        )
        for ((id, texts) in phrases) {
            if (!app.store.isInstalled(id)) app.store.install(id, { _, _ -> }, { false })
            val p = app.catalog.packages.getValue(id)
            val voice = p.speakers.first()
            // tenths of a millisecond
            log("$id python ${ms { Py.api(app) }} frontend ${ms { Py.load(app, p.frontend!!, java.io.File(app.store.dir(id), "model.json").path) }}")
            log("$id preload cold ${ms { app.engine.preload(voice) }}")
            log("$id warmUp ${ms { app.speech.warmUp(voice) }}")
            for (text in texts) {
                fun first(): Long {
                    var heard = 0L
                    val t = SystemClock.elapsedRealtimeNanos()
                    app.engine.begin()
                    app.speech.speak(text, voice, 1f, 1f, 1f, { false }) { if (heard == 0L) heard = (SystemClock.elapsedRealtimeNanos() - t) / 100_000; true }
                    return heard
                }
                val new = (1..9).map { app.engine.forgetSaid(); first() }.sorted()
                val work = app.engine.lastWork
                val again = (1..9).map { first() }.sorted()
                // from memory: the same sound to the last bit, though the model draws its breath noise anew each time
                fun sound() = java.io.ByteArrayOutputStream().also { o -> app.speech.speak(text, voice, 1f, 1f, 1f, { false }) { o.write(it); true } }.toByteArray()
                org.junit.Assert.assertTrue(sound().size > 4000)
                org.junit.Assert.assertArrayEquals(sound(), sound())
                log("$id \"$text\" new ${new[4]} again ${again[4]} | $work")
            }
        }
    }
}
