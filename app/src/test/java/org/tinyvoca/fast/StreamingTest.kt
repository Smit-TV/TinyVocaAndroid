package org.tinyvoca.fast

import kotlin.math.sin
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/** A piece whose sound is made in parts must sound as if it was made at once. */
class StreamingTest {
    private val rate = Engine.SAMPLE_RATE
    private fun tone(n: Int, peak: Float = 0.5f) = FloatArray(n) { peak * sin(it * 0.05f) }
    private fun parts(wave: FloatArray, sizes: List<Int>): List<FloatArray> {
        var at = 0
        return sizes.map { n -> wave.copyOfRange(at, minOf(wave.size, at + n)).also { at = minOf(wave.size, at + n) } } + wave.copyOfRange(at, wave.size)
    }
    private fun List<FloatArray>.joined() = fold(FloatArray(0)) { a, b -> a + b }

    /** quiet, speech, a pause in speech, speech, quiet */
    private val phrase = FloatArray(3000) + tone(9000) + FloatArray(7000) { 0.001f } + tone(5000) + FloatArray(6000)
    private val cuts = listOf(listOf(1000, 1000, 20000), listOf(10240, 5000, 5000), listOf(13000, 4000, 9000), listOf(29500), listOf(24100, 50, 50), listOf(2990, 20))

    @Test
    fun planCoversEveryFrame() {
        for (first in listOf(40, 59, 97, 200)) for (frames in 1..3000) {
            val ends = Streaming.plan(frames, first)
            assertEquals(frames, ends.last())
            assertTrue(ends.zipWithNext().all { (a, b) -> b - a >= 20 })
            assertTrue(ends.size == 1 || ends[0] == first)
        }
        assertEquals(1, Streaming.plan(139).size)
        assertEquals(listOf(40, 140), Streaming.plan(140))
        assertTrue(Streaming.plan(400).size > 2)
    }

    @Test
    fun joinedPartsAreTheWhole() {
        val frames = 700
        val whole = tone(frames * Streaming.HOP)
        val joiner = Streaming.Joiner()
        var from = 0
        val out = Streaming.plan(frames).map { to ->
            val left = maxOf(0, from - Streaming.CONTEXT)
            val made = whole.copyOfRange(left * Streaming.HOP, minOf(frames, to + Streaming.CONTEXT) * Streaming.HOP)
            joiner.add(made, left, from, to).also { from = to }
        }.joined()
        assertArrayEquals(whole, out, 1e-5f)
    }

    @Test
    fun trimmedInPartsAsAtOnce() {
        for (lead in listOf(0f, 0.03f)) for (cut in cuts) {
            val trimmer = Streaming.Trimmer(lead)
            assertArrayEquals("$lead $cut", Engine.trim(phrase, lead), parts(phrase, cut).map { trimmer.add(it) }.joined(), 0f)
        }
        val silent = Streaming.Trimmer(0.03f)
        assertEquals(0, parts(FloatArray(9000), listOf(4000, 100)).map { silent.add(it) }.joined().size)
    }

    @Test
    fun fadedInPartsAsAtOnce() {
        for (cut in cuts) {
            val whole = tone(30000).also { Engine.fade(it) }
            val all = parts(tone(30000), cut)
            val fader = Streaming.Fader()
            assertArrayEquals("$cut", whole, all.mapIndexed { i, p -> fader.add(p, i == all.lastIndex) }.joined(), 1e-6f)
        }
    }

    @Test
    fun equalizedInPartsAsAtOnce() {
        val gains = IntArray(Equalizer.BANDS.size) { it - 2 }
        for (cut in cuts) {
            val whole = tone(30000).also { Equalizer.apply(it, gains, rate) }
            val chain = Equalizer.Chain(gains, rate)
            assertArrayEquals("$cut", whole, parts(tone(30000), cut).onEach { chain.process(it) }.joined(), 0f)
        }
    }

    @Test
    fun theFirstPartFillsAndroidsBuffer() {
        assertEquals(40, Streaming.first(4096, 1f, 9))
        for (mark in listOf(0, 3, 9, 21)) for (stretch in listOf(1f, 1.5f, 2.7f, 5f)) {
            // what is left of it without the quiet start, Sonic's share and the fade
            val samples = (Streaming.first(4096, stretch, mark) - mark - 3) * Streaming.HOP - if (stretch > 1f) 740 else 0
            assertTrue("$mark $stretch", samples / stretch - 192 >= 4096)
        }
    }

    @Test
    fun whatWasSaidIsKeptWithinBounds() {
        val said = Streaming.Said(most = 100, longest = 60)
        said["a|1"] = ByteArray(50); said["a|2"] = ByteArray(40); said["b|3"] = ByteArray(61)
        assertEquals(null, said["b|3"])
        assertEquals(50, said["a|1"]!!.size)  // used last: "2" goes first
        said["b|4"] = ByteArray(30)
        assertEquals(null, said["a|2"])
        said["b|4"] = ByteArray(50)
        assertTrue(said["a|1"] != null && said["b|4"]!!.size == 50)
        said.forget("a")
        assertTrue(said["a|1"] == null && said["b|4"] != null)
        said.forget()
        assertEquals(null, said["b|4"])
    }

    @Test
    fun loudPartsMeetWithoutAJump() {
        val loud = FloatArray(21000) { (0.8f + 1.1f * minOf(1f, it / 9000f)) * sin(it * 0.05f) }
        val limiter = Streaming.Limiter()
        val out = listOf(4000, 4000, 4000, 100, 8900).let { parts(loud, it) }.onEach { limiter.process(it) }.joined()
        assertEquals(loud.size, out.size)
        assertTrue(out.all { kotlin.math.abs(it) <= 0.99f })
        for (join in listOf(4000, 8000, 12000, 12100)) assertTrue(kotlin.math.abs(out[join] - out[join - 1]) < 0.12f)
        val quiet = tone(5000)
        assertArrayEquals(quiet, quiet.copyOf().also { Streaming.Limiter().process(it) }, 0f)
    }
}
