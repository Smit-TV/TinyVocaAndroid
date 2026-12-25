package org.tinyvoca.fast

import ai.onnxruntime.OnnxJavaType
import ai.onnxruntime.OnnxTensor
import ai.onnxruntime.OrtEnvironment
import ai.onnxruntime.OrtSession
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.nio.FloatBuffer
import java.nio.LongBuffer

/** ONNX Runtime for the Python side (python/onnxruntime): the Russian front end's stress model, the Arabic vowels. */
object PyOrt {
    /** For the phrase being read: a stop ends the front end's models too ([Py.encode]). Used under Py's lock. */
    class Stop(val interrupt: Interrupt, val cancelled: () -> Boolean) { @Volatile var stopped = false }

    @Volatile var stop: Stop? = null

    @JvmStatic fun isStopped() = stop?.stopped == true

    private fun OrtSession.answer(inputs: Map<String, OnnxTensor>, wanted: Set<String>): OrtSession.Result {
        val stop = stop ?: return run(inputs, wanted)
        fun check() { if (stop.cancelled()) { stop.stopped = true; throw IllegalStateException("stopped") } }
        while (true) {
            OrtSession.RunOptions().use { options ->
                val running = stop.interrupt.begin { options.setTerminate(true) }
                try {
                    check()
                    return run(inputs, wanted, options)
                } catch (e: ai.onnxruntime.OrtException) {
                    if (!running.interrupted) throw e
                    check()  // else the stop was meant for the phrase before this one: once more
                } finally {
                    stop.interrupt.end(running)
                }
            }
        }
    }

    private val env: OrtEnvironment get() = Ort.env

    private fun options(threads: Int) = OrtSession.SessionOptions().apply {
        setIntraOpNumThreads(threads.coerceIn(1, 4))
        // Threads that wait sleep: with busy-waiting they take three times the processor time, and are no sooner ready
        addConfigEntry("session.intra_op.allow_spinning", "0")
        setInterOpNumThreads(1)
    }

    @JvmStatic fun create(model: ByteArray, threads: Int): OrtSession = env.createSession(model, options(threads))

    @JvmStatic fun createFromPath(path: String, threads: Int): OrtSession = env.createSession(path, options(threads))

    @JvmStatic fun inputNames(session: OrtSession): Array<String> = session.inputNames.toTypedArray()

    @JvmStatic fun outputNames(session: OrtSession): Array<String> = session.outputNames.toTypedArray()

    /** Runs the session. Inputs are raw native-order bytes, kind 0 = int64, 1 = float32, 2 = bool;
     *  returns, for each wanted output, its data as float32 in native-order bytes and then its shape. */
    @JvmStatic
    fun run(session: OrtSession, names: Array<String>, kinds: IntArray, data: Array<ByteArray>,
            shapes: Array<LongArray>, wanted: Array<String>): Array<Any> {
        val inputs = LinkedHashMap<String, OnnxTensor>()
        try {
            for (i in names.indices) {
                val buffer = ByteBuffer.allocateDirect(data[i].size).order(ByteOrder.nativeOrder()).put(data[i])
                buffer.rewind()
                val type = when (kinds[i]) { 0 -> OnnxJavaType.INT64; 1 -> OnnxJavaType.FLOAT; 2 -> OnnxJavaType.BOOL
                    else -> throw IllegalArgumentException("tensor kind ${kinds[i]}") }
                inputs[names[i]] = OnnxTensor.createTensor(env, buffer, shapes[i], type)
            }
            session.answer(inputs, wanted.toSet()).use { result ->
                val out = ArrayList<Any>()
                for (name in wanted) {
                    val tensor = result.get(name).get() as OnnxTensor
                    // whole numbers too: the places of the likeliest letters
                    val floats = tensor.floatBuffer ?: java.nio.FloatBuffer.wrap(tensor.longBuffer.let { l -> FloatArray(l.remaining()) { l.get().toFloat() } })
                    val bytes = ByteBuffer.allocate(floats.remaining() * 4).order(ByteOrder.nativeOrder())
                    bytes.asFloatBuffer().put(floats)
                    out += bytes.array()
                    out += tensor.info.shape
                }
                return out.toTypedArray()
            }
        } finally {
            inputs.values.forEach { it.close() }
        }
    }
}
