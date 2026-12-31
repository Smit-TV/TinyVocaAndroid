package org.tinyvoca.fast

import kotlin.math.abs
import kotlin.math.sin
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/** The volume, pitch and rate of one voice. */
class VoiceSettingsTest {
    private fun tone(ms: Int, peak: Float) = FloatArray(Engine.SAMPLE_RATE * ms / 1000) { peak * sin(it * 0.05f) }
    private fun FloatArray.peak() = maxOf { abs(it) }

    @Test
    fun savedAndReadBack() {
        val own = VoiceSettings(150, 90, 125)
        assertEquals(own, VoiceSettings.of(own.toText()))
        assertEquals(VoiceSettings(), VoiceSettings.of(""))
        val one = mapOf("a" to VoiceSettings(vocos = true))
        assertEquals(listOf(true, false), listOf("a", "b").map(SettingsState(voices = one)::usesVocos))
        assertEquals(listOf(true, true), listOf("a", "b").map(SettingsState(voices = one, vocosForAll = true)::usesVocos))
        assertEquals(VoiceSettings(vocos = true), VoiceSettings.of(VoiceSettings(vocos = true).toText()))
        assertEquals(own, VoiceSettings.of("150,90,125"))  // as saved before there was Vocos
        assertEquals(VoiceSettings(150, 90, 125, true), VoiceSettings.of("150,90,125,1"))  // as saved before there was inflection
        for (n in listOf(0, 60, 200)) assertEquals(n, VoiceSettings.of(VoiceSettings(inflection = n).toText()).inflection)
        for (n in listOf(0, 1, 256, 257, 5000)) Streaming.wholeFrames(FloatArray(n)).let { assertTrue(it.size % 256 == 0 && it.size >= maxOf(n, 1024)) }
        assertEquals(VoiceSettings(200, 20, 100), VoiceSettings.of("900,1,x"))
        assertEquals(own, SettingsState(voices = mapOf("a" to own)).voice("a"))
        assertEquals(VoiceSettings(), SettingsState().voice("b"))
    }

    @Test
    fun quietSpeechGetsAsLoudAsAsked() {
        val wave = tone(300, 0.2f)
        Streaming.Amplifier(2f).process(wave)
        assertEquals(0.4f, wave.peak(), 0.001f)
    }

    /** One loud moment is held back; the speech around it is as loud as asked, and nothing jumps. */
    @Test
    fun onlyLoudMomentsAreHeldBack() {
        val loud = 14400 until 15600
        val whole = FloatArray(30000) { (if (it in loud) 0.9f else 0.3f) * sin(it * 0.05f) }
        val out = whole.copyOf().also { Streaming.Amplifier(2f).process(it) }
        assertTrue(out.peak() <= 0.99f)
        assertEquals(0.6f, out.copyOfRange(0, 12000).peak(), 0.01f)
        assertEquals(0.6f, out.copyOfRange(out.size - 4800, out.size).peak(), 0.02f)
        for (i in 1 until out.size) if (i != loud.first && i != loud.last + 1) assertTrue("$i", abs(out[i] - out[i - 1]) < 0.12f)
        // made in parts, it is as good
        val amplifier = Streaming.Amplifier(2f)
        val parts = listOf(whole.copyOfRange(0, 7000), whole.copyOfRange(7000, whole.size)).onEach { amplifier.process(it) }
        assertEquals(0.6f, parts[1].copyOfRange(0, 4800).peak(), 0.01f)
    }

    @Test
    fun volumeOneChangesNothing() {
        val wave = tone(300, 0.7f)
        assertArrayEquals(wave, wave.copyOf().also { Streaming.Amplifier(1f).process(it) }, 1e-6f)
        assertArrayEquals(Engine.toPcm(wave, 0.5f), Engine.sound(wave.copyOf(), 0.5f, 1f))
    }
}
