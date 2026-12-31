package org.tinyvoca.fast

import ai.onnxruntime.OnnxTensor
import ai.onnxruntime.OrtEnvironment
import ai.onnxruntime.OrtSession
import android.content.Context
import java.io.File
import java.nio.FloatBuffer
import java.nio.LongBuffer
import kotlin.math.abs
import kotlin.math.exp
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
        @Volatile var used = android.os.SystemClock.elapsedRealtime()
    }
    private val sessions = LinkedHashMap<String, Loaded>(4, 0.75f, true)

    class Options(
        val rate: Float = 1f,       // 1 = normal
        val pitch: Float = 1f,      // 1 = the voice's own
        val volume: Float = 1f,
        val inflection: Float = 1f, // how much the pitch moves: 0 = hardly, 1 = as the voice does by itself, 2 = twice as much
        val whole: Boolean = false, // read the text in as few pieces as the model allows
        val characterMode: Boolean = false,
        val firstPiece: Boolean = true,
        val speedMethod: Speedup.Method = Speedup.Method.DEFAULT,
        val vocos: Boolean = false, // make the finished sound smoother with [VOCOS], where it is installed
    )

    /** Where the time before the last sound went, for the log of slow phrases. */
    @Volatile var lastWork = ""
        private set

    /** The package that reads now or read last: with automatic language switching not always the one asked for */
    @Volatile var lastPackage = ""
        private set
    @Volatile private var begun = 0L
    @Volatile private var firstReady = ""

    /** A phrase begins: what passes before [speak] is counted as the work of the text rules. */
    fun begin() { begun = System.nanoTime() }

    /** Processors that could not run a package (the session is then made for the CPU): "package|processor". */
    private val failed = HashSet<String>()

    private fun processor(): Processor = Processor.of(App.of(context).settings.current.processor)

    private fun retire(loaded: Loaded?) {
        loaded ?: return
        loaded.retired = true
        if (loaded.users == 0) loaded.session.close()
    }

    /** Run `block` with the session of package `p`, which stays open until it is done. */
    private fun <T> withSession(p: VoicePackage, processor: Processor, file: String = MODEL, block: (OrtSession) -> T): T {
        val loaded = session(modelOf(p), processor, use = true, file = file)
        try {
            return block(loaded.session)
        } finally {
            synchronized(this) { if (--loaded.users == 0 && loaded.retired) loaded.session.close() }
        }
    }

    /** Held while a model is loaded or unloaded, before the lock of the engine itself: a loaded voice speaks meanwhile. */
    private val loading = Any()

    /**
     * The session of package `p` on the chosen [Processor] (sessions are kept per package and processor).
     * With `use` it is counted as in use, and stays open until the caller gives it back.
     */
    private fun session(p: VoicePackage, processor: Processor = processor(), use: Boolean = false, file: String = MODEL): Loaded {
        fun ready(): Loaded? = synchronized(this) { sessions[key(p, processor) + part(file)]?.also {
            it.used = android.os.SystemClock.elapsedRealtime()
            if (use) it.users++
        } }
        ready()?.let { return it }
        synchronized(loading) {
            ready()?.let { return it }
            val on = if (hasFailed(p, processor)) Processor.CPU else processor
            // Models are 12-50 MB each; keep the last six used: three voices, as many as [TtsService] preloads, when all of
            // them are made in parts and have two. The four parts of a [chained] voice are small and count as two.
            synchronized(this) { while (weight(sessions.keys) + (if (chained(p)) 1 else 2) > 12) retire(sessions.remove(sessions.keys.first())) }
            val path = File(store.dir(p.id), file).path
            val start = android.os.SystemClock.elapsedRealtime()
            val s = try {
                if (on == Processor.CPU) open(p, File(path)) else env.createSession(path, options(on, p.threads))
            } catch (e: Exception) {
                if (on == Processor.CPU) throw e
                Logs.problem("${p.id} cannot run on ${on.id}; using the CPU", e, message = true)
                synchronized(this) { failed += "${p.id}|${on.id}" }
                return session(p, Processor.CPU, use, file)
            }
            Logs.info("Loaded ${p.id}${part(file)} on ${on.id} in ${android.os.SystemClock.elapsedRealtime() - start} ms")
            return synchronized(this) { Loaded(s).also { if (use) it.users++; sessions["${p.id}|${on.id}" + part(file)] = it } }
        }
    }

    /**
     * Where the ready copies of a package's models are kept. Android empties this place when the app or the system is
     * updated: a copy is only for the ONNX Runtime and the processor that made it.
     */
    private fun copies(packageId: String) = File(context.codeCacheDir, "models/$packageId")

    /**
     * The model for the CPU. ONNX Runtime works out each time how to run a model fast, which is most of the time it takes
     * to load; the first time, what it worked out is kept beside the model, and the next load starts from that.
     */
    private fun open(p: VoicePackage, model: File): OrtSession {
        val id = p.id
        val copy = File(copies(id), "${model.name}-${model.length()}-${model.lastModified()}")
        if (copy.isFile) runCatching {
            return options(Processor.CPU, p.threads).use { it.addConfigEntry("session.load_model_format", "ORT"); env.createSession(copy.path, it) }
        }.onFailure { Logs.problem("The ready copy of $id is of no use; making it again", it, message = true) }
        val part = File(copy.path + ".part")
        try {
            copy.parentFile!!.mkdirs()
            copy.parentFile!!.listFiles { f -> f.name.startsWith(model.name) }?.forEach { it.delete() }
            if (copy.parentFile!!.usableSpace > SPARE + 2 * model.length()) return options(Processor.CPU, p.threads).use {
                it.addConfigEntry("session.save_model_format", "ORT")
                it.setOptimizedModelFilePath(part.path)
                env.createSession(model.path, it).also {
                    java.io.RandomAccessFile(part, "rw").use { f -> f.fd.sync() }  // whole, or not there at all
                    part.renameTo(copy)
                }
            }
        } catch (e: Exception) {
            part.delete()
            Logs.problem("No ready copy of $id could be made", e, message = true)
        }
        return options(Processor.CPU, p.threads).use { env.createSession(model.path, it) }
    }

    /** The package whose model speaks for `p`: `p` itself, but for the languages that share one. */
    private fun modelOf(p: VoicePackage): VoicePackage = p.model?.let { store.catalog.packages[it] } ?: p

    private fun part(file: String) = if (file == MODEL) "" else "|$file"

    /** Is the sound of this voice made in parts? See [Streaming]. */
    private fun streams(p: VoicePackage) = !chained(p) && p.files.any { it.dest == Streaming.DECODER }

    /** Is its sound made by a second model, out of all that the first one gave? */
    private fun vocodes(p: VoicePackage) = p.files.any { it.dest == VOCODER }

    /** Is its sound made by the four models of [CHAIN], one after the other? */
    private fun chained(p: VoicePackage) = p.chained

    /** What these sessions count, in halves of a model. */
    private fun weight(keys: Collection<String>) = keys.sumOf { key ->
        (if (store.catalog.packages[key.substringBefore('|')]?.let(::chained) == true) 1 else 2).toInt()
    }

    /** The package that makes the sound of `p` smoother. Null: it is not there, or the voice (an HD one) has it inside. */
    private fun vocosFor(p: VoicePackage): VoicePackage? =
        store.catalog.packages[VOCOS]?.takeIf { p.takesVocos && store.isInstalled(VOCOS) }

    private fun hasFailed(p: VoicePackage, processor: Processor) = synchronized(this) { "${p.id}|${processor.id}" in failed }

    private fun key(p: VoicePackage, processor: Processor) = "${p.id}|${(if (hasFailed(p, processor)) Processor.CPU else processor).id}"

    private fun options(processor: Processor, threads: Int = 1) = OrtSession.SessionOptions().apply {
        // One thread, for the battery: ONNX Runtime's pool threads busy-wait between the small steps of these models
        // and after them. On one recent phone four threads took 2.5 times the processor time of one (262 against
        // 105 ms for 3.6 s of speech) and were only 30-40 ms sooner.
        setIntraOpNumThreads(threads)  // the large Kurdish model takes four: with one it is hardly faster than its speech
        setInterOpNumThreads(1)
        setOptimizationLevel(OrtSession.SessionOptions.OptLevel.ALL_OPT)
        when (processor) {
            Processor.CPU -> {}
            Processor.XNNPACK -> addXnnpack(mapOf("intra_op_num_threads" to threads.toString()))  // its own thread pool
            // NNAPI hands the parts of the graph the phone's NPU/DSP/GPU driver supports to it; the rest stays on the
            // CPU (CPU_DISABLED: not on NNAPI's own slow reference CPU). It is tried once per package.
            Processor.NPU -> addNnapi(java.util.EnumSet.of(ai.onnxruntime.providers.NNAPIFlags.USE_FP16,
                ai.onnxruntime.providers.NNAPIFlags.CPU_DISABLED))
        }
    }

    /** Android starts to play when its buffer is full: the size it gives a text-to-speech engine, in samples. */
    private val wanted by lazy {
        val least = android.media.AudioTrack.getMinBufferSize(SAMPLE_RATE, android.media.AudioFormat.CHANNEL_OUT_MONO,
            android.media.AudioFormat.ENCODING_PCM_16BIT)
        max(8192, least) / 2
    }

    private val said = Streaming.Said()

    /** For the tests: make the next phrase anew. */
    internal fun forgetSaid() = said.forget()

    fun close(packageId: String) = synchronized(loading) {
        said.forget(packageId)
        synchronized(this) {
            for (key in sessions.keys.filter { it.substringBefore('|') == packageId }) retire(sessions.remove(key))
        }
        copies(packageId).deleteRecursively()
    }

    fun closeAll() = synchronized(loading) {
        said.forget()
        synchronized(this) {
            sessions.values.forEach { retire(it) }
            sessions.clear()
        }
        copies("").deleteRecursively()
    }

    /**
     * The phone is short of memory: forget the sound of phrases said before and what else can be made again, and close the
     * models not used for `idle` ms. The voice that spoke last stays loaded, so that the next phrase does not wait.
     */
    fun freeMemory(idle: Long = IDLE) {
        said.forget()
        signs.clear()
        Py.forgetRead()
        val last = store.catalog.packages[lastPackage.ifEmpty { firstReady }]
        last?.let { TextRules.forgetOthers(it.language) }
        val settings = App.of(context).settings.current
        val keep = last?.let { p -> setOfNotNull(p.id, modelOf(p).id, VOCOS.takeIf { p.speakers.any { settings.usesVocos(it.id) } }) } ?: emptySet()
        val now = android.os.SystemClock.elapsedRealtime()
        val closed = synchronized(loading) {
            synchronized(this) {
                sessions.entries.filter { (key, loaded) -> key.substringBefore('|') !in keep && loaded.users == 0 && now - loaded.used > idle }
                    .map { it.key }.onEach { retire(sessions.remove(it)) }
            }
        }
        val ids = closed.map { it.substringBefore('|') }.toSet()
        synchronized(warm) { warm.removeAll { key -> store.catalog.packages[key.substringBefore('|')]?.let { modelOf(it).id in ids } == true } }
        val sandbox = JsFrontEnd.closeUnused(idle)
        Logs.info("Memory is low: cached phrases forgotten, ${closed.size} unused models closed${if (sandbox) ", the JavaScript sandbox too" else ""}")
    }

    /** For the tests: the packages whose models are loaded. */
    internal fun loadedPackages(): Set<String> = synchronized(this) { sessions.keys.map { it.substringBefore('|') }.toSet() }

    private fun configOf(p: VoicePackage): String? =
        File(store.dir(p.id), "model.json").takeIf { it.exists() }?.path

    private fun kindOf(p: VoicePackage): String = p.frontend ?: "en"

    /** Those of `words` that the voice's front end has no sounds for. */
    fun unread(words: List<String>, speaker: Speaker): Set<String> {
        val p = store.catalog.packages[speaker.packageId] ?: return emptySet()
        App.of(context).let { it.dictionaries.apply(it.settings.current) }  // a dictionary can have a spelling for them
        return Py.unread(context, kindOf(p), configOf(p), words, p.language)
    }

    /**
     * `text` with its formulas in the words of the voice's language (tvf/formulas.py, tvf/math_words.py). Before anything else is done to the text: signs named by
     * the symbols setting ("caret") would no longer make a formula, and the "!" of "5! = 120" would end a sentence.
     */
    fun formulas(text: String, speaker: Speaker): String {
        val p = store.catalog.packages[speaker.packageId] ?: return text
        if (!App.of(context).settings.current.mathReading || text.all { it.isLetter() && it !in '\u0370'..'\u03ff' && it !in "\u00b5\u2126" || it in " .,'’?" }) return text
        return runCatching { Py.formulas(context, text, p.language) }.getOrDefault(text)
    }

    private val signs = java.util.concurrent.ConcurrentHashMap<String, Boolean>()

    /** Does the voice's front end say more for `with` ("5%") than for `without` ("5")? */
    fun reads(with: String, without: String, speaker: Speaker): Boolean {
        val p = store.catalog.packages[speaker.packageId] ?: return false
        return signs.getOrPut("${p.id}|$with|${App.of(context).settings.current.mathReading}") {
            fun sounds(text: String) = Py.encode(context, kindOf(p), configOf(p), text, p.language, true, false).sumOf { it.first.size - 2 }
            // a pause alone is one or two tokens
            runCatching { sounds(with) >= sounds(without) + 3 }.getOrDefault(false)
        }
    }

    /** Load the model and its front end ahead of the first phrase. */
    fun preload(speaker: Speaker) {
        val p = store.catalog.packages[speaker.packageId] ?: return
        if (!store.isInstalled(p.id)) return
        if (firstReady.isEmpty()) firstReady = p.id
        runCatching {
            session(modelOf(p))
            if (streams(p)) session(p, file = Streaming.DECODER)
            if (chained(p)) CHAIN.forEach { session(p, file = it) } else if (vocodes(p)) session(p, file = VOCODER)
            Py.load(context, kindOf(p), configOf(p))
            warmUp(p, speaker)
            if (App.of(context).settings.current.usesVocos(speaker.id)) vocosFor(p)?.let {
                session(it)
                if (warm.add("${it.id}|${processor().id}")) improve(it, FloatArray(40 * HOP), 0, 40, 1f, null)
            }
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
        Py.setFormulas(context, App.of(context).settings.current.mathReading)
        val current = App.of(context).settings.current
        App.of(context).dictionaries.apply(current)
        if (p.language == "en" || kind == "ru") Py.setAbbreviations(context, current.expandAbbreviations)
        val text = GetSampleText.SAMPLES[p.language]?.substringBefore(' ')?.trimEnd(',', '.', '!', '?') ?: "Hello"
        val units = Py.encode(context, kind, configOf(p), "$text.", p.language, false, false)
        units.firstOrNull()?.let { (ids, stress) ->
            val made = run(p, ids, stress, speaker.index, 1f, 0f, 1f, null)
            if (streams(p)) decode(p, made, 0, made.size / ROW, null)
        }
        if (BuildConfig.DEBUG) android.util.Log.d("TinyVocaTime", "warm-up ${p.id} \"$text\" ${(System.nanoTime() - t0) / 1_000_000}ms")
    }

    /**
     * Speak `text`; `onAudio` gets 16-bit mono PCM at [SAMPLE_RATE] for every piece as soon as it is
     * ready, and returns false to stop. `onMore` gets what goes on without a pause: the later parts of a piece that is
     * made in parts.
     */
    fun speak(text: String, speaker: Speaker, o: Options, cancelled: () -> Boolean, interrupt: Interrupt? = null,
              onMore: ((ByteArray) -> Boolean)? = null, onAudio: (ByteArray) -> Boolean): Boolean = try {
        speakUnits(text, speaker, o, cancelled, interrupt?.let { Stopper(it, cancelled) }, onMore ?: onAudio, onAudio)
    } catch (e: Stopped) {
        false
    } catch (e: Py.Stopped) {
        false
    }

    private fun speakUnits(text: String, speaker: Speaker, o: Options, cancelled: () -> Boolean, stopper: Stopper?,
                           onMore: (ByteArray) -> Boolean, onAudio: (ByteArray) -> Boolean): Boolean {
        val p = store.catalog.packages[speaker.packageId] ?: return true
        lastPackage = p.id
        val kind = kindOf(p)
        val vanya = kind == "vanya"
        Py.setFormulas(context, App.of(context).settings.current.mathReading)
        val current = App.of(context).settings.current
        App.of(context).dictionaries.apply(current)
        if (p.language == "en" || kind == "ru") Py.setAbbreviations(context, current.expandAbbreviations)
        val t0 = System.nanoTime()
        val rules = if (begun == 0L) 0 else (t0 - begun) / 1_000_000
        begun = 0L
        val units = Py.encode(context, kind, configOf(p), text, p.language, o.whole, o.characterMode,
            stopper?.let { PyOrt.Stop(it.interrupt, it.cancelled) })
        if (BuildConfig.DEBUG) android.util.Log.d("TinyVocaTime", "frontend ${(System.nanoTime() - t0) / 1_000_000}ms units=${units.size} chars=${text.length}")
        val front = (System.nanoTime() - t0) / 1_000_000
        val total = o.rate.coerceIn(0.1f, 6f) * if (vanya) 1.2f else 1f
        var pitch = ln(o.pitch.coerceIn(0.2f, 2f)) + if (vanya) -3 * SEMITONE else p.pitch
        pitch = pitch.coerceIn(-1.6f, 0.6f)
        val inflection = o.inflection.coerceIn(0f, 2f)
        var first = o.firstPiece
        val settings = App.of(context).settings.current
        val eq = if (settings.eqEnabled) Equalizer.gains(settings).takeIf { g -> g.any { it != 0 } } else null
        for ((ids, stress) in units) {
            if (cancelled()) return false
            val t1 = System.nanoTime()
            val (modelSpeed, stretch) = Speedup.split(o.speedMethod, total, ids.size)
            // Everything the sound depends on, but for the breath noise that most models draw anew each time: any of it will do.
            val vocos = if (o.vocos) vocosFor(p) else null
            val key = "${p.id}|${vocos != null}|${processor().id}|${speaker.index}|$modelSpeed|$stretch|${o.speedMethod.id}|$pitch|$inflection|" +
                "${o.volume}|$first|${eq?.joinToString()}|${ids.joinToString()}|${stress.joinToString()}"
            said[key]?.let { pcm ->
                lastWork = "rules $rules, text $front ms, said before"
                if (BuildConfig.DEBUG) android.util.Log.d("TinyVocaTime", lastWork)
                first = false
                if (!onAudio(pcm)) return false
                continue
            }
            val mark = intArrayOf(0)
            var wave = try {
                run(p, ids, stress, speaker.index, modelSpeed, pitch, inflection, stopper, mark)
            } catch (e: Exception) {
                // once more with the model loaded afresh, before this part of the text is given up
                Logs.problem("${p.id} failed; loading it again", e, message = true)
                close(modelOf(p).id)
                run(p, ids, stress, speaker.index, modelSpeed, pitch, inflection, stopper, mark)
            }
            if (cancelled()) return false
            if (streams(p) || vocos != null) {
                val source = if (vocos != null) Streaming.wholeFrames(wave) else wave
                if (vocos != null) mark[0] = (source.indices.firstOrNull { abs(source[it] * speaker.gain) > 0.004f } ?: 0) / HOP
                val total = source.size / if (vocos != null) HOP else ROW
                val make = { from: Int, to: Int ->
                    if (vocos != null) improve(vocos, source, from, to, speaker.gain, stopper) else decode(p, source, from, to, stopper)
                }
                val ends = if (Speedup.streams(o.speedMethod, stretch)) Streaming.plan(total, Streaming.first(wanted, stretch, mark[0])) else listOf(total)
                if (ends.size > 1) {
                    var heard = false
                    val all = java.io.ByteArrayOutputStream()
                    val went = speakParts(speaker.gain, vocos != null, total, make, ends, Streaming.quiet(mark[0]), o, stretch, if (first) 0f else 0.03f, eq, cancelled, stopper) { pcm ->
                        all.write(pcm)
                        if (heard) onMore(pcm) else {
                            heard = true
                            lastWork = "rules $rules, text $front, model and first part ${(System.nanoTime() - t1) / 1_000_000} ms, ${ids.size} tokens"
                            if (BuildConfig.DEBUG) android.util.Log.d("TinyVocaTime", "$lastWork, ${ends.size} parts")
                            onAudio(pcm)
                        }
                    }
                    if (!went) return false
                    said[key] = all.toByteArray()
                    if (heard) first = false
                    continue
                }
                wave = make(0, total).let { it.copyOfRange(min(it.size, Streaming.quiet(mark[0]) * HOP), it.size) }
                if (cancelled()) return false
            }
            val t2 = System.nanoTime()
            level(wave, speaker.gain)  // before the trimming, which goes by loudness
            wave = trim(wave, keepLead = if (first) 0f else 0.03f)
            if (stretch != 1f) wave = Speedup.apply(o.speedMethod, wave, stretch)
            if (eq != null) Equalizer.apply(wave, eq, SAMPLE_RATE)
            fade(wave)
            if (BuildConfig.DEBUG) android.util.Log.d("TinyVocaTime", "model ${(t2 - t1) / 1_000_000}ms tokens=${ids.size} " +
                "post ${(System.nanoTime() - t2) / 1_000_000}ms audio=${wave.size * 1000 / SAMPLE_RATE}ms stretch=${"%.2f".format(stretch)}")
            first = false
            lastWork = "rules $rules, text $front, model ${(t2 - t1) / 1_000_000}, sound ${(System.nanoTime() - t2) / 1_000_000} ms, ${ids.size} tokens"
            val pcm = sound(wave, o.volume, speaker.gain, evenly = vocos != null)
            said[key] = pcm
            if (wave.isNotEmpty() && !onAudio(pcm)) return false
        }
        return true
    }

    /** Make and play the sound of `total` frames part by part; the same steps as for a whole piece, each going on over the joins. */
    private fun speakParts(gain: Float, evenly: Boolean, total: Int, make: (Int, Int) -> FloatArray, ends: List<Int>, quiet: Int, o: Options, stretch: Float, keepLead: Float, eq: IntArray?,
                           cancelled: () -> Boolean, stopper: Stopper?, onAudio: (ByteArray) -> Boolean): Boolean {
        val joiner = Streaming.Joiner()
        val trimmer = Streaming.Trimmer(keepLead)
        val fader = Streaming.Fader()
        val filters = eq?.let { Equalizer.Chain(it, SAMPLE_RATE) }
        val limiter = Streaming.Limiter()
        val amplifier = if (evenly || o.volume * gain > 1f) Streaming.Amplifier(o.volume) else null
        Speedup.Stream(stretch).use { speedup ->
            var from = 0
            for (to in ends) {
                if (cancelled()) return false
                val left = max(0, from - Streaming.CONTEXT)
                var wave = joiner.add(make(left, min(total, to + Streaming.CONTEXT)), left, from, to)
                if (from == 0) wave = wave.copyOfRange(min(wave.size, quiet * HOP), wave.size)
                if (gain != 1f) for (i in wave.indices) wave[i] *= gain
                wave = speedup.push(trimmer.add(wave), to == total)
                filters?.process(wave)
                wave = fader.add(wave, to == total)
                if (cancelled()) return false
                if (amplifier != null) amplifier.process(wave) else limiter.process(wave)
                if (wave.isNotEmpty() && !onAudio(toPcm(wave, if (amplifier != null) 1f else o.volume))) return false
                from = to
            }
        }
        return true
    }

    /** The frames of `sound` from `from` to `to`, made anew by Vocos, which is used to sound of the usual loudness. */
    private fun improve(vocos: VoicePackage, sound: FloatArray, from: Int, to: Int, gain: Float, stopper: Stopper?): FloatArray {
        val part = FloatArray((to - from) * HOP) { sound[from * HOP + it] * gain }
        return try {
            second(vocos, MODEL) { s -> floats(part, 1, part.size.toLong()).use { x -> runModel(s, mapOf("sound" to x), stopper).use { audioOf(it) } } }
        } catch (e: ai.onnxruntime.OrtException) {
            if (stopper?.cancelled?.invoke() == true) throw e
            Logs.problem("Vocos failed; the voice is heard without it", e, message = true)
            part
        }.also { for (i in it.indices) it[i] /= gain }
    }

    /** The sound of the frames from `from` to `to`. */
    private fun decode(p: VoicePackage, frames: FloatArray, from: Int, to: Int, stopper: Stopper?): FloatArray =
        second(p, Streaming.DECODER) { s ->
            val feed = LinkedHashMap<String, OnnxTensor>()
            try {
                feed["frames"] = floats(frames.copyOfRange(from * ROW, to * ROW), 1, (to - from).toLong(), ROW.toLong())
                feed["start"] = longs(longArrayOf(from.toLong()), 1)
                runModel(s, feed, stopper).use { audioOf(it) }
            } finally {
                feed.values.forEach { it.close() }
            }
        }

    /** Run a model that goes on with what another one gave. */
    private fun <T> second(p: VoicePackage, file: String, block: (OrtSession) -> T): T {
        fun on(processor: Processor) = withSession(p, processor, file, block)
        val processor = processor()
        if (processor == Processor.CPU) return on(processor)
        return try {
            on(processor)
        } catch (e: Exception) {
            Logs.problem("${p.id} failed on ${processor.id}; using the CPU", e, message = true)
            synchronized(this) { failed += "${modelOf(p).id}|${processor.id}" }
            on(Processor.CPU)
        }
    }

    private fun run(p: VoicePackage, ids: LongArray, stress: LongArray, voice: Int, speed: Float, pitch: Float, inflection: Float, stopper: Stopper?, mark: IntArray? = null): FloatArray {
        val processor = processor()
        if (processor == Processor.CPU) return runOn(p, Processor.CPU, ids, stress, voice, speed, pitch, inflection, stopper, mark)
        return try {
            runOn(p, processor, ids, stress, voice, speed, pitch, inflection, stopper, mark)
        } catch (e: Exception) {
            // A driver that accepted the model may still fail on a phrase: this package goes back to the CPU.
            Logs.problem("${p.id} failed on ${processor.id}; using the CPU", e, message = true)
            synchronized(this) { failed += "${modelOf(p).id}|${processor.id}" }
            runOn(p, Processor.CPU, ids, stress, voice, speed, pitch, inflection, stopper, mark)
        }
    }

    private fun runOn(p: VoicePackage, processor: Processor, ids: LongArray, stress: LongArray, voice: Int, speed: Float,
                      pitch: Float, inflection: Float, stopper: Stopper?, mark: IntArray?): FloatArray = withSession(p, processor) { s -> runWith(p, s, ids, stress, voice, speed, pitch, inflection, stopper, mark) }

    private fun runWith(p: VoicePackage, s: OrtSession, ids: LongArray, stress: LongArray, voice: Int, speed: Float,
                        pitch: Float, inflection: Float, stopper: Stopper?, mark: IntArray?): FloatArray {
        val names = s.inputNames
        if ("phoneme_ids" in names) return runTonal(s, ids, stress, voice, speed, pitch, stopper)
        if ("input_lengths" in names) return runVits(p, s, ids, voice, speed, pitch, stopper)
        if ("voice_boost" in names) {
            // European Portuguese takes its noise from outside: enough for the longest speech expected, else for the longest possible.
            val usual = min(MAX_FRAMES, (16 * ids.size / speed).toInt() + 64)
            return try {
                runStandard(p, s, ids, stress, voice, speed, pitch, inflection, noise(usual), stopper)
            } catch (e: ai.onnxruntime.OrtException) {
                if (usual == MAX_FRAMES) throw e
                runStandard(p, s, ids, stress, voice, speed, pitch, inflection, noise(MAX_FRAMES), stopper)
            }
        }
        return runStandard(p, s, ids, stress, voice, speed, pitch, inflection, null, stopper, mark)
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
    private fun runTonal(s: OrtSession, ids: LongArray, packed: LongArray, voice: Int, speed: Float, pitch: Float, stopper: Stopper?): FloatArray {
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
            feed["pitch_shift"] = floats(floatArrayOf(pitch / SEMITONE), 1)  // these count in semitones
            feed["pause"] = floats(floatArrayOf(1f), 1)
            runModel(s, feed.filterKeys { it in s.inputNames }, stopper).use { return audioOf(it) }
        } finally {
            feed.values.forEach { it.close() }
        }
    }

    /** Piper and Coqui VITS models (Kurdish). They have no input for the pitch: made slower or faster, and played that much faster or slower. */
    private fun runVits(p: VoicePackage, s: OrtSession, ids: LongArray, voice: Int, speed: Float, pitch: Float, stopper: Stopper?): FloatArray {
        val factor = if (abs(pitch) > 0.005f) exp(pitch) else 1f
        val (wished, slower) = if (factor == 1f) speed to 1f else Speedup.split(Speedup.Method.MODEL, speed / factor, ids.size)
        val own = min(wished, 1f)  // it rounds the length of each sound up: faster, it would not keep the speed; Sonic does
        val stretch = slower * wished / own
        val feed = LinkedHashMap<String, OnnxTensor>()
        val made = try {
            feed["input"] = longs(ids, 1, ids.size.toLong())
            feed["input_lengths"] = longs(longArrayOf(ids.size.toLong()), 1)
            feed["scales"] = floats(floatArrayOf(0.52f, 1 / own, 0.3f), 3)  // how much of the sound and of its length is left to chance: with the usual 0.6 a phrase differs by 10% from time to time
            feed["sid"] = longs(longArrayOf(voice.toLong()), 1)
            runModel(s, feed.filterKeys { it in s.inputNames }, stopper).use { audioOf(it) }
        } finally {
            feed.values.forEach { it.close() }
        }
        return Speedup.apply(Speedup.Method.SONIC, Resampler.faster(made, factor * p.rate / SAMPLE_RATE), stretch)
    }

    /** A phrase that was stopped while the model worked on it. Not an Exception: it is no failure to recover from. */
    private class Stopped : Throwable()

    /** Sessions that still hold the memory of a long text. */
    private val untidy = java.util.Collections.newSetFromMap(java.util.WeakHashMap<OrtSession, Boolean>()).let { java.util.Collections.synchronizedSet(it) }

    private class Stopper(val interrupt: Interrupt, val cancelled: () -> Boolean)

    /**
     * Run the model; a stop ends it at once. A long sentence takes the model a second or more, and the next phrase
     * would wait for all of it.
     */
    private fun runModel(s: OrtSession, feed: Map<String, OnnxTensor>, stopper: Stopper?): OrtSession.Result {
        // The memory a long text took is given back; else it stays with the model, some hundred megabytes of it, and a
        // phone short of memory then moves the app out to storage or ends it, which is heard as a delay.
        val big = ((feed["tokens"] ?: feed["phoneme_ids"] ?: feed["input"] ?: feed["input_ids"])?.info?.shape?.get(1) ?: 0) > BIG
        val tidy = untidy.remove(s) || big
        fun OrtSession.RunOptions.tidy() = also { if (tidy) it.addRunConfigEntry("memory.enable_memory_arena_shrinkage", "cpu:0") }
        if (stopper == null) return OrtSession.RunOptions().use { s.run(feed, it.tidy()) }
        while (true) {
            OrtSession.RunOptions().use { options ->
                options.tidy()
                val run = stopper.interrupt.begin { options.setTerminate(true) }
                try {
                    if (stopper.cancelled()) throw Stopped()
                    return s.run(feed, options)
                } catch (e: ai.onnxruntime.OrtException) {
                    if (!run.interrupted) throw e
                    if (tidy) untidy += s  // a run that was ended gives nothing back: the next one does
                    if (stopper.cancelled()) throw Stopped()
                    // the stop was meant for the phrase before this one: once more
                } finally {
                    stopper.interrupt.end(run)
                }
            }
        }
    }

    /**
     * The Sakhiya voices: four models, of which each takes by name what it needs from the input and from all before it.
     * The stress marks say too what is made and cut away (frontends/ne/adapter.py).
     */
    private fun runChain(p: VoicePackage, s: OrtSession, ids: LongArray, stress: LongArray, voice: Int, speed: Float,
                         pitch: Float, inflection: Float, stopper: Stopper?): FloatArray {
        val n = ids.size.toLong()
        val feed = LinkedHashMap<String, OnnxTensor>()
        val results = ArrayList<OrtSession.Result>()
        try {
            feed["tokens"] = longs(ids, 1, n)
            feed["stress"] = longs(LongArray(stress.size) { stress[it] and 3 }, 1, n)
            feed["marks"] = longs(LongArray(stress.size) { stress[it] shr 2 }, 1, n)
            feed["voice"] = longs(longArrayOf(voice.toLong()), 1)
            feed["speed"] = floats(floatArrayOf(speed), 1)
            feed["pitch_shift"] = floats(floatArrayOf(pitch), 1)
            feed["pitch_range"] = floats(floatArrayOf(inflection))  // one number, without a dimension
            val made = HashMap<String, OnnxTensor>(feed)
            fun step(model: OrtSession): OrtSession.Result {
                val result = runModel(model, made.filterKeys { it in model.inputNames }, stopper)
                results += result
                for ((name, value) in result) made[name] = value as OnnxTensor
                return result
            }
            step(s)
            for (file in CHAIN) second(p, file) { step(it) }
            return audioOf(results.last())
        } finally {
            results.forEach { it.close() }
            feed.values.forEach { it.close() }
        }
    }

    private fun audioOf(result: OrtSession.Result): FloatArray {
        val buffer = (result.get(0) as OnnxTensor).floatBuffer
        return FloatArray(buffer.remaining()).also { buffer.get(it) }
    }

    private fun runStandard(p: VoicePackage, s: OrtSession, ids: LongArray, stress: LongArray, voice: Int, speed: Float,
                            pitch: Float, inflection: Float, noise: FloatArray?, stopper: Stopper?, mark: IntArray? = null): FloatArray {
        if (chained(p)) return runChain(p, s, ids, stress, voice, speed, pitch, inflection, stopper)
        val names = s.inputNames
        if (("pitch_shift" !in names && "pitch_offset" !in names || p.frontend == "fork:fi") && abs(pitch) > 0.005f) {
            // The neural Arabic and German voices always speak at their own pitch: made slower or faster, and played that much faster or slower.
            // The Finnish model takes a pitch, and hardly follows it.
            val factor = exp(pitch)
            val (own, stretch) = Speedup.split(Speedup.Method.MODEL, speed / factor, ids.size)
            val made = Resampler.faster(runStandard(p, s, ids, stress, voice, own, 0f, inflection, noise, stopper, mark), factor)
            return Speedup.apply(Speedup.Method.SONIC, made, stretch)
        }
        val n = ids.size.toLong()
        val feed = LinkedHashMap<String, OnnxTensor>()
        try {
            feed["tokens"] = OnnxTensor.createTensor(env, LongBuffer.wrap(ids), longArrayOf(1, n))
            feed["input_ids"] = longs(ids, 1, n)  // aula-voice: the same; its stress marks are among them
            feed["stress"] = OnnxTensor.createTensor(env, LongBuffer.wrap(stress), longArrayOf(1, n))
            feed["weight"] = longs(stress, 1, n)  // Sanskrit: the weight of the syllable in its place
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
            feed["pitch_range"] = floats(floatArrayOf(inflection), 1)
            // Kartoffel (German) calls the voice so; its emotion 0 is neutral
            feed["speaker"] = longs(longArrayOf(voice.toLong()), 1)
            feed["emotion"] = longs(longArrayOf(0), 1)
            // "accent": Austrian German, as strong as its author means it to be
            for (name in listOf("strength", "noise_scale", "accent")) feed[name] = floats(floatArrayOf(1f), 1)
            feed["intensity"] = floats(floatArrayOf(0f), 1)  // Italian (Lorenzo, Chiara): of the emotion
            runModel(s, feed.filterKeys { it in names }, stopper).use { result ->
                if (vocodes(p)) return second(p, VOCODER) { v ->
                    runModel(v, result.filter { it.key in v.inputNames }.associate { it.key to it.value as OnnxTensor }, stopper).use { audioOf(it) }
                }
                val audio = audioOf(result)
                if (p.rate != SAMPLE_RATE) return Resampler.faster(audio, p.rate / SAMPLE_RATE.toFloat())
                if (streams(p)) {
                    // Frames, not sound yet. The mark at the end is up to a second of silence, which would be made only to be trimmed.
                    val lengths = (result.get(1) as OnnxTensor).longBuffer
                    val end = lengths.get(lengths.limit() - 1).toInt()
                    mark?.set(0, lengths.get(0).toInt())
                    return audio.copyOfRange(0, (audio.size - max(0, end - Streaming.AFTER) * ROW).coerceIn(0, audio.size))
                }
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
        const val VOCOS = "vocos"
        private const val MODEL = "model.onnx"
        private const val VOCODER = "vocoder.onnx"
        /** What follows [MODEL] in a voice that has four. */
        val CHAIN = listOf(VoicePackage.LENGTHS, Streaming.DECODER, VOCODER)
        private const val ROW = 194          // numbers for a frame, from a voice that is made in parts
        private const val HOP = 256          // samples in a frame of every model
        private const val SPARE = 200_000_000L  // bytes the phone keeps free: no ready copy is made with less
        /** how long a model is not used before it is closed when memory is low, in ms */
        private const val IDLE = 60_000L
        private const val BIG = 120          // tokens: about 130 characters
        private const val MAX_FRAMES = 3000  // the longest speech a model makes at once: 32 s
        /** Stress mark: length of the first consonant, the vowel and the last consonant, then pitch and loudness. */
        private val STRESS = mapOf(1 to floatArrayOf(1.15f, 1f, 1f, 1.5f, 0.3f), 2 to floatArrayOf(0.75f, 0.45f, 0.5f, -0.8f, -0.3f),
            3 to floatArrayOf(0.65f, 0.35f, 0.35f, -0.8f, -0.6f), 5 to floatArrayOf(0.8f, 1f, 1f, -0.8f, -0.3f))
        private const val SEMITONE = 0.05776f

        private const val QUIET = 0.13f     // speech whose loudest syllable is below this is hard to hear beside other phrases
        private const val MAX_BOOST = 5f

        /**
         * `wave` times the package's gain; what is still too quiet to hear is raised further. Some models say a short
         * phrase many times quieter than a sentence, so that among other phrases it seems to be skipped. It goes by the
         * loudest 50 ms: a word such as "six" is mostly pauses and soft consonants, and is not quiet for that.
         */
        fun level(wave: FloatArray, gain: Float) {
            val frame = SAMPLE_RATE / 100
            val power = FloatArray(wave.size / frame) { f ->
                var sum = 0f
                for (i in f * frame until (f + 1) * frame) sum += wave[i] * wave[i]
                sum / frame
            }
            var most = 0f
            for (f in 0..power.size - 5) most = max(most, (power[f] + power[f + 1] + power[f + 2] + power[f + 3] + power[f + 4]) / 5)
            val loud = gain * kotlin.math.sqrt(most)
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

        /** `wave`, which was raised by `gain`, at `volume`. What was made louder has only its loudest moments held back, not all of it; so has everything with `evenly`. */
        fun sound(wave: FloatArray, volume: Float, gain: Float, evenly: Boolean = false): ByteArray {
            if (!evenly && volume * gain <= 1f) return toPcm(wave, volume)
            Streaming.Amplifier(volume).process(wave)
            return toPcm(wave, 1f)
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
