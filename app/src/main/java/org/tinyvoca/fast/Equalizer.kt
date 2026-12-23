package org.tinyvoca.fast

import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.pow
import kotlin.math.sin
import kotlin.math.sqrt

/**
 * A five-band equalizer for the voice, applied to the finished audio of every piece (so it works for
 * the system TTS too, whose audio is played by the app that asked for it). Bands: a low shelf, three
 * peaking filters and a high shelf (RBJ Audio EQ Cookbook biquads).
 */
object Equalizer {
    /** Centre frequencies of the bands, Hz. */
    val BANDS = floatArrayOf(120f, 400f, 1200f, 3500f, 8000f)
    const val MAX_DB = 12

    enum class Preset(val id: String, val label: Int, val gains: IntArray) {
        CLARITY("clarity", R.string.eq_clarity, intArrayOf(-3, -1, 1, 4, 3)),
        WARM("warm", R.string.eq_warm, intArrayOf(4, 2, 0, -1, -3)),
        BASS("bass", R.string.eq_bass, intArrayOf(6, 3, 0, 0, 0)),
        TREBLE("treble", R.string.eq_treble, intArrayOf(0, 0, 0, 3, 6)),
        SMALL_SPEAKER("speaker", R.string.eq_small_speaker, intArrayOf(-6, -2, 2, 3, 1)),
        HEADPHONES("headphones", R.string.eq_headphones, intArrayOf(2, 0, -1, 1, 2)),
        CUSTOM("custom", R.string.eq_custom, intArrayOf(0, 0, 0, 0, 0));

        companion object {
            fun of(id: String?) = entries.firstOrNull { it.id == id } ?: CLARITY
        }
    }

    fun gains(s: SettingsState): IntArray =
        Equalizer.Preset.of(s.eqPreset).let { if (it == Preset.CUSTOM) parseGains(s.eqGains) else it.gains }

    fun parseGains(text: String): IntArray {
        val parts = text.split(',').mapNotNull { it.trim().toIntOrNull() }
        return IntArray(BANDS.size) { (parts.getOrNull(it) ?: 0).coerceIn(-MAX_DB, MAX_DB) }
    }

    /** Filter `wave` (mono, [sampleRate]) in place with the band gains in dB; flat bands cost nothing. */
    fun apply(wave: FloatArray, gainsDb: IntArray, sampleRate: Int) {
        Chain(gainsDb, sampleRate).process(wave)
    }

    /** The filters of one sound that comes in parts: each part goes on where the one before ended. */
    class Chain(gainsDb: IntArray, sampleRate: Int) {
        private val filters = gainsDb.withIndex().filter { it.value != 0 }.map { (i, gain) ->
            val kind = when (i) { 0 -> Kind.LOW_SHELF; BANDS.size - 1 -> Kind.HIGH_SHELF; else -> Kind.PEAK }
            Biquad(kind, BANDS[i], gain.toFloat(), sampleRate)
        }

        fun process(wave: FloatArray) = filters.forEach { it.process(wave) }
    }

    private enum class Kind { LOW_SHELF, PEAK, HIGH_SHELF }

    private class Biquad(kind: Kind, frequency: Float, gainDb: Float, sampleRate: Int) {
        private val b0: Double; private val b1: Double; private val b2: Double
        private val a1: Double; private val a2: Double

        init {
            val a = 10.0.pow(gainDb / 40.0)
            val w = 2 * PI * frequency.coerceAtMost(sampleRate * 0.45f) / sampleRate
            val cw = cos(w); val sw = sin(w)
            val q = if (kind == Kind.PEAK) 1.0 else 0.707
            val alpha = sw / (2 * q)
            val r: DoubleArray = when (kind) {
                Kind.PEAK -> doubleArrayOf(1 + alpha * a, -2 * cw, 1 - alpha * a, 1 + alpha / a, -2 * cw, 1 - alpha / a)
                Kind.LOW_SHELF -> {
                    val s = 2 * sqrt(a) * alpha
                    doubleArrayOf(a * ((a + 1) - (a - 1) * cw + s), 2 * a * ((a - 1) - (a + 1) * cw), a * ((a + 1) - (a - 1) * cw - s),
                        (a + 1) + (a - 1) * cw + s, -2 * ((a - 1) + (a + 1) * cw), (a + 1) + (a - 1) * cw - s)
                }
                Kind.HIGH_SHELF -> {
                    val s = 2 * sqrt(a) * alpha
                    doubleArrayOf(a * ((a + 1) + (a - 1) * cw + s), -2 * a * ((a - 1) + (a + 1) * cw), a * ((a + 1) + (a - 1) * cw - s),
                        (a + 1) - (a - 1) * cw + s, 2 * ((a - 1) - (a + 1) * cw), (a + 1) - (a - 1) * cw - s)
                }
            }
            val a0 = r[3]
            b0 = r[0] / a0; b1 = r[1] / a0; b2 = r[2] / a0; a1 = r[4] / a0; a2 = r[5] / a0
        }

        private var x1 = 0.0; private var x2 = 0.0; private var y1 = 0.0; private var y2 = 0.0

        fun process(x: FloatArray) {
            for (i in x.indices) {
                val v = x[i].toDouble()
                val y = b0 * v + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
                x2 = x1; x1 = v; y2 = y1; y1 = y
                x[i] = y.toFloat()
            }
        }
    }
}
