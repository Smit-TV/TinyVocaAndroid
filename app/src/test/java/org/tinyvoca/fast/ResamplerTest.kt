package org.tinyvoca.fast

import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.sin
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class ResamplerTest {
    private fun tone(hz: Double, n: Int) = FloatArray(n) { sin(2 * PI * hz * it / 24000).toFloat() }

    @Test
    fun aToneIsHigherAndShorterAndNothingElse() {
        for (factor in listOf(0.4f, 0.8f, 1.3f, 2f)) {
            val made = Resampler.faster(tone(440.0, 24000), factor)
            assertEquals(24000 / factor, made.size.toFloat(), 1f)
            val right = tone(440.0 * factor, made.size)
            val worst = (200 until made.size - 200).maxOf { abs(made[it] - right[it]) }
            assertTrue("$factor: $worst", worst < 0.01f)
        }
    }

    /** What is too high for the new rate is not heard as something lower. */
    @Test
    fun highSoundsDoNotFold() {
        val made = Resampler.faster(tone(9000.0, 24000), 2f)
        assertTrue((200 until made.size - 200).maxOf { abs(made[it]) } < 0.01f)
    }

    @Test
    fun itselfAndNothing() {
        val wave = tone(300.0, 1000)
        assertTrue(Resampler.faster(wave, 1f) === wave)
        assertEquals(0, Resampler.faster(FloatArray(0), 1.5f).size)
    }
}
