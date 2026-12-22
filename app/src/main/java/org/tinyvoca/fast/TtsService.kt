package org.tinyvoca.fast

import android.media.AudioFormat
import android.speech.tts.SynthesisCallback
import android.speech.tts.SynthesisRequest
import android.speech.tts.TextToSpeech
import android.speech.tts.TextToSpeechService
import android.speech.tts.Voice
import android.util.Log
import java.util.Locale
import org.tinyvoca.fast.TextPrep.KAZAKH

/**
 * The system text-to-speech engine. Its voices are the installed speakers (one Android voice each,
 * named by speaker id); an app that asks only for a language gets [Speech.defaultVoice]. Reading
 * follows the app's settings: automatic language switching, emoji, sentence splitting.
 */
class TtsService : TextToSpeechService() {
    private val app get() = App.of(this)
    private val stops = Stops()
    @Volatile private var current: Triple<String, String, String> = Triple("eng", "USA", "")

    override fun onCreate() {
        super.onCreate()
        Thread({
            runCatching {
                val voice = app.speech.defaultVoice(Locale.getDefault().language) ?: app.speech.installedSpeakers().firstOrNull()
                voice?.let { app.engine.preload(it) }
                // With automatic language switching, the voices of the other alphabets are needed soon too
                // (the engine keeps three models loaded).
                if (app.settings.current.autoSwitch) {
                    val others = (listOf("Latin", "Cyrillic", KAZAKH) + app.settings.current.extraScripts)
                        .mapNotNull { app.speech.voiceForScript(it) }.filter { it.packageId != voice?.packageId }
                        .distinctBy { it.packageId }.take(2)
                    others.forEach { app.engine.preload(it) }
                }
            }
        }, "tvf-preload").apply { isDaemon = true }.start()
    }

    private fun locale(s: Speaker): Locale = Locale.forLanguageTag(app.speech.locale(s))

    private fun matches(lang: String?): List<Speaker> {
        if (lang.isNullOrEmpty()) return emptyList()
        return app.speech.installedSpeakers().filter {
            val l = locale(it)
            lang.equals(l.language, true) || runCatching { lang.equals(l.isO3Language, true) }.getOrDefault(false)
        }
    }

    override fun onIsLanguageAvailable(lang: String?, country: String?, variant: String?): Int {
        val voices = matches(lang)
        if (voices.isEmpty()) return TextToSpeech.LANG_NOT_SUPPORTED
        val countryMatch = !country.isNullOrEmpty() && voices.any {
            val l = locale(it)
            country.equals(l.country, true) || runCatching { country.equals(l.isO3Country, true) }.getOrDefault(false)
        }
        return if (countryMatch) TextToSpeech.LANG_COUNTRY_AVAILABLE else TextToSpeech.LANG_AVAILABLE
    }

    override fun onGetLanguage(): Array<String> = arrayOf(current.first, current.second, current.third)

    override fun onLoadLanguage(lang: String?, country: String?, variant: String?): Int {
        val result = onIsLanguageAvailable(lang, country, variant)
        if (result >= TextToSpeech.LANG_AVAILABLE) {
            val voice = app.speech.defaultVoice(app.speech.language(matches(lang).first()), country = country)
            if (voice != null) {
                val l = locale(voice)
                current = Triple(runCatching { l.isO3Language }.getOrDefault(l.language),
                    runCatching { l.isO3Country }.getOrDefault(l.country), "")
                app.engine.preload(voice)
            }
        }
        return result
    }

    override fun onGetVoices(): List<Voice> = app.speech.installedSpeakers().map {
        Voice(it.id, locale(it), Voice.QUALITY_HIGH, Voice.LATENCY_NORMAL, false, setOf(it.gender))
    }

    override fun onIsValidVoiceName(voiceName: String?): Int =
        if (app.speech.installedSpeakers().any { it.id == voiceName }) TextToSpeech.SUCCESS else TextToSpeech.ERROR

    override fun onLoadVoice(voiceName: String?): Int {
        val voice = app.speech.installedSpeakers().firstOrNull { it.id == voiceName } ?: return TextToSpeech.ERROR
        app.engine.preload(voice)
        return TextToSpeech.SUCCESS
    }

    override fun onGetDefaultVoiceNameFor(lang: String?, country: String?, variant: String?): String? {
        val voices = matches(lang)
        if (voices.isEmpty()) return null
        return app.speech.defaultVoice(app.speech.language(voices.first()), country = country)?.id
    }

    override fun onStop() {
        stops.ask()
    }

    override fun onSynthesizeText(request: SynthesisRequest, callback: SynthesisCallback) {
        val speech = app.speech
        val installed = speech.installedSpeakers()
        val voice = installed.firstOrNull { it.id == request.voiceName }
            ?: matches(request.language).firstOrNull()?.let { speech.defaultVoice(speech.language(it), installed, request.country) }
            ?: speech.defaultVoice(Locale.getDefault().language, installed)
            ?: installed.firstOrNull()
        if (voice == null) {
            callback.error(TextToSpeech.ERROR_NOT_INSTALLED_YET)
            return
        }
        val text = request.charSequenceText?.toString() ?: ""
        val rate = request.speechRate / 100f
        val pitch = request.pitch / 100f
        if (callback.start(Engine.SAMPLE_RATE, AudioFormat.ENCODING_PCM_16BIT, 1) != TextToSpeech.SUCCESS) return
        val max = callback.maxBufferSize
        val phrase = stops.phrase { callback.audioAvailable(ByteArray(2), 0, 2) == TextToSpeech.SUCCESS }
        try {
            // Android itself applies the volume an app asks for (KEY_PARAM_VOLUME), when it plays the sound
            speech.speak(text, voice, rate, pitch, 1f, phrase::isStopped) { pcm ->
                var off = 0
                while (off < pcm.size && !phrase.isStopped()) {
                    val n = minOf(max, pcm.size - off)
                    if (callback.audioAvailable(pcm, off, n) != TextToSpeech.SUCCESS) phrase.stop()
                    off += n
                }
                !phrase.isStopped()
            }
            callback.done()
        } catch (e: Exception) {
            Log.e("TinyVocaFast", "synthesis failed", e)
            callback.error(TextToSpeech.ERROR_SYNTHESIS)
        }
    }
}

/**
 * Which phrase a stop is for. Android stops the phrase's callback first and calls onStop after it, from another
 * thread: by then the next phrase may have begun, and it must not be dropped for the one before. The callback of a
 * phrase knows if that phrase is stopped: it no longer takes sound.
 */
class Stops {
    @Volatile private var asked = false

    fun ask() { asked = true }

    fun phrase(takesSound: () -> Boolean) = Phrase(takesSound)

    inner class Phrase(private val takesSound: () -> Boolean) {
        private var stopped = false

        fun stop() { stopped = true }

        fun isStopped(): Boolean {
            if (!stopped && asked) {
                asked = false
                stopped = !takesSound()
            }
            return stopped
        }
    }
}
