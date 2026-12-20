package org.tinyvoca.fast

import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.max
import kotlin.math.roundToInt

/**
 * WSOLA, as in the Linda add-on: play a wave `speed` times faster at the same pitch. Whole stretches
 * of the voice are kept and others dropped; every joint is a Hann-window crossfade between two pieces
 * whose waveforms were lined up first, so no joint clicks.
 */
object Wsola {
    fun stretch(wave: FloatArray, speed: Float, windowMs: Float = 40f, toleranceMs: Float = 10f): FloatArray {
        if (speed <= 1f || wave.size < 16) return wave
        val rate = Engine.SAMPLE_RATE
        val n = (rate * windowMs / 1000).toInt()
        val h = n / 2
        val t = (rate * toleranceMs / 1000).toInt()
        val step = (h * speed).roundToInt()
        val window = FloatArray(n) { (0.5 - 0.5 * cos(2 * PI * it / (n - 1))).toFloat() }
        val x = FloatArray(n + wave.size + n + t + step)
        wave.copyInto(x, n)
        val out = FloatArray((x.size / speed).toInt() + 2 * n)
        var pos = 0
        var written = 0
        var natural = -1  // where the piece that would have followed the last one starts
        while (pos + n + t <= x.size && written + n <= out.size) {
            var best = pos
            if (natural >= 0) {
                val low = max(0, pos - t)
                val high = minOf(pos + t, x.size - n)
                var bestScore = Float.NEGATIVE_INFINITY
                for (c in low..high) {
                    var score = 0f
                    for (k in 0 until n) score += x[c + k] * x[natural + k]
                    if (score > bestScore) { bestScore = score; best = c }
                }
            }
            for (k in 0 until n) out[written + k] += x[best + k] * window[k]
            natural = if (best + h + n <= x.size) best + h else -1
            pos += step
            written += h
        }
        val start = (n / speed).toInt()
        val length = (wave.size / speed).toInt()
        return out.copyOfRange(start, minOf(out.size, start + length))
    }
}
