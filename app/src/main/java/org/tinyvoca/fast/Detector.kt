package org.tinyvoca.fast

import java.io.File
import java.io.IOException
import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlin.math.exp

/**
 * MediaPipe's language detector (Apache-2.0, Google): the small network of its 315 KB model, worked out here without
 * MediaPipe's library, which would add 30 MB to the app and reports its use to Google. The languages are guessed from
 * the letters and the groups of two to four of them. The model is downloaded when the setting is turned on; the file is
 * always the very one of [PACKAGE] (its SHA-256 is checked), so the places of the numbers in it are known.
 */
class Detector(file: ByteArray) {
    private val data = ByteBuffer.wrap(file).order(ByteOrder.LITTLE_ENDIAN)
    private val labels: List<String>

    private class Lookup(val length: Int, val vocabulary: Int, val codes: Int, val book: FloatArray)
    private class Layer(val inputs: Int, val weights: Int, val scale: Float, val bias: FloatArray)

    private val lookups: List<Lookup>
    private val layers: List<Layer>

    init {
        if (file.size.toLong() != PACKAGE.size) throw IOException("the language detector has ${file.size} bytes")
        labels = String(file, 314840, 376, Charsets.US_ASCII).split('\n')
        lookups = listOf(Lookup(1, 5500, 273744, floats(306764, 1024)), Lookup(2, 5500, 236616, floats(269636, 1024)),
            Lookup(3, 13000, 154488, floats(232508, 1024)), Lookup(4, 13000, 72360, floats(150380, 1024)))
        layers = listOf(Layer(96, 55068, 0.027866341173648834f, floats(71708, 160)), Layer(160, 23056, 0.011496654711663723f, floats(70896, 200)),
            Layer(200, 844, 0.014155043289065361f, floats(70440, 111)))
    }

    private fun floats(at: Int, n: Int) = FloatArray(n) { data.getFloat(at + 4 * it) }

    internal fun knows(language: String) = label(language) in labels

    /** How likely `text` is to be in each of `languages`, among all those the model knows. */
    fun likelihood(text: String, languages: Collection<String>): Map<String, Float> {
        val all = run(text)
        return languages.associateWith { l -> labels.indexOf(label(l)).let { if (it < 0) 0f else all[it] } }
    }

    /**
     * The language of `text` among `languages`, or null where that is not sure enough. `words` and `texts`: how sure it
     * has to be, in percent, of a single word and of anything longer.
     */
    fun language(text: String, languages: Collection<String>, words: Int = SURE, texts: Int = SURE): String? {
        val found = likelihood(text, languages)
        val (best, p) = found.maxByOrNull { it.value } ?: return null
        val sure = (if (text.trim().none { it.isWhitespace() }) words else texts) / 100f
        // Of a text in none of the languages asked for, the likeliest of them says little; the less so, the surer one wants to be.
        val likely = (if (text.any { TextPrep.scriptOf(it.code) == "Cyrillic" }) LIKELY_CYRILLIC else LIKELY) * ((sure - 0.5f) / 0.45f).coerceIn(0.1f, 1f)
        return best.takeIf { p >= likely && p >= sure * found.values.sum() }
    }

    internal fun run(text: String): FloatArray {
        // the letters in lower case, anything else a space, between two marks; no more than 128 in all
        val bytes = java.io.ByteArrayOutputStream()
        val starts = IntArray(129)
        var n = 0
        fun add(cp: Int) { starts[n++] = bytes.size(); bytes.write(String(Character.toChars(cp)).toByteArray()) }
        add('^'.code)
        var i = 0
        while (i < text.length && n < 127) {
            val cp = text.codePointAt(i)
            add(if (Character.isLetter(cp)) Character.toLowerCase(cp) else ' '.code)
            i += Character.charCount(cp)
        }
        add('$'.code)
        starts[n] = bytes.size()
        val letters = bytes.toByteArray()

        var x = FloatArray(96)
        for ((k, l) in lookups.withIndex()) for (at in 0 until n) {
            val hash = murmur(letters, starts[at], starts[minOf(at + l.length, n)])
            val code = l.codes + 6 * (java.lang.Long.remainderUnsigned(hash, l.vocabulary.toLong()).toInt() + 1)
            for (part in 0 until 6) {
                val from = 4 * (data.get(code + part).toInt() and 255)
                for (b in 0 until 4) x[24 * k + 4 * part + b] += l.book[from + b] / n
            }
        }
        for ((k, l) in layers.withIndex()) {
            x = FloatArray(l.bias.size) { row ->
                var sum = 0f
                val from = l.weights + row * l.inputs
                for (c in 0 until l.inputs) sum += data.get(from + c) * x[c]
                (sum * l.scale + l.bias[row]).let { if (k < layers.lastIndex && it < 0) 0f else it }
            }
        }
        val top = x.max()
        for (k in x.indices) x[k] = exp(x[k] - top)
        val sum = x.sum()
        for (k in x.indices) x[k] /= sum
        return x
    }

    /** MurmurHash64A, as the model was trained with. */
    private fun murmur(b: ByteArray, from: Int, to: Int): Long {
        val length = to - from
        var h = 10911L xor length * MUL
        var at = from
        fun mix(v: Long) = v xor (v ushr 47)
        fun load(n: Int): Long { var v = 0L; for (k in 0 until n) v = v or ((b[at + k].toLong() and 255) shl 8 * k); return v }
        while (to - at >= 8) { h = (h xor mix(load(8) * MUL) * MUL) * MUL; at += 8 }
        if (at < to) h = (h xor load(to - at)) * MUL
        return mix(mix(h) * MUL)
    }

    companion object {
        private const val MUL = -0x395b586ca42e166bL  // 0xc6a4a7935bd1e995
        private const val LIKELY = 0.3f
        /** How sure to be, in percent: with 95 English words were never taken for another language in the app's own texts, Russian ones less than once in 100. */
        const val SURE = 95
        val SURENESS = (50..95 step 5) + 99
        private const val LIKELY_CYRILLIC = 0.1f  // many a Russian word is a Bulgarian one too

        /** The model as Google published it, downloaded as the voices are; not in the voice list, which has only voices and what they need. */
        val PACKAGE = VoicePackage(
            id = "language-detector", repo = "litert-community/MediaPipe-LanguageDetector", rev = "58112979e05eaf888cfd26e5924a4b9743bfd99f",
            language = "en", locale = "en-US", name = "MediaPipe Language Detector", license = "Apache-2.0 (Google)", frontend = null, hidden = true,
            requires = emptyList(), size = 315294L, speakers = emptyList(), imported = false,
            files = listOf(PackageFile("language_detector.tflite", "language_detector.tflite", 315294L, "7db4f23dfe1ad8966b050b419a865da451143fd43eb6b606a256aadeeb1e5417")),
        )

        /** Those with voices in this app that the model knows and tells apart; not Central Kurdish, Sanskrit and Luganda. */
        val LANGUAGES = setOf("en", "fr", "es", "de", "it", "pt", "nl", "tr", "vi", "pl", "cs", "da", "sv", "fi", "id", "sw", "uz", "mg",
            "ru", "uk", "be", "bg", "sr", "mk", "kk", "ky", "mn", "ar", "fa", "ur", "sd", "hi", "mr", "ne")

        private fun label(language: String) = if (language == "he") "iw" else language

        fun load(folder: File) = Detector(File(folder, PACKAGE.files[0].dest).readBytes())
    }
}
