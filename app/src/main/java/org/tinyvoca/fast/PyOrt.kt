package org.tinyvoca.fast

import ai.onnxruntime.OnnxJavaType
import ai.onnxruntime.OnnxTensor
import ai.onnxruntime.OrtEnvironment
import ai.onnxruntime.OrtSession
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.nio.FloatBuffer
import java.nio.LongBuffer

/** ONNX Runtime for the Python side (python/onnxruntime): the Russian front end's stress model. */
object PyOrt {
    private val env: OrtEnvironment get() = Ort.env

    private fun options(threads: Int) = OrtSession.SessionOptions().apply {
        setIntraOpNumThreads(threads.coerceIn(1, 4))
        setInterOpNumThreads(1)
    }

    @JvmStatic fun create(model: ByteArray, threads: Int): OrtSession = env.createSession(model, options(threads))

    @JvmStatic fun createFromPath(path: String, threads: Int): OrtSession = env.createSession(path, options(threads))

    @JvmStatic fun inputNames(session: OrtSession): Array<String> = session.inputNames.toTypedArray()

    @JvmStatic fun outputNames(session: OrtSession): Array<String> = session.outputNames.toTypedArray()

    /** Runs the session. Inputs are raw native-order bytes, kind 0 = int64, 1 = float32, 2 = bool;
     *  returns, for each wanted output, its float32 data as native-order bytes and then its shape. */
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
            session.run(inputs, wanted.toSet()).use { result ->
                val out = ArrayList<Any>()
                for (name in wanted) {
                    val tensor = result.get(name).get() as OnnxTensor
                    val floats = tensor.floatBuffer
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
