package org.tinyvoca.fast

import android.app.Activity
import android.content.Intent
import android.os.Bundle
import android.speech.tts.TextToSpeech
import java.util.Locale

/** Answers the system's "which voices are installed?": the installed speakers' languages. */
class CheckVoiceData : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val app = App.of(this)
        val available = app.speech.installedSpeakers().map {
            val l = Locale.forLanguageTag(app.speech.locale(it))
            runCatching { "${l.isO3Language}-${l.isO3Country}" }.getOrDefault(l.toLanguageTag())
        }.distinct()
        val result = Intent()
            .putStringArrayListExtra(TextToSpeech.Engine.EXTRA_AVAILABLE_VOICES, ArrayList(available))
            .putStringArrayListExtra(TextToSpeech.Engine.EXTRA_UNAVAILABLE_VOICES, ArrayList())
        setResult(if (available.isEmpty()) TextToSpeech.Engine.CHECK_VOICE_DATA_FAIL else TextToSpeech.Engine.CHECK_VOICE_DATA_PASS, result)
        finish()
    }
}

/** The sentence the system's text-to-speech settings play as an example. */
class GetSampleText : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val language = intent.getStringExtra("language") ?: "eng"
        val code = SAMPLES.keys.firstOrNull { k ->
            k == language || runCatching { Locale.forLanguageTag(k).isO3Language == language }.getOrDefault(false)
        } ?: "en"
        setResult(TextToSpeech.LANG_AVAILABLE, Intent().putExtra("sampleText", SAMPLES.getValue(code)))
        finish()
    }

    companion object {
        val SAMPLES = mapOf(
            "en" to "Hello! This is how my voice sounds. Thank you for listening.",
            "ru" to "Здравствуйте! Так звучит мой голос. Спасибо, что слушаете.",
            "fr" to "Bonjour ! Voici comment sonne ma voix. Merci de votre écoute.",
            "es" to "¡Hola! Así suena mi voz. Gracias por escuchar.",
            "nl" to "Hallo! Zo klinkt mijn stem. Bedankt voor het luisteren.",
            "tr" to "Merhaba! Sesim böyle duyuluyor. Dinlediğiniz için teşekkürler.",
            "si" to "ආයුබෝවන්! මගේ කටහඬ මෙහෙමයි. ඇහුම්කන් දීමට ස්තූතියි.",
            "ar" to "مرحبا! هكذا يبدو صوتي. شكرا لك على الاستماع.",
            "lg" to "Gyebale ko! Lino lye ddoboozi lyange. Webale okuwuliriza.",
        )
    }
}

/** Opened from the system's text-to-speech settings (the engine's gear): the app's settings. */
class EngineSettingsActivity : MainActivity() {
    override val startOnSettings = true
}
