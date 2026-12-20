package org.tinyvoca.fast

/**
 * Ways to speed finished speech up without changing its pitch, as in the Linda add-on (speedup.py).
 * Each has a share: the model reads up to that speed itself, and the rest is done on the audio.
 * Rubber Band 4.0.0 (GPL-2.0-or-later) and Sonic (Apache-2.0) are in libtvfspeed.so.
 */
object Speedup {
    enum class Method(val id: String, val share: Float?, val label: Int) {
        RUBBERBAND("rubberband", 1.0f, R.string.speed_rubberband),
        RUBBERBAND_FINER("rubberbandFiner", 1.0f, R.string.speed_rubberband_finer),
        WSOLA("wsola", 1.6f, R.string.speed_wsola),
        SONIC("sonic", 1.0f, R.string.speed_sonic),
        MODEL("model", null, R.string.speed_model);

        companion object {
            val DEFAULT = RUBBERBAND
            fun of(id: String?) = entries.firstOrNull { it.id == id } ?: DEFAULT
        }
    }

    private val native: Boolean = runCatching { System.loadLibrary("tvfspeed"); true }.getOrDefault(false)

    @JvmStatic private external fun sonic(wave: FloatArray, speed: Float): FloatArray
    @JvmStatic private external fun rubberband(wave: FloatArray, speed: Float, finer: Boolean): FloatArray

    /** (model speed, audio speed-up) for `speed` overall. Slower than normal is always the model's. */
    fun split(method: Method, speed: Float): Pair<Float, Float> {
        val share = method.share
        if (share == null || speed <= share || (method != Method.WSOLA && !native)) return speed to 1f
        return share to speed / share
    }

    fun apply(method: Method, wave: FloatArray, speed: Float): FloatArray {
        if (speed <= 1.01f || wave.size < 64) return wave
        return when (method) {
            Method.RUBBERBAND -> if (native) rubberband(wave, speed, false) else wave
            Method.RUBBERBAND_FINER -> if (native) rubberband(wave, speed, true) else wave
            Method.SONIC -> if (native) sonic(wave, speed) else wave
            Method.WSOLA -> Wsola.stretch(wave, speed)
            Method.MODEL -> wave
        }
    }
}
