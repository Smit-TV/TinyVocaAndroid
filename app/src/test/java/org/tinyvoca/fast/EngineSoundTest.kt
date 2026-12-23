package org.tinyvoca.fast

import kotlin.math.abs
import kotlin.math.sin
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/** Speech that is too quiet to hear is skipped speech. */
class EngineSoundTest {
    private fun tone(ms: Int, peak: Float) = FloatArray(Engine.SAMPLE_RATE * ms / 1000) { peak * sin(it * 0.05f) }
    private fun FloatArray.peak() = maxOf { abs(it) }

    @Test
    fun quietSpeechIsRaised() {
        val wave = tone(600, 0.03f)
        Engine.level(wave, 1f)
        assertTrue("${wave.peak()}", wave.peak() in 0.14f..0.2f)
        val word = tone(300, 0.012f)   // a short word of the Kazakh voices
        Engine.level(word, 4.5f)
        assertTrue("${word.peak()}", word.peak() > 0.12f)
        assertTrue(Engine.trim(word, 0f).size > Engine.SAMPLE_RATE / 4)
    }

    /** "six", "clicks": a short vowel among pauses and soft consonants was raised to twice the loudness of other words. */
    @Test
    fun shortVowelsAreNotRaised() {
        val soft = tone(150, 0.02f)
        val word = soft + tone(60, 0.35f) + FloatArray(Engine.SAMPLE_RATE / 10) + soft + soft
        Engine.level(word, 1f)
        assertEquals(0.35f, word.peak(), 0.01f)
    }

    @Test
    fun ordinarySpeechAndSilenceStayAsTheyAre() {
        val wave = tone(600, 0.6f)
        Engine.level(wave, 1f)
        assertEquals(0.6f, wave.peak(), 0.01f)
        val silence = tone(600, 0.0002f)
        Engine.level(silence, 1f)
        assertTrue(silence.peak() < 0.001f)
        Engine.level(FloatArray(0), 1f)
        Engine.level(FloatArray(10), 1f)
    }
}
