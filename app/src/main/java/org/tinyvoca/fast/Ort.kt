package org.tinyvoca.fast

import ai.onnxruntime.OrtEnvironment
import android.util.Log

/** The one ONNX Runtime environment, with its telemetry off (its Android provider is also removed
 *  in AndroidManifest.xml, so it never starts). */
object Ort {
    val env: OrtEnvironment by lazy {
        OrtEnvironment.getEnvironment().also {
            try { it.setTelemetry(false) } catch (e: Exception) { Log.w("TinyVoca", "could not switch ORT telemetry off", e) }
        }
    }
}
