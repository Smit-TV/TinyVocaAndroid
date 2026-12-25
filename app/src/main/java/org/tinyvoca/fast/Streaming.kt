package org.tinyvoca.fast

import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.ceil
import kotlin.math.max
import kotlin.math.min
import kotlin.math.sin

/**
 * Voices whose sound is made in parts. Their model.onnx plans the whole piece (a row of numbers for each frame: sounds,
 * pitch, phase) and [DECODER] turns any stretch of frames into sound, so that a long sentence is heard as soon as its
 * first third of a second is ready.
 */
object Streaming {
    const val DECODER = "decoder.onnx"
    const val HOP = 256              // samples in a frame
    const val CONTEXT = 24           // frames the decoder is given on both sides of those that are kept
    private const val FADE = Engine.SAMPLE_RATE * 8 / 1000  // samples [Fader] keeps back
    const val AFTER = 12             // frames made after the last sound: more than [Engine.trim] keeps
    private const val FIRST = 40     // frames in the first part, at least; the next ones are longer and longer
    private const val SECOND = 80
    private const val LARGEST = 160
    private const val EARLY = 3      // frames kept before the first word
    private const val SHORT = 140    // a second and a half
    private const val SONIC = 740    // samples Sonic keeps back until it is given more

    /**
     * Frames of the first part. Android plays nothing until its buffer is full: `wanted` samples, counted after the sound
     * was sped up `stretch` times. A first part that gives less would only have the listener wait for the second one too.
     * `mark` is as in [quiet].
     */
    fun first(wanted: Int, stretch: Float, mark: Int): Int {
        val fast = stretch > 1.01f
        val samples = (wanted + FADE) * (if (fast) stretch else 1f) + if (fast) SONIC else 0
        return max(FIRST, mark + EARLY + ceil(samples / HOP).toInt())
    }

    /**
     * Frames to leave out at the start. The first `mark` frames are the model's mark of the beginning: nothing is said in
     * them, but voices that learned from recordings with some noise (the Kazakh ones) make noise there, too loud for
     * [Trimmer], and the first word would be waited for up to 0.2 s longer.
     */
    fun quiet(mark: Int) = max(0, mark - EARLY)

    /**
     * Where the parts of `frames` end, the first of them after `first` frames. A word or two are one part: little is waited for,
     * [Engine.level] needs all of it, and the 8-bit decoder is a little more exact when it is not cut.
     */
    fun plan(frames: Int, first: Int = FIRST): List<Int> {
        if (frames < SHORT) return listOf(frames)
        val ends = ArrayList<Int>()
        var size = first
        var end = size
        while (end + CONTEXT + FIRST / 2 < frames) {
            ends += end
            size = if (ends.size == 1) max(SECOND, first) else min(2 * size, max(LARGEST, first))
            end += size
        }
        ends += frames
        return ends
    }

    /** `sound` with silence after it, up to the end of a frame, and at least as long as [Engine.VOCOS] takes. */
    fun wholeFrames(sound: FloatArray): FloatArray = sound.copyOf(max(4, (sound.size + HOP - 1) / HOP) * HOP)

    /** Joins the parts: the first samples of each are blended with what the part before made of the same moment. */
    class Joiner {
        private var tail: FloatArray? = null

        /** `sound` is made from the frames from `left`; those from `from` to `to` are kept. */
        fun add(sound: FloatArray, left: Int, from: Int, to: Int): FloatArray {
            val start = (from - left) * HOP
            val end = min(sound.size, (to - left) * HOP)
            val out = sound.copyOfRange(start, end)
            tail?.let { for (i in 0 until min(it.size, out.size)) out[i] = out[i] * RISE[i] + it[i] * (1 - RISE[i]) }
            tail = sound.copyOfRange(end, min(sound.size, end + HOP))
            return out
        }

        private companion object {
            val RISE = FloatArray(HOP) { val s = sin(PI / 2 * (it + 0.5) / HOP); (s * s).toFloat() }
        }
    }

    /** [Engine.trim] for a sound that comes in parts: silence is held back until it is known whether more follows. */
    class Trimmer(keepLead: Float, keepTail: Float = 0.08f, private val threshold: Float = 0.004f) {
        private val lead = (keepLead * Engine.SAMPLE_RATE).toInt()
        private val tail = (keepTail * Engine.SAMPLE_RATE).toInt()
        private var held = FloatArray(0)
        private var started = false
        private var loud = 0  // the last loud sample, counted from the first of `held`

        fun add(part: FloatArray): FloatArray {
            var all = held + part
            if (!started) {
                val first = all.indices.firstOrNull { abs(all[it]) > threshold }
                if (first == null) {
                    held = all.copyOfRange(max(0, all.size - lead), all.size)
                    return FloatArray(0)
                }
                started = true
                all = all.copyOfRange(max(0, first - lead), all.size)
            }
            for (i in all.indices.reversed()) if (abs(all[i]) > threshold) { loud = i; break }
            val end = (loud + tail).coerceIn(0, all.size)
            held = all.copyOfRange(end, all.size)
            loud -= end
            return all.copyOfRange(0, end)
        }
    }

    /** [Engine.fade] for a sound that comes in parts: the last milliseconds are held back. */
    class Fader {
        private val rise = Engine.SAMPLE_RATE * 4 / 1000
        private val fall = FADE
        private var held = FloatArray(0)
        private var done = 0

        fun add(part: FloatArray, last: Boolean): FloatArray {
            for (i in part.indices) { if (done + i >= rise) break; part[i] *= (done + i).toFloat() / rise }
            done += part.size
            val all = held + part
            if (last) {
                val n = min(all.size, fall)
                for (i in 0 until n) all[all.size - n + i] *= 1f - i.toFloat() / max(1, n - 1)
                return all
            }
            val end = max(0, all.size - fall)
            held = all.copyOfRange(end, all.size)
            return all.copyOfRange(0, end)
        }
    }

    /**
     * Keeps a sound that comes in parts below full scale, which the equalizer can take it over. [Engine.toPcm] makes a whole
     * piece quieter for its loudest sample; done to each part by itself, the loudness would jump where they meet.
     */
    class Limiter {
        private val ramp = Engine.SAMPLE_RATE * 5 / 1000
        private var gain = 1f

        fun process(part: FloatArray) {
            var peak = 0f
            for (x in part) peak = max(peak, abs(x))
            val next = if (peak * gain > MOST) MOST / peak else gain  // never louder again within the piece
            for (i in part.indices) {
                val g = if (i < ramp) gain + (next - gain) * (i + 1) / ramp else next
                part[i] = (part[i] * g).coerceIn(-MOST, MOST)
            }
            gain = if (part.size < ramp) gain + (next - gain) * part.size / ramp else next
        }

        private companion object { const val MOST = 0.99f }
    }

    /**
     * Speech made louder than the model made it: `volume` times, with the moments that would pass full scale turned down.
     * It turns down over 5 ms before such a moment and comes back over some 100 ms after it, so that nothing crackles.
     */
    class Amplifier(private val volume: Float) {
        private var held = 1f
        private var begun = false

        fun process(part: FloatArray) {
            val blocks = (part.size + BLOCK - 1) / BLOCK
            val need = FloatArray(blocks) { b ->
                var peak = 0f
                for (i in b * BLOCK until minOf(part.size, (b + 1) * BLOCK)) peak = max(peak, abs(part[i]))
                if (peak * volume > MOST) MOST / (peak * volume) else 1f
            }
            if (!begun && blocks > 0) { held = need[0]; begun = true }
            for (b in 0 until blocks) {
                val most = if (b + 1 < blocks) minOf(need[b], need[b + 1]) else need[b]
                val next = minOf(most, held + (1f - held) * BACK)
                for (i in b * BLOCK until minOf(part.size, (b + 1) * BLOCK)) {
                    val g = held + (next - held) * (i - b * BLOCK + 1) / BLOCK
                    part[i] = (part[i] * volume * g).coerceIn(-MOST, MOST)
                }
                held = next
            }
        }

        private companion object {
            const val MOST = 0.99f
            const val BACK = 0.05f
            const val BLOCK = Engine.SAMPLE_RATE * 5 / 1000
        }
    }

    /**
     * The sound of short phrases said lately: a screen reader says "button" all day long. Only in memory, the oldest given
     * up first; `most` is its size in bytes.
     */
    class Said(private val most: Int = 6_000_000, private val longest: Int = 200_000) {
        private val sounds = LinkedHashMap<String, ByteArray>(64, 0.75f, true)
        private var size = 0

        @Synchronized operator fun get(key: String): ByteArray? = sounds[key]

        @Synchronized operator fun set(key: String, sound: ByteArray) {
            if (sound.isEmpty() || sound.size > longest) return
            size += sound.size - (sounds.put(key, sound)?.size ?: 0)
            val oldest = sounds.entries.iterator()
            while (size > most) { size -= oldest.next().value.size; oldest.remove() }
        }

        /** Forget what the voice `packageId` said, or everything. Keys begin with the package. */
        @Synchronized fun forget(packageId: String? = null) {
            val all = sounds.entries.iterator()
            while (all.hasNext()) all.next().let { if (packageId == null || it.key.startsWith("$packageId|")) { size -= it.value.size; all.remove() } }
        }
    }
}
