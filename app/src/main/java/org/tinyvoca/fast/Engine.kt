package org.tinyvoca.fast

import ai.onnxruntime.OnnxTensor
import ai.onnxruntime.OrtEnvironment
import ai.onnxruntime.OrtSession
import android.content.Context
import java.io.File
import java.nio.FloatBuffer
import java.nio.LongBuffer
import kotlin.math.abs
import kotlin.math.ln
import kotlin.math.max
import kotlin.math.min

/**
 * Speech: the front end (Python) turns text into model inputs, the tiny-voca ONNX model turns them
 * into 24 kHz audio. As in the Linda add-on, every piece is trimmed of silence, its ends are faded
 * so nothing clicks, and fast speech is sped up on the finished audio by the chosen [Speedup] method.
 */
class Engine(private val context: Context, private val store: VoiceStore) {
    private val env = Ort.env
    private val sessions = LinkedHashMap<String, OrtSession>(4, 0.75f, true)
    private val inputs = HashMap<String, Set<String>>()

    class Options(
        val rate: Float = 1f,       // 1 = normal
        val pitch: Float = 1f,      // 1 = the voice's own
        val volume: Float = 1f,
        val whole: Boolean = false, // read the text in as few pieces as the model allows
        val characterMode: Boolean = false,
        val firstPiece: Boolean = true,
        val speedMethod: Speedup.Method = Speedup.Method.DEFAULT,
    )

    /** Processors that could not run a package (the session is then made for the CPU): "package|processor". */
    private val failed = HashSet<String>()

    private fun processor(): Processor = Processor.of(App.of(context).settings.current.processor)

    /** The session of package `p` on the chosen [Processor] (sessions are kept per package and processor). */
    @Synchronized
    private fun session(p: VoicePackage, processor: Processor = processor()): OrtSession {
        val use = if ("${p.id}|${processor.id}" in failed) Processor.CPU else processor
        val key = "${p.id}|${use.id}"
        sessions[key]?.let { return it }
        // Models are 20-50 MB each; keep the last three used.
        while (sessions.size >= 3) {
            val oldest = sessions.keys.first()
            sessions.remove(oldest)?.close()
            inputs.remove(oldest)
        }
        val path = File(store.dir(p.id), "model.onnx").path
        val s = try {
            env.createSession(path, options(use))
        } catch (e: Exception) {
            if (use == Processor.CPU) throw e
            android.util.Log.w("TinyVocaFast", "${p.id} cannot run on ${use.id}; using the CPU", e)
            failed += "${p.id}|${use.id}"
            return session(p, Processor.CPU)
        }
        sessions[key] = s
        inputs[key] = s.inputNames
        return s
    }

    private fun options(processor: Processor) = OrtSession.SessionOptions().apply {
        val threads = min(4, Runtime.getRuntime().availableProcessors()).coerceAtLeast(1)
        setInterOpNumThreads(1)
        setOptimizationLevel(OrtSession.SessionOptions.OptLevel.ALL_OPT)
        when (processor) {
            Processor.CPU -> setIntraOpNumThreads(threads)
            // XNNPACK runs its own thread pool; ORT's then only runs what XNNPACK does not take.
            Processor.XNNPACK -> { setIntraOpNumThreads(1); addXnnpack(mapOf("intra_op_num_threads" to threads.toString())) }
            // NNAPI hands the parts of the graph the phone's NPU/DSP/GPU driver supports to it; the rest stays on the
            // CPU (CPU_DISABLED: not on NNAPI's own slow reference CPU). It is tried once per package.
            Processor.NPU -> {
                setIntraOpNumThreads(threads)
                addNnapi(java.util.EnumSet.of(ai.onnxruntime.providers.NNAPIFlags.USE_FP16,
                    ai.onnxruntime.providers.NNAPIFlags.CPU_DISABLED))
            }
        }
    }

    @Synchronized
    fun close(packageId: String) {
        for (key in sessions.keys.filter { it.substringBefore('|') == packageId }) {
            sessions.remove(key)?.close()
            inputs.remove(key)
        }
    }

    @Synchronized
    fun closeAll() {
        sessions.values.forEach { it.close() }
        sessions.clear()
        inputs.clear()
    }

    private fun configOf(p: VoicePackage): String? =
        File(store.dir(p.id), "model.json").takeIf { it.exists() }?.path

    private fun kindOf(p: VoicePackage): String = p.frontend ?: "en"

    /** Load the model and its front end ahead of the first phrase. */
    fun preload(speaker: Speaker) {
        val p = store.catalog.packages[speaker.packageId] ?: return
        if (!store.isInstalled(p.id)) return
        runCatching {
            session(p)
            Py.load(context, kindOf(p), configOf(p))
            warmUp(p, speaker)
        }
    }

    /** Packages that have read one phrase in this process (key: package and processor). */
    private val warm = java.util.Collections.synchronizedSet(HashSet<String>())

    /**
     * Read one short phrase and throw the sound away: the first call of a front end (imports, its
     * dictionary, the extra pronunciation dictionary) and the first run of a model cost several hundred
     * milliseconds, which would otherwise be heard as a delay before the first phrase.
     */
    private fun warmUp(p: VoicePackage, speaker: Speaker) {
        if (!warm.add("${p.id}|${processor().id}")) return
        val t0 = System.nanoTime()
        val kind = kindOf(p)
        if (kind == "en" || kind == "ru") {
            val current = App.of(context).settings.current
            Dictionaries.apply(context, current)
            Py.setAbbreviations(context, current.expandAbbreviations)
        }
        val text = GetSampleText.SAMPLES[p.language]?.substringBefore(' ')?.trimEnd(',', '.', '!', '?') ?: "Hello"
        val units = Py.encode(context, kind, configOf(p), "$text.", p.language, false, false)
        units.firstOrNull()?.let { (ids, stress) -> run(p, ids, stress, speaker.index, 1f, 0f) }
        if (BuildConfig.DEBUG) android.util.Log.d("TinyVocaTime", "warm-up ${p.id} \"$text\" ${(System.nanoTime() - t0) / 1_000_000}ms")
    }

    /**
     * Speak `text`; `onAudio` gets 16-bit mono PCM at [SAMPLE_RATE] for every piece as soon as it is
     * ready, and returns false to stop.
     */
    fun speak(text: String, speaker: Speaker, o: Options, cancelled: () -> Boolean, onAudio: (ByteArray) -> Boolean): Boolean {
        val p = store.catalog.packages[speaker.packageId] ?: return true
        val kind = kindOf(p)
        val vanya = kind == "vanya"
        if (kind == "en" || kind == "ru") {
            val current = App.of(context).settings.current
            Dictionaries.apply(context, current)
            Py.setAbbreviations(context, current.expandAbbreviations)
        }
        val t0 = System.nanoTime()
        val units = Py.encode(context, kind, configOf(p), text, p.language, o.whole, o.characterMode)
        if (BuildConfig.DEBUG) android.util.Log.d("TinyVocaTime", "frontend ${(System.nanoTime() - t0) / 1_000_000}ms units=${units.size} chars=${text.length}")
        val total = o.rate.coerceIn(0.25f, 6f) * if (vanya) 1.2f else 1f
        val (modelSpeed, stretch) = Speedup.split(o.speedMethod, total)
        var pitch = ln(o.pitch.coerceIn(0.5f, 2f)) + if (vanya) -3 * SEMITONE else 0f
        pitch = pitch.coerceIn(-0.6f, 0.6f)
        var first = o.firstPiece
        val settings = App.of(context).settings.current
        val eq = if (settings.eqEnabled) Equalizer.gains(settings).takeIf { g -> g.any { it != 0 } } else null
        for ((ids, stress) in units) {
            if (cancelled()) return false
            val t1 = System.nanoTime()
            var wave = run(p, ids, stress, speaker.index, modelSpeed, pitch)
            val t2 = System.nanoTime()
            wave = trim(wave, keepLead = if (first) 0f else 0.03f)
            if (stretch > 1.01f) wave = Speedup.apply(o.speedMethod, wave, stretch)
            if (eq != null) Equalizer.apply(wave, eq, SAMPLE_RATE)
            fade(wave)
            if (BuildConfig.DEBUG) android.util.Log.d("TinyVocaTime", "model ${(t2 - t1) / 1_000_000}ms tokens=${ids.size} " +
                "post ${(System.nanoTime() - t2) / 1_000_000}ms audio=${wave.size * 1000 / SAMPLE_RATE}ms stretch=${"%.2f".format(stretch)}")
            first = false
            if (wave.isNotEmpty() && !onAudio(toPcm(wave, o.volume))) return false
        }
        return true
    }

    private fun run(p: VoicePackage, ids: LongArray, stress: LongArray, voice: Int, speed: Float, pitch: Float): FloatArray {
        val processor = processor()
        if (processor == Processor.CPU) return runOn(p, Processor.CPU, ids, stress, voice, speed, pitch)
        return try {
            runOn(p, processor, ids, stress, voice, speed, pitch)
        } catch (e: Exception) {
            // A driver that accepted the model may still fail on a phrase: this package goes back to the CPU.
            android.util.Log.w("TinyVocaFast", "${p.id} failed on ${processor.id}; using the CPU", e)
            synchronized(this) { failed += "${p.id}|${processor.id}" }
            runOn(p, Processor.CPU, ids, stress, voice, speed, pitch)
        }
    }

    private fun runOn(p: VoicePackage, processor: Processor, ids: LongArray, stress: LongArray, voice: Int, speed: Float,
                      pitch: Float): FloatArray {
        val s = session(p, processor)
        val names = s.inputNames
        val n = ids.size.toLong()
        val feed = LinkedHashMap<String, OnnxTensor>()
        try {
            feed["tokens"] = OnnxTensor.createTensor(env, LongBuffer.wrap(ids), longArrayOf(1, n))
            feed["stress"] = OnnxTensor.createTensor(env, LongBuffer.wrap(stress), longArrayOf(1, n))
            feed["voice"] = OnnxTensor.createTensor(env, LongBuffer.wrap(longArrayOf(voice.toLong())), longArrayOf(1))
            feed["speed"] = OnnxTensor.createTensor(env, FloatBuffer.wrap(floatArrayOf(speed)), longArrayOf(1))
            if ("pitch_offset" in names) {
                // Tiny Vanya draws the spectrogram before pitch_shift reaches its vocoder: a per-token offset moves the whole voice.
                feed["pitch_offset"] = OnnxTensor.createTensor(env, FloatBuffer.wrap(FloatArray(ids.size) { pitch }), longArrayOf(1, n))
                feed["pitch_shift"] = OnnxTensor.createTensor(env, FloatBuffer.wrap(floatArrayOf(0f)), longArrayOf(1))
            } else {
                feed["pitch_shift"] = OnnxTensor.createTensor(env, FloatBuffer.wrap(floatArrayOf(pitch)), longArrayOf(1))
            }
            feed["pitch_range"] = OnnxTensor.createTensor(env, FloatBuffer.wrap(floatArrayOf(1f)), longArrayOf(1))
            s.run(feed.filterKeys { it in names }).use { result ->
                val audio = result.get(0) as OnnxTensor
                val buffer = audio.floatBuffer
                return FloatArray(buffer.remaining()).also { buffer.get(it) }
            }
        } finally {
            feed.values.forEach { it.close() }
        }
    }

    companion object {
        const val SAMPLE_RATE = 24000
        private const val SEMITONE = 0.05776f

        fun trim(wave: FloatArray, keepLead: Float, keepTail: Float = 0.08f, threshold: Float = 0.004f): FloatArray {
            var first = -1
            var last = -1
            for (i in wave.indices) if (abs(wave[i]) > threshold) { if (first < 0) first = i; last = i }
            if (first < 0) return FloatArray(0)
            val start = max(0, first - (keepLead * SAMPLE_RATE).toInt())
            val end = min(wave.size, last + (keepTail * SAMPLE_RATE).toInt())
            return wave.copyOfRange(start, end)
        }

        /** Ramp the ends: a cut that lands on a non-zero sample is heard as a click. */
        fun fade(wave: FloatArray, inMs: Float = 4f, outMs: Float = 8f) {
            val n = wave.size
            val fadeIn = min(n / 2, (SAMPLE_RATE * inMs / 1000).toInt())
            val fadeOut = min(n / 2, (SAMPLE_RATE * outMs / 1000).toInt())
            for (i in 0 until fadeIn) wave[i] *= i.toFloat() / fadeIn
            for (i in 0 until fadeOut) wave[n - fadeOut + i] *= 1f - i.toFloat() / max(1, fadeOut - 1)
        }

        fun toPcm(wave: FloatArray, volume: Float): ByteArray {
            var peak = 0f
            for (x in wave) peak = max(peak, abs(x))
            val gain = volume * if (peak > 0.99f) 0.99f / peak else 1f
            val out = ByteArray(wave.size * 2)
            for (i in wave.indices) {
                val v = (wave[i] * gain).coerceIn(-1f, 1f) * 32767f
                val s = v.toInt()
                out[2 * i] = s.toByte()
                out[2 * i + 1] = (s shr 8).toByte()
            }
            return out
        }

        fun silence(ms: Int) = ByteArray(2 * SAMPLE_RATE * ms / 1000)

    }
}
