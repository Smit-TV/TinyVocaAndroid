package org.tinyvoca.fast

/**
 * Where the voice models (ONNX) run. The text front ends always run on the CPU.
 * Any processor other than [CPU] falls back to the CPU, per voice package, when it cannot run the model.
 */
enum class Processor(val id: String, val label: Int, val summary: Int) {
    CPU("cpu", R.string.processor_cpu, R.string.processor_cpu_summary),
    XNNPACK("xnnpack", R.string.processor_xnnpack, R.string.processor_xnnpack_summary),
    NPU("npu", R.string.processor_npu, R.string.processor_npu_summary);

    companion object {
        fun of(id: String?) = entries.firstOrNull { it.id == id } ?: CPU
    }
}
