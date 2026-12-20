package org.tinyvoca.fast

import android.media.AudioFormat
import android.speech.tts.SynthesisCallback
import android.speech.tts.SynthesisRequest
import android.speech.tts.TextToSpeech
import android.speech.tts.TextToSpeechService
import android.speech.tts.Voice
import android.util.Log
import java.util.Locale

/**
 * The system text-to-speech engine. Its voices are the installed speakers (one Android voice each,
 * named by speaker id); an app that asks only for a language gets [Speech.defaultVoice]. Reading
 * follows the app's settings: automatic language switching, emoji, sentence splitting.
 */
class TtsService : TextToSpeechService() {
    private val app get() = App.of(this)
    @Volatile private var stopped = false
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
                    val others = (listOf("Latin", "Cyrillic") + app.settings.current.extraScripts)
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
            val voice = app.speech.defaultVoice(matches(lang).first().let { app.speech.language(it) })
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
        return app.speech.defaultVoice(app.speech.language(voices.first()))?.id
    }

    override fun onStop() {
        stopped = true
    }

    override fun onSynthesizeText(request: SynthesisRequest, callback: SynthesisCallback) {
        stopped = false
        val speech = app.speech
        val installed = speech.installedSpeakers()
        val voice = installed.firstOrNull { it.id == request.voiceName }
            ?: matches(request.language).firstOrNull()?.let { speech.defaultVoice(speech.language(it), installed) }
            ?: speech.defaultVoice(Locale.getDefault().language, installed)
            ?: installed.firstOrNull()
        if (voice == null) {
            callback.error(TextToSpeech.ERROR_NOT_INSTALLED_YET)
            return
        }
        val text = request.charSequenceText?.toString() ?: ""
        val rate = request.speechRate / 100f
        val pitch = request.pitch / 100f
        val volume = request.params?.getFloat(TextToSpeech.Engine.KEY_PARAM_VOLUME, 1f) ?: 1f
        if (callback.start(Engine.SAMPLE_RATE, AudioFormat.ENCODING_PCM_16BIT, 1) != TextToSpeech.SUCCESS) return
        val max = callback.maxBufferSize
        try {
            val finished = speech.speak(text, voice, rate, pitch, volume, { stopped }) { pcm ->
                var off = 0
                var ok = true
                while (off < pcm.size && ok) {
                    if (stopped) { ok = false; break }
                    val n = minOf(max, pcm.size - off)
                    ok = callback.audioAvailable(pcm, off, n) == TextToSpeech.SUCCESS
                    off += n
                }
                ok
            }
            if (finished || stopped) callback.done()
        } catch (e: Exception) {
            Log.e("TinyVocaFast", "synthesis failed", e)
            callback.error(TextToSpeech.ERROR_SYNTHESIS)
        }
    }
}
