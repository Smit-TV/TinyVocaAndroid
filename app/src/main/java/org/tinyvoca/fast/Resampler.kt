package org.tinyvoca.fast

import kotlin.math.PI
import kotlin.math.ceil
import kotlin.math.cos
import kotlin.math.floor
import kotlin.math.min
import kotlin.math.sin

/** Sound played faster or slower, as a tape: its pitch changes with it. */
object Resampler {
    private const val PHASES = 1024
    private const val CROSSINGS = 10  // of the filter's wave on each side; more is finer and slower

    private class Filter(val factor: Float) {
        private val cutoff = min(1.0, 1.0 / factor) * 0.95  // what is too high for the new rate is left out
        val half = ceil(CROSSINGS / cutoff).toInt()
        val rows = Array(PHASES + 1) { phase ->
            val row = DoubleArray(2 * half) { i ->
                val x = i - half + 1 - phase / PHASES.toDouble()
                val window = if (kotlin.math.abs(x) >= half) 0.0 else 0.5 + 0.5 * cos(PI * x / half)
                val a = PI * cutoff * x
                window * if (x == 0.0) 1.0 else sin(a) / a
            }
            val sum = row.sum()
            FloatArray(row.size) { (row[it] / sum).toFloat() }
        }
    }

    @Volatile private var last: Filter? = null

    /** `wave` as it sounds `factor` times as fast. */
    fun faster(wave: FloatArray, factor: Float): FloatArray {
        if (factor == 1f || wave.isEmpty()) return wave
        val filter = last?.takeIf { it.factor == factor } ?: Filter(factor).also { last = it }
        val half = filter.half
        return FloatArray((wave.size / factor.toDouble()).toInt()) { i ->
            val at = i * factor.toDouble()
            val from = floor(at).toInt()
            val row = filter.rows[((at - from) * PHASES + 0.5).toInt()]
            var sum = 0f
            for (k in row.indices) {
                val j = from - half + 1 + k
                if (j >= 0 && j < wave.size) sum += wave[j] * row[k]
            }
            sum
        }
    }
}
