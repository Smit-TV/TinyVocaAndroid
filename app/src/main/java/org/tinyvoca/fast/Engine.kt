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
    /** A loaded model. One that is speaking in another thread is closed only when it has finished. */
    private class Loaded(val session: OrtSession) {
        var users = 0
        var retired = false
    }
    private val sessions = LinkedHashMap<String, Loaded>(4, 0.75f, true)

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

    private fun retire(loaded: Loaded?) {
        loaded ?: return
        loaded.retired = true
        if (loaded.users == 0) loaded.session.close()
    }

    /** Run `block` with the session of package `p`, which stays open until it is done. */
    private fun <T> withSession(p: VoicePackage, processor: Processor, block: (OrtSession) -> T): T {
        val loaded = synchronized(this) { session(p, processor).also { it.users++ } }
        try {
            return block(loaded.session)
        } finally {
            synchronized(this) { if (--loaded.users == 0 && loaded.retired) loaded.session.close() }
        }
    }

    /** The session of package `p` on the chosen [Processor] (sessions are kept per package and processor). */
    @Synchronized
    private fun session(p: VoicePackage, processor: Processor = processor()): Loaded {
        val use = if ("${p.id}|${processor.id}" in failed) Processor.CPU else processor
        val key = "${p.id}|${use.id}"
        sessions[key]?.let { return it }
        // Models are 20-50 MB each; keep the last three used.
        while (sessions.size >= 3) retire(sessions.remove(sessions.keys.first()))
        val path = File(store.dir(p.id), "model.onnx").path
        val s = try {
            env.createSession(path, options(use))
        } catch (e: Exception) {
            if (use == Processor.CPU) throw e
            android.util.Log.w("TinyVocaFast", "${p.id} cannot run on ${use.id}; using the CPU", e)
            failed += "${p.id}|${use.id}"
            return session(p, Processor.CPU)
        }
        return Loaded(s).also { sessions[key] = it }
    }

    private fun options(processor: Processor) = OrtSession.SessionOptions().apply {
        // One thread, for the battery: ONNX Runtime's pool threads busy-wait between the small steps of these models
        // and after them. On one recent phone four threads took 2.5 times the processor time of one (262 against
        // 105 ms for 3.6 s of speech) and were only 30-40 ms sooner.
        setIntraOpNumThreads(1)
        setInterOpNumThreads(1)
        setOptimizationLevel(OrtSession.SessionOptions.OptLevel.ALL_OPT)
        when (processor) {
            Processor.CPU -> {}
            Processor.XNNPACK -> addXnnpack(mapOf("intra_op_num_threads" to "1"))  // its own thread pool
            // NNAPI hands the parts of the graph the phone's NPU/DSP/GPU driver supports to it; the rest stays on the
            // CPU (CPU_DISABLED: not on NNAPI's own slow reference CPU). It is tried once per package.
            Processor.NPU -> addNnapi(java.util.EnumSet.of(ai.onnxruntime.providers.NNAPIFlags.USE_FP16,
                ai.onnxruntime.providers.NNAPIFlags.CPU_DISABLED))
        }
    }

    @Synchronized
    fun close(packageId: String) {
        for (key in sessions.keys.filter { it.substringBefore('|') == packageId }) retire(sessions.remove(key))
    }

    @Synchronized
    fun closeAll() {
        sessions.values.forEach { retire(it) }
        sessions.clear()
    }

    private fun configOf(p: VoicePackage): String? =
        File(store.dir(p.id), "model.json").takeIf { it.exists() }?.path

    private fun kindOf(p: VoicePackage): String = p.frontend ?: "en"

    /** Those of `words` that the voice's front end has no sounds for. */
    fun unread(words: List<String>, speaker: Speaker): Set<String> {
        val p = store.catalog.packages[speaker.packageId] ?: return emptySet()
        return Py.unread(context, kindOf(p), configOf(p), words, p.language)
    }

    private val signs = java.util.concurrent.ConcurrentHashMap<String, Boolean>()

    /** Does the voice's front end say more for `with` ("5%") than for `without` ("5")? */
    fun reads(with: String, without: String, speaker: Speaker): Boolean {
        val p = store.catalog.packages[speaker.packageId] ?: return false
        return signs.getOrPut("${p.id}|$with") {
            fun sounds(text: String) = Py.encode(context, kindOf(p), configOf(p), text, p.language, true, false).sumOf { it.first.size - 2 }
            // a pause alone is one or two tokens
            runCatching { sounds(with) >= sounds(without) + 3 }.getOrDefault(false)
        }
    }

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
            var wave = try {
                run(p, ids, stress, speaker.index, modelSpeed, pitch)
            } catch (e: Exception) {
                // once more with the model loaded afresh, before this part of the text is given up
                android.util.Log.w("TinyVocaFast", "${p.id} failed; loading it again", e)
                close(p.id)
                run(p, ids, stress, speaker.index, modelSpeed, pitch)
            }
            val t2 = System.nanoTime()
            level(wave, p.gain)  // before the trimming, which goes by loudness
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
                      pitch: Float): FloatArray = withSession(p, processor) { s -> runWith(p, s, ids, stress, voice, speed, pitch) }

    private fun runWith(p: VoicePackage, s: OrtSession, ids: LongArray, stress: LongArray, voice: Int, speed: Float,
                        pitch: Float): FloatArray {
        val names = s.inputNames
        if ("phoneme_ids" in names) return runTonal(s, ids, stress, voice, speed, pitch)
        if ("voice_boost" in names) {
            // European Portuguese takes its noise from outside: enough for the longest speech expected, else for the longest possible.
            val usual = min(MAX_FRAMES, (16 * ids.size / speed).toInt() + 64)
            return try {
                runStandard(p, s, ids, stress, voice, speed, pitch, noise(usual))
            } catch (e: ai.onnxruntime.OrtException) {
                if (usual == MAX_FRAMES) throw e
                runStandard(p, s, ids, stress, voice, speed, pitch, noise(MAX_FRAMES))
            }
        }
        return runStandard(p, s, ids, stress, voice, speed, pitch, null)
    }

    private fun noise(frames: Int): FloatArray {
        val random = java.util.Random()
        return FloatArray(frames * HOP) { random.nextGaussian().toFloat() }
    }

    private fun longs(v: LongArray, vararg shape: Long) = OnnxTensor.createTensor(env, LongBuffer.wrap(v), shape)
    private fun floats(v: FloatArray, vararg shape: Long) = OnnxTensor.createTensor(env, FloatBuffer.wrap(v), shape)

    /**
     * datmt24's models (Vietnamese, Korean, Japanese): `packed` holds tone + 16 * place in the syllable + 256 * stress
     * mark for each token (tvf/frontends/vi/adapter.py). The stress marks of English words change their length, pitch
     * and loudness as in the project's own g2p.js (stressFeatures).
     */
    private fun runTonal(s: OrtSession, ids: LongArray, packed: LongArray, voice: Int, speed: Float, pitch: Float): FloatArray {
        val n = ids.size.toLong()
        val features = FloatArray(ids.size * 3)
        for (i in ids.indices) {
            val place = (packed[i].toInt() shr 4) and 15
            val level = packed[i].toInt() shr 8
            val row = STRESS[level]
            features[3 * i] = when {
                row != null -> max(0.3f, if (place < 3) row[place] else 1f)
                level == 4 -> 0f
                else -> 1f
            }
            features[3 * i + 1] = row?.get(3) ?: 0f
            features[3 * i + 2] = row?.get(4) ?: 0f
        }
        val feed = LinkedHashMap<String, OnnxTensor>()
        try {
            feed["phoneme_ids"] = longs(ids, 1, n)
            feed["tone_ids"] = longs(LongArray(ids.size) { packed[it] and 15 }, 1, n)
            feed["syl_pos"] = longs(LongArray(ids.size) { (packed[it] shr 4) and 15 }, 1, n)
            feed["voice_id"] = longs(longArrayOf(voice.toLong()), 1)
            feed["stress"] = floats(features, 1, n, 3)
            feed["speed"] = floats(floatArrayOf(speed), 1)
            feed["pitch_shift"] = floats(floatArrayOf(pitch), 1)
            feed["pause"] = floats(floatArrayOf(1f), 1)
            s.run(feed.filterKeys { it in s.inputNames }).use { return audioOf(it) }
        } finally {
            feed.values.forEach { it.close() }
        }
    }

    private fun audioOf(result: OrtSession.Result): FloatArray {
        val buffer = (result.get(0) as OnnxTensor).floatBuffer
        return FloatArray(buffer.remaining()).also { buffer.get(it) }
    }

    private fun runStandard(p: VoicePackage, s: OrtSession, ids: LongArray, stress: LongArray, voice: Int, speed: Float,
                            pitch: Float, noise: FloatArray?): FloatArray {
        val names = s.inputNames
        val n = ids.size.toLong()
        val feed = LinkedHashMap<String, OnnxTensor>()
        try {
            feed["tokens"] = OnnxTensor.createTensor(env, LongBuffer.wrap(ids), longArrayOf(1, n))
            feed["stress"] = OnnxTensor.createTensor(env, LongBuffer.wrap(stress), longArrayOf(1, n))
            feed["voice"] = OnnxTensor.createTensor(env, LongBuffer.wrap(longArrayOf(voice.toLong())), longArrayOf(1))
            feed["speed"] = OnnxTensor.createTensor(env, FloatBuffer.wrap(floatArrayOf(speed)), longArrayOf(1))
            if ("pitch_offset" in names && noise == null) {
                // Tiny Vanya draws the spectrogram before pitch_shift reaches its vocoder: a per-token offset moves the whole voice.
                feed["pitch_offset"] = OnnxTensor.createTensor(env, FloatBuffer.wrap(FloatArray(ids.size) { pitch }), longArrayOf(1, n))
                feed["pitch_shift"] = OnnxTensor.createTensor(env, FloatBuffer.wrap(floatArrayOf(0f)), longArrayOf(1))
            } else {
                feed["pitch_shift"] = OnnxTensor.createTensor(env, FloatBuffer.wrap(floatArrayOf(pitch)), longArrayOf(1))
            }
            if (noise != null) {
                feed["noise"] = floats(noise, 1, noise.size.toLong())
                feed["pitch_offset"] = floats(floatArrayOf(0f), 1, 1)
                feed["voice_boost"] = floats(floatArrayOf(0f), 1, 1)
            }
            feed["style"] = longs(longArrayOf(0), 1)  // German: neutral
            feed["pitch_range"] = OnnxTensor.createTensor(env, FloatBuffer.wrap(floatArrayOf(1f)), longArrayOf(1))
            s.run(feed.filterKeys { it in names }).use { result ->
                val audio = audioOf(result)
                if (p.frontend != "fork:sw") return audio
                // The Swahili model makes a click of noise in its first and last token, which are silent marks.
                val frames = (result.get(1) as OnnxTensor).longBuffer.let { b -> LongArray(b.remaining()).also { b.get(it) } }
                val from = (frames.first() * HOP).toInt().coerceIn(0, audio.size)
                return audio.copyOfRange(from, (audio.size - frames.last() * HOP).toInt().coerceIn(from, audio.size))
            }
        } finally {
            feed.values.forEach { it.close() }
        }
    }

    companion object {
        const val SAMPLE_RATE = 24000
        private const val HOP = 256          // samples in a frame of every model
        private const val MAX_FRAMES = 3000  // the longest speech a model makes at once: 32 s
        /** Stress mark: length of the first consonant, the vowel and the last consonant, then pitch and loudness. */
        private val STRESS = mapOf(1 to floatArrayOf(1.15f, 1f, 1f, 1.5f, 0.3f), 2 to floatArrayOf(0.75f, 0.45f, 0.5f, -0.8f, -0.3f),
            3 to floatArrayOf(0.65f, 0.35f, 0.35f, -0.8f, -0.6f), 5 to floatArrayOf(0.8f, 1f, 1f, -0.8f, -0.3f))
        private const val SEMITONE = 0.05776f

        private const val QUIET = 0.1f      // speech whose loud parts are below this is hard to hear beside the other voices
        private const val MAX_BOOST = 5f

        /**
         * `wave` times the package's gain; what is still too quiet to hear is raised further. Some models say a short
         * phrase many times quieter than a sentence, so that among other phrases it seems to be skipped.
         */
        fun level(wave: FloatArray, gain: Float) {
            val frame = SAMPLE_RATE / 100
            val levels = FloatArray(wave.size / frame) { f ->
                var sum = 0f
                for (i in f * frame until (f + 1) * frame) sum += wave[i] * wave[i]
                kotlin.math.sqrt(sum / frame)
            }
            levels.sort()
            val loud = gain * (levels.getOrNull(levels.size * 9 / 10) ?: 0f)
            val total = gain * if (loud > 0.0005f && loud < QUIET) min(MAX_BOOST, QUIET / loud) else 1f
            if (total != 1f) for (i in wave.indices) wave[i] *= total
        }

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
