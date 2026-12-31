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
            "bg" to "Здравейте! Така звучи моят глас. Благодаря, че слушате.",
            "sr" to "Здраво! Овако звучи мој глас. Хвала што слушате.",
            "fi" to "Hei! Tältä ääneni kuulostaa. Kiitos, että kuuntelit.",
            "da" to "Hej! Sådan lyder min stemme. Tak, fordi du lyttede.",
            "ne" to "नमस्ते! मेरो आवाज यस्तो छ। सुन्नुभएकोमा धन्यवाद।",
            "th" to "สวัสดีครับ นี่คือเสียงของผม ขอบคุณที่รับฟัง",
            "id" to "Halo! Beginilah suara saya terdengar. Terima kasih sudah mendengarkan.",
            "nl" to "Hallo! Zo klinkt mijn stem. Bedankt voor het luisteren.",
            "tr" to "Merhaba! Sesim böyle duyuluyor. Dinlediğiniz için teşekkürler.",
            "si" to "ආයුබෝවන්! මගේ කටහඬ මෙහෙමයි. ඇහුම්කන් දීමට ස්තූතියි.",
            "ar" to "مرحبا! هكذا يبدو صوتي. شكرا لك على الاستماع.",
            "kk" to "Сәлеметсіз бе! Менің дауысым осылай естіледі. Тыңдағаныңызға рақмет.",
            "pt" to "Olá! É assim que a minha voz soa. Obrigado por ouvir.",
            "de" to "Hallo! So klingt meine Stimme. Danke fürs Zuhören.",
            "it" to "Ciao! Questa è la mia voce. Grazie per l'ascolto.",
            "gu" to "નમસ્તે! મારો અવાજ આવો સંભળાય છે. સાંભળવા બદલ આભાર.",
            "mg" to "Manao ahoana! Izao no feoko. Misaotra anao nihaino.",
            "he" to "שלום! ככה נשמע הקול שלי. תודה על ההקשבה.",
            "zh" to "你好！我的声音就是这样的。谢谢收听。",
            "sw" to "Habari! Hivi ndivyo sauti yangu inavyosikika. Asante kwa kusikiliza.",
            "fa" to "سلام! صدای من این طور است. از گوش دادن شما سپاسگزارم.",
            "vi" to "Xin chào! Giọng nói của tôi nghe như thế này. Cảm ơn bạn đã lắng nghe.",
            "uz" to "Salom! Mening ovozim shunday eshitiladi. Tinglaganingiz uchun rahmat.",
            "ur" to "السلام علیکم! میری آواز ایسی ہے۔ سننے کا شکریہ۔",
            "el" to "Γεια σας! Έτσι ακούγεται η φωνή μου. Ευχαριστώ που με ακούσατε.",
            "hi" to "नमस्ते! मेरी आवाज़ ऐसी सुनाई देती है। सुनने के लिए धन्यवाद।",
            "te" to "నమస్కారం! నా గొంతు ఇలా ఉంటుంది. విన్నందుకు ధన్యవాదాలు.",
            "pl" to "Cześć! Tak brzmi mój głos. Dziękuję za wysłuchanie.",
            "ko" to "안녕하세요! 제 목소리는 이렇습니다. 들어 주셔서 감사합니다.",
            "ja" to "こんにちは！私の声はこのように聞こえます。聞いてくれてありがとう。",
            "bn" to "নমস্কার! আমার কণ্ঠস্বর এমন শোনায়। শোনার জন্য ধন্যবাদ।",
            "sa" to "नमस्ते! मम स्वरः एवं श्रूयते। श्रवणाय धन्यवादः।",
            "ml" to "നമസ്കാരം! എന്റെ ശബ്ദം ഇങ്ങനെയാണ്. കേട്ടതിന് നന്ദി.",
            "be" to "Добры дзень! Так гучыць мой голас. Дзякуй, што слухаеце.",
            "ta" to "வணக்கம்! என் குரல் இப்படித்தான் ஒலிக்கும். கேட்டதற்கு நன்றி.",
            "kn" to "ನಮಸ್ಕಾರ! ನನ್ನ ಧ್ವನಿ ಹೀಗೆ ಕೇಳಿಸುತ್ತದೆ. ಕೇಳಿದ್ದಕ್ಕೆ ಧನ್ಯವಾದಗಳು.",
            "mr" to "नमस्कार! माझा आवाज असा ऐकू येतो. ऐकल्याबद्दल धन्यवाद.",
            "pa" to "ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ! ਮੇਰੀ ਆਵਾਜ਼ ਇਸ ਤਰ੍ਹਾਂ ਸੁਣਾਈ ਦਿੰਦੀ ਹੈ। ਸੁਣਨ ਲਈ ਧੰਨਵਾਦ।",
            "or" to "ନମସ୍କାର! ମୋ ସ୍ୱର ଏହିପରି ଶୁଣାଯାଏ। ଶୁଣିଥିବାରୁ ଧନ୍ୟବାଦ।",
            "sd" to "नमस्कार! मुंहिंजो आवाज़ु हीअं बुधण में ईंदो आहे। बुधण लाइ महिरबानी।",
            "mni" to "ꯈꯨꯔꯨꯝꯖꯔꯤ! ꯑꯩꯒꯤ ꯈꯣꯟꯖꯦꯜ ꯑꯁꯨꯝꯅ ꯇꯥꯏ꯫ ꯇꯥꯕꯤꯕꯒꯤꯗꯃꯛ ꯊꯥꯒꯠꯆꯔꯤ꯫",
            "ckb" to "سڵاو! دەنگی من بەم شێوەیە دەبیسترێت. سوپاس بۆ گوێگرتن.",
            "ku" to "سلاڤ! دەنگێ من ب ڤی ڕەنگی دهێتە گوهلێبوون. سوپاس بۆ گوهدانێ.",
            "lg" to "Gyebale ko! Lino lye ddoboozi lyange. Webale okuwuliriza.",
        )
    }
}

/** Opened from the system's text-to-speech settings (the engine's gear): the app's settings. */
class EngineSettingsActivity : MainActivity() {
    override val startOnSettings = true
}
