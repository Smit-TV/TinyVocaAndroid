"""No front end may leave out part of a text: each word has to give sounds, alone and in its sentence.

    TVF_ESPEAK_LIB=/path/to/libespeak-ng.so python3 tests/test_frontends.py VOICES [package ...]

VOICES holds the unpacked voice packages (<id>/, and en-phonemizer, ar-diacritizer, he-g2p, fa-g2p, be-g2p);
a package that is not there is reported as skipped. Needs Python 3.14 with numpy (and onnxruntime for Arabic,
Hebrew, Persian and Belarusian, and for Belarusian Node.js and bwrap: scripts/js_in_node.py). Korean and Japanese run in
Android's JavaScript sandbox and are tested on the phone (NothingSkippedTest). The texts are the app's own, in all its languages, and the hard cases below."""
import json
import os
import re
import sys
import time
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "app/src/main/res"
CATALOG = json.loads((ROOT / "app/src/main/assets/catalog.json").read_text(encoding="utf-8"))["packages"]
HARD = {
    "en": """Mr. Smith's e-mail (john_doe@example.com) wasn't read, see http://www.example.com/a_b?c=d&e=f now
iPhone 15 Pro Max costs $1,099.99, i.e. 20% less|WTF, OMG, brb, lol xD hmm shh pfft|1st, 22nd, x86_64, C++, F-16, AT&T
résumé naïve façade Zürich Łódź Dvořák|Pneumonoultramicroscopicsilicovolcanoconiosis supercalifragilisticexpialidocious|A. A. Milne wrote it""",
    "ru": """г. Москва, ул. Ленина, д. 5, кв. 12, тел. +7 (999) 123-45-67|iPhone и WhatsApp обновились, т.е. всё ок
кг мм см км/ч руб. 25 °C 50% $100 €20|СССР, США, МВД, НДС, ВТБ|что-то, кто-нибудь, по-русски, из-за|файл user_name_final готов
әңгіме қазақ өңір ұлы їжак єднання љубав|аааааа ооочень приветттт хахахахаха|хм, тсс, брр, пф, вс, пн""",
    "kk": """Қазақстан Республикасы, Алматы қ., Абай даңғылы, 5-үй|WhatsApp пен Telegram жаңартылды|ҚР, АҚШ, ҰҚК, БҰҰ
сағат 10:30, 50%, 3-ші|әңгіме өңір үһ хат-хабар|объект съезд щётка|файл user_name дайын""",
    "be": """г. Мінск, вул. Лясная, д. 5, кв. 12|у 1999 г., 21 кг, 3 км, 100 км/г, 25 °C, 50 %, $100|СССР, ЗША, БДУ, ВКЛ|хм, тсс, брр
сям’я, аб'ява, пад’езд, дзьмухавец, джынсы, шчыры|1 234 567 і 3,5|сустрэча а 15:04, 2-3 разы|файл user_name гатовы|щётка съезд ї қ""",
    "bn": """ডঃ রহমান ৫ কেজি আম কিনলেন, দাম ১,২৫০ টাকা|১৫:০৪ মিনিটে, 50% ছাড়, $100|ক্ষমা, জ্ঞান, উজ্জ্বল, ব্রাহ্মণ, হঠাৎ, চাঁদ, দুঃখ|WhatsApp আপডেট""",
    "sa": """धर्मक्षेत्रे कुरुक्षेत्रे समवेता युयुत्सवः।|तत् त्वम् असि॥ १२॥|15:04, 50%, 1234567890, 12.5, -5|क्ष्मा ज्ञानम् श्रीः ॐ सोऽहम् वाक्|क + ख = ग""",
    "ml": """ശ്രീ. രാജു 5 കിലോ മാങ്ങ വാങ്ങി, വില 1,250 രൂപ|15:04, 50%, -5|ക്ഷമ, ജ്ഞാനം, ഹൃദയം, അവൻ, അവൾ, കണ്ണ്, ഋതു, ദുഃഖം|WhatsApp അപ്ഡേറ്റ്""",
    "ta": """வணக்கம், நீங்கள் எப்படி இருக்கிறீர்கள்? நான் நலம்.|ஃபோன் ஸ்ரீ க்ஷ ஜீன்ஸ் ஹலோ ஷாப்பிங்|5க்கு 10வது ௧௨௩|https://www.example.com/a_b?c=d&e=f, user@example.com|15:04, 50%, 1234567890, 12.5, -5, 0123, ₹1,50,000|25/12/2026, 5 km, C++, x86_64|WhatsApp update""",
    "kn": """ನಮಸ್ಕಾರ, ನೀವು ಹೇಗಿದ್ದೀರಿ? ನಾನು ಚೆನ್ನಾಗಿದ್ದೇನೆ.|ಕ್ಷಮೆ ಜ್ಞಾನ ಋತು ದುಃಖ ಸ್ತ್ರೀ ಫೋನ್|೧೨೩ 5ಕ್ಕೆ|https://www.example.com/a_b?c=d&e=f, user@example.com|15:04, 50%, 1234567890, 12.5, -5, 0123, ₹1,50,000|25/12/2026, 5 km, C++, x86_64|WhatsApp update""",
    "mr": """नमस्कार, तुम्ही कसे आहात? मी बरा आहे.|क्षमा ज्ञान ऋतू दुःख वाऱ्यावर कॅमेरा ऑफिस ॲप चंद्र|१२३ 5वा|मुलांना गावी जायचे होते, पण पाऊस आला.|https://www.example.com/a_b?c=d&e=f, user@example.com|15:04, 50%, 1234567890, 12.5, -5, 0123, ₹1,50,000|25/12/2026, 5 km, C++, x86_64|WhatsApp update""",
    "pa": """ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ, ਤੁਸੀਂ ਕਿਵੇਂ ਹੋ? ਮੈਂ ਠੀਕ ਹਾਂ।|ਪੰਜਾਬ ਅੱਜ ਜ਼ਮੀਨ ਫ਼ੋਨ ਸ਼ਹਿਰ|੧੨੩ 5ਵਾਂ|https://www.example.com/a_b?c=d&e=f, user@example.com|15:04, 50%, 1234567890, 12.5, -5, 0123, ₹1,50,000|25/12/2026, 5 km, C++, x86_64|WhatsApp update""",
    "or": """ନମସ୍କାର, ଆପଣ କେମିତି ଅଛନ୍ତି? ମୁଁ ଭଲ ଅଛି।|କ୍ଷମା ଜ୍ଞାନ ଋତୁ ଦୁଃଖ ବଡ଼ ଫୋନ୍|୧୨୩ ୫ଟି|https://www.example.com/a_b?c=d&e=f, user@example.com|15:04, 50%, 1234567890, 12.5, -5, 0123, ₹1,50,000|25/12/2026, 5 km, C++, x86_64|WhatsApp update""",
    "sd": """नमस्कार, तव्हां कीअं आहियो? मां ठीकु आहियां।|ॻोठु ॼाण ॾींहं ॿारु सिंधु फ़ोन|१२३|https://www.example.com/a_b?c=d&e=f, user@example.com|15:04, 50%, 1234567890, 12.5, -5, 0123, ₹1,50,000|25/12/2026, 5 km, C++, x86_64|WhatsApp update""",
    "ku": """سلاڤ، تو چەوانی؟ ئەز باشم.|دهۆک زاخۆ ئامێدی کوردستان هەڤال ژین گوند خوارن ئێڤار|سالا 2026ێ، 5ێ، 80%|زارۆک چوونە قوتابخانێ، بەلێ باران باری.|WhatsApp و Facebook""",
    "ckb": """سڵاو، چۆنی؟ من باشم.|ڕۆژباش هەولێر سلێمانی کوردستان ئێوارە ڤیان ژیان گوڵ ئۆتۆمبێل|١٢٣ 5ەم ۲۰۲۶|منداڵەکان چوون بۆ قوتابخانە، بەڵام باران باری.|https://www.example.com/a_b?c=d&e=f, user@example.com|15:04, 50%, ٥٠٪, 1234567890, 12.5, -5, 0123, $20|5 km, 10 kg, 1.5.3|Windows button example phone WhatsApp|ئیمەیڵ ضابط طەها ذ ي ك ة""",
    "mni": """ꯈꯨꯔꯨꯝꯖꯔꯤ, ꯅꯍꯥꯛ ꯀꯔꯝ ꯇꯧꯔꯤ? ꯑꯩ ꯐꯩ꯫|ꯃꯅꯤꯄꯨꯔ ꯏꯝꯐꯥꯜ ꯐꯣꯟ ꯂꯥꯏꯔꯤꯛ|꯱꯲꯳|https://www.example.com/a_b?c=d&e=f, user@example.com|15:04, 50%, 1234567890, 12.5, -5, 0123, ₹1,50,000|25/12/2026, 5 km, C++, x86_64|WhatsApp update""",
    "es": """El Sr. López llega el 24/12/2026 a las 15:04 a la Av. Central 1234|Cuesta $45,50 y 1.234.567 pesos, -5 °C, 100 km/h, 21 kg
https://www.example.com/a_b?c=d&e=f, user@example.com|50%, 1234567890, 12.5, -5, 0123, 10/3|TV, ONG, hmm, C++, x86_64, 1.5.3|WhatsApp y WiFi
Ella yace; lluvia, chico, guerra, pingüino, ñandú, México, Müller, Łódź""",
    "de": """Das Treffen ist am 24.12.2026 um 15:04 Uhr, vgl. Nr. 5, z. B. in der Goethestr. 12|Es kostet 45,50 €, 1.234.567 Euro oder 1,5 Mio. Euro|50%, 5 km, 100 km/h, -5 °C, 21 kg
https://www.example.com/a_b?c=d&e=f, user@example.com|1234567890, 12.5, -5, 0123, 10/3, 1.5.3, 999999999999|TV, EU, USB, ARD, hmm, C++, x86_64, AT&T, ok, np, xD
Donaudampfschifffahrtsgesellschaft, Übergrößenträger, Rhythmusgitarre|Wie geht's? Er hat's; „Ja“ — (vielleicht) … Müller-Lüdenscheidt|WhatsApp und WiFi, Łódź, café""",
    "da": """Mødet er kl. 14.30 den 24/12/2026, jf. nr. 5|Det koster $45, 1.234.567 kr. og 1,5 mio. kr.|50%, 5 km, 100 km/t, 25 °C, 21 kg, 5 m²
https://www.example.com/a_b?c=d&e=f, user@example.com|1234567890, 12.5, -5, 0123, 10/3, 1.5.3, 99.99.2026, 25:70|TV, EU, hmm, C++, x86_64, AT&T, ok
Rødgrød med fløde på ø'en i å'en|WhatsApp og WiFi, Müller, Łódź, café|What is the time, please?""",
    "bg": """Срещата е на 24.12.2026 г. в 15:04 ч., вж. т. 5 на стр. 12|Струва 45,50 лв., 1 234 567 лв. и 1,5 млн. евро|50%, 5 км, 100 км/ч, -5 °C, 21 кг, 5 м²
https://www.example.com/a_b?c=d&e=f, user@example.com|1234567890, 12.5, -5, 0123, 10/3, 1.5.3, 99.99.2026, 25:70|ТВ, ЕС, хм, C++, x86_64, AT&T, ok, кк, нп
Проф. Петров живее на ул. „Роза“ № 7; ѝ, щъркел, синьо, шофьор, гьол, мильон|WhatsApp и WiFi, Müller, Łódź, café|Ще ли дойдеш? Ами… (може би)!""",
    "id": """Rapat tgl. 24-12-2026 pukul 15.04 WIB, dgn. Dr. Budi di Jl. Merdeka No. 5|Harganya Rp45.500, Rp1.234.567,50 atau $100|50%, 5 km, 100 km/jam, -5 °C, 21 kg, 5 m²
https://www.example.com/a_b?c=d&e=f, user@example.com|1234567890, 12.5, -5, 0123, 10/3, 1.5.3, 99.99.2026, 25:70, 15:04|KTP, TV, PT, hmm, C++, x86_64, AT&T, ok, np, kk
anak-anak, ke-3, dan/atau, nyanyi, bunga, syarat, khusus, Jum'at|WhatsApp dan WiFi, Müller, Łódź, café|What is the time, please?""",
    "ne": """बैठक २०८३/०९/१३ गते 15:04 बजे छ, डा. शर्मा आउनुहुन्छ।|मूल्य रु. 1,234,567 वा $100|50%, 5 km, 100 km/h, -5 °C, 21 kg, ५-३ जना
https://www.example.com/a_b?c=d&e=f, user@example.com|1234567890, 12.5, -5, 0123, 10/3, 1.5.3, 99/99/2083, 25:70, १२३|TV, EU, hmm, C++, x86_64, AT&T, ok, np, kk, xt
क्षमा, ज्ञान, ऋतु, दुःख, स्त्री, चाँद, गर्‍यो, उज्ज्वल|मलाई WhatsApp update गर्नु छ।|What is the time, please?|Müller, Łódź, café""",
    "th": """นัดประชุมวันที่ 24/12/2567 เวลา 15.04 น. กับ ดร. สมชาย ที่ อ. เมือง จ. เชียงใหม่|ราคา 1,234,567 บาท ฿45.50 หรือ $100|50%, 5 กม., 100 กม./ชม., -5 °C, 21 kg, 5-3 คน
https://www.example.com/a_b?c=d&e=f, user@example.com|1234567890, 12.5, -5, 0123, 10/3, 1.5.3, 99/99/2567, 25:70, 15:04, ๑๒๓|กทม. ส.ส. TV, EU, hmm, C++, x86_64, AT&T, ok, np, kk
เด็กๆ เล่นสนุกมากๆ ฯลฯ โควิด-19 ปี 2563-2567|ชรอุ่ม ไป ่มา ๆ ก|WhatsApp และ WiFi, Müller, Łódź, café|What is the time, please?""",
    "sr": """Др Петровић, ул. Кнеза Милоша бр. 15, живи ту од 24. децембра 2026. године|Састанак је 24.12.2026. у 15:04, тј. на 5. спрату|Кошта 1.234,50 дин, 45 € или $100, -5 °C, 100 km/h, 21 kg, 50%
https://www.example.com/a_b?c=d&e=f, user@example.com|SMS, TV, EU, xt, kk, C++, x86_64, WiFi 6|1234567890, 12.5, 0123, 1.5.3|Đorđe, Ljubiša i Njegoš jedu džem u Čačku; injekcija, nadživeti, prst, krv, vrt|хм, псст, итд. и сл.|Zürich, Łódź, façade""",
    "fi": """Kokous on 24.12.2026 klo 15.04, ks. nro 5, esim. Mannerheimintie 12|Se maksaa 45,50 €, 1 234 567 euroa tai 1,5 milj. euroa|50 %, 5 km, 100 km/h, -5 °C, 21 kg, 5 m²
https://www.example.com/a_b?c=d&e=f, user@example.com|1234567890, 12.5, -5, 0123, 10/3, 1.5.3, 99.99.2026, 25:70, 15:04|TV, EU, hmm, C++, x86_64, AT&T, ok, np, kk
Hääyöaie, tuuli, tulli, kukka, lentokonesuihkuturbiinimoottori, raa'an, linja-auto|WhatsApp ja WiFi, Müller, Łódź, café, Åbo|What is the time, please?""",
    "ja": """りんごを123個買って、¥45.60払いました。|午後15:04に始まります。気温は-5℃、湿度は50%です|https://www.example.com/a_b?c=d&e=f, user@example.com|彼女は「こんにちは！」と言った……本当？
WhatsAppとTelegramを更新しました|NHK、JR、USB、PDF、OK、xD、hmm、np|21kg、3km、100km/h、25°C、1,234,567円、$100|2026/12/24、12月24日、第3回、1.5.3|ア・イ・ウ、ヴァイオリン、っ、ー、㈱、①、ｶﾀｶﾅ、々|C++、F-16、AT&T""",
    "zh": """我有123个苹果，价格是¥45.60。|下午15:04开会，温度是-5℃，50%|https://www.example.com/a_b?c=d&e=f, user@example.com|嗯，哟，欸，噷，呣，她说：“你好！”……真的吗？
臺灣的電腦軟體|C++、x86_64、WiFi 6|1234567890, 12.5, 0123, 1.5.3|2026年12月24日|银行行长长大了，重庆很重要，漂亮的孩子们在玩儿""",
}
# Alphabets these front ends do not read; the app writes such words in the voice's own (Transliteration.kt), and
# api.unread has to name them.
LATIN_IS_FOREIGN = {"ar", "fa", "he", "hi", "ur", "sa", "be"}


def texts(language):
    folder = {"en": "values", "he": "values-iw"}.get(language)
    folders = [RES / folder] if folder else sorted(RES.glob(f"values-{language}*"))
    lines = [t for f in folders if (f / "strings.xml").exists()
             for t in ("".join(e.itertext()) for e in ET.parse(f / "strings.xml").getroot())]
    lines = [re.sub(r"\\(.)", r"\1", re.sub(r"%\d?\$?[sd]", "5", t)) for t in lines]
    lines += re.split(r"[|\n]", HARD.get(language, ""))
    return [s.strip() for t in lines for s in re.split(r"(?<=[.!?…;:])\s+|\n", t) if s.strip()]


class FrontEnds(unittest.TestCase):
    voices: Path
    only: list = []
    seconds = int(os.environ.get("TVF_TEST_SECONDS", 40))  # for one package; the rest of its texts is then left out, and said so

    def sounds(self, kind, config, language, text):
        return sum(len(ids) - 2 for ids, _ in self.api.encode(kind, config, text, language, False))

    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("TVF_ESPEAK_DATA", str(ROOT / "app/src/main/assets/espeak/espeak-ng-data"))
        try:
            import onnxruntime  # the real one, before the Android stand-in in python/ is found
            sys.modules["onnxruntime"] = onnxruntime
        except ImportError:
            pass
        sys.path[:0] = [str(ROOT / "app/src/main/python"), str(ROOT / "scripts")]
        from tvf import api, js
        import js_in_node
        js.run = js_in_node.run
        cls.api = api
        api.set_dictionary(str(cls.voices / "en-phonemizer/phonemizer"))

    def test_every_word_gives_sounds(self):
        for pid, p in CATALOG.items():
            kind = p.get("frontend") or "en"
            if "voices" not in p or kind in ("fork:ko", "fork:ja") or (self.only and pid not in self.only):
                continue
            with self.subTest(package=pid):
                config = self.voices / pid / "model.json"
                if not config.parent.exists() and kind.startswith(("fork:", "vanya")):
                    self.skipTest("not in the voices folder")
                self.check(pid, kind, str(config) if config.exists() else None, p["language"])

    def test_every_front_end_takes_its_voices(self):
        """Not refused by api._fits: Swahili was, and only the phone said so. Every model.json of the catalog that is there."""
        for pid, p in CATALOG.items():
            config = self.voices / pid / "model.json"
            if "voices" in p and config.exists() and (not self.only or pid in self.only):
                with self.subTest(package=pid):
                    self.api._frontend(p.get("frontend") or "en", str(config))

    def check(self, pid, kind, config, language):
        start, words, lost = time.time(), 0, {}
        lines = texts(language)
        lines = lines[-12:] + lines[:-12]
        for text in lines:
            if time.time() - start > self.seconds:
                print(f"{pid}: stopped after {self.seconds} s")
                break
            parts = [w for w in text.split() if any(c.isalnum() for c in w)]
            foreign = [w for w in parts if language not in ("ru", "kk", "be") and any(0x400 <= ord(c) < 0x530 for c in w)
                       or language in LATIN_IS_FOREIGN and any(ord(c) < 0x250 and c.isalpha() for c in w)]
            unread = set(self.api.unread(kind, config, foreign, language)) if foreign else set()
            for i, word in enumerate(parts):
                if word in unread:
                    continue
                words += 1
                if self.sounds(kind, config, language, word) <= 0:
                    lost[word] = text
            # the sentence has the sounds of its words, not only of some of them
            known = " ".join(w for w in parts if w not in unread)
            if known and self.sounds(kind, config, language, known) < 0.5 * sum(
                    max(1, len(re.sub(r"\W|\d", "", w))) * (0.3 if language in ("ar", "fa", "he", "ur", "zh", "hi", "gu", "te", "si", "bn", "sa", "ml", "ta", "kn", "mr", "pa", "or", "sd", "mni", "ckb") else 0.6) for w in known.split()):
                lost[known] = "too few sounds"
        print(f"{pid}: {words} words, {len(lost)} lost", flush=True)
        self.assertEqual({}, lost)

    def test_arabic_vowels_are_those_found_letter_by_letter(self):
        """CATTEncoderDecoder._marks finds them in a few runs of the decoder: the same ones, and soon enough to speak."""
        if self.only and not any(p.startswith("ar") for p in self.only) or not (self.voices / "ar-diacritizer").is_dir():
            return
        import numpy as np
        from catt_tashkeel import CATTEncoderDecoder
        models = self.voices / "ar-diacritizer"
        catt = CATTEncoderDecoder(str(models / "encoder.onnx"), str(models / "decoder.onnx"))
        def one_by_one(src):
            enc, marks = catt._run_encoder(src), np.array([[catt.tokenizer.tashkeel_map["<BOS>"]]])
            for _ in range(src.shape[1] - 1):
                following = np.argmax(catt._run_decoder(marks, enc, src)[:, -1, :], axis=1)
                marks = np.concatenate([marks, following[:, None]], axis=1)
                marks = catt._apply_space_mask(marks, src[:, :marks.shape[1]])
            return marks
        start, checked = time.time(), 0
        for text in sorted(set(texts("ar")), key=len, reverse=True)[::4]:
            ids = catt._prepare_batch_input([catt._preprocess_text(text)])
            if ids.shape[1] < 4 or ids.shape[1] > 150 or time.time() - start > self.seconds:
                continue
            self.assertEqual(one_by_one(ids).tolist(), catt._marks(ids).tolist(), text)
            checked += 1
        self.assertGreater(checked, 10)
        several = [t for t in texts("ar") if len(t) < 60][:6]
        self.assertEqual([catt.do_tashkeel(t) for t in several], catt.do_tashkeel_batch(several, verbose=False))
        print(f"ar-diacritizer: {checked} texts")

    def test_long_words_and_unknown_signs(self):
        for kind, language in (("en", "en"), ("ru", "ru"), ("kk", "kk")):
            if self.only and not any(p.startswith(language) for p in self.only):
                continue
            words = {"en": "word", "ru": "слово", "kk": "сөз"}[language]
            for text in (words * 300, f"{words} " * 600, f"{words} ☃ \ue000 {words}", f"{words}\u200b{words}"):
                with self.subTest(kind=kind, text=text[:20]):
                    units = self.api.encode(kind, None, text, language, False)
                    self.assertGreaterEqual(sum(len(u[0]) for u in units), 1.5 * text.count(words))
                    self.assertLessEqual(max(len(u[0]) for u in units), self.api.MAX_TOKENS)

    def test_a_word_that_fails_does_not_take_its_sentence_along(self):
        api = self.api

        class Stumbles:
            def encode(self, text):
                if "bad" in text.replace(" ", ""):
                    raise api.NothingToSay() if "worse" not in text else KeyError("x")
                return [1, *[2] * len(text.split()), 3], []
        self.assertEqual(5, sum(len(u[0]) - 2 for u in api._fitting(Stumbles(), "one two bad three four five")))
        self.assertEqual(3, sum(len(u[0]) - 2 for u in api._fitting(Stumbles(), "one two badworse three")))
        self.assertEqual([], api._fitting(Stumbles(), "bad"))
        with self.assertRaises(KeyError):
            api._fitting(Stumbles(), "badworse")

    def test_long_numbers(self):
        """As one number; with the digits apart, as the app writes them when asked to, digit by digit."""
        for kind, language in (("en", "en"), ("ru", "ru"), ("kk", "kk")):
            if self.only and not any(p.startswith(language + "-") for p in self.only):
                continue
            def said(text):
                return [t for u in self.api.encode(kind, None, text, language, False) for t in u[0]]
            for number in ("1234567", "1234567890", "987654321012"):
                with self.subTest(kind=kind, number=number):
                    apart = said(" ".join(number))
                    self.assertNotEqual(said(number), apart)
                    self.assertEqual(len(apart), sum(len(said(d)) - 3 for d in number) + len(number) - 1 + 3)

    def test_unknown_words_without_vowels_are_spelled(self):
        if self.only and "en-tinyvoca" not in self.only:
            return
        phonemizer = self.api._frontend("en", None)._phonemizer
        for word in ("bcdfg", "xt", "qwrt", "hjkl"):
            self.assertEqual(tuple(phonemizer.spell(word)), tuple(phonemizer.word(word)[0]), word)
        for word in ("hmm", "nth", "rhythm", "psst", "gym"):
            self.assertNotEqual(tuple(phonemizer.spell(word)), tuple(phonemizer.word(word)[0]), word)
        self.assertEqual(self.api.encode("en", None, "bcdfg xt", "en", False),
                         self.api.encode("en", None, "\u200ebcdfg_xt", "en", False))

    def test_chat_spellings_follow_the_abbreviations_setting(self):
        if self.only and "en-tinyvoca" not in self.only:
            return
        phonemizer = self.api._frontend("en", None)._phonemizer
        def said(text):
            return [tuple(p) for w in phonemizer.pieces(text)[0][1] for p in w]
        no_problem, okay = said("no problem"), said("okay")
        try:
            for expand in (True, False, True):
                self.api.set_abbreviations(expand)
                for text in ("np", "NP"):
                    self.assertEqual(no_problem if expand else list(phonemizer.spell("np")), said(text), (text, expand))
                for text in ("btw", "idk", "rn", "jk", "bc", "ty", "msg", "imo"):
                    self.assertEqual(not expand, list(phonemizer.spell(text)) == said(text), (text, expand))
                self.assertEqual(okay, said("ok"))
                self.assertEqual(not expand, self.api.encode("en", None, "n/a", "en", False)
                                 == self.api.encode("en", None, "N A", "en", False))
                self.assertEqual(list(phonemizer.spell("lol")), said("lol"))
        finally:
            self.api.set_abbreviations(True)

    def test_formulas(self):
        """Mathematics as it is said, and text that only looks like it as it was."""
        if self.only and "en-tinyvoca" not in self.only:
            return
        from tvf import formulas
        def said(text):
            return self.api.encode("en", None, text, "en", False)
        for text, words in {
            "7x": "seven x", "7x + 3 = 24": "seven x plus three equals twenty four", "3x - 5 = 10": "three x minus five equals ten",
            "3x-5=10": "three x minus five equals ten", "x^3": "x cubed", "2x^2": "two x squared", "x⁴": "x to the power of four",
            "7*8=56": "seven times eight equals fifty six", "x/2": "x over two", "12 / 4 = 3": "twelve divided by four equals three",
            "x = -b": "x equals minus b", "3x4": "three by four", "10⁻³": "ten to the power of minus three", "2πr²": "two pi r squared",
            "E=mc^2": "E equals mc squared", "5 cm^2": "five square centimeters", "3x²y": "three x squared y", "3x^2y": "three x squared y",
            "x²7": "x squared seven", "(b+c)/2": "(b plus c) over two", "4n-1": "four n minus one", "3!=6": "three factorial equals six",
            "π/3": "pi over three",
            "3x3x3": "three by three by three", "|x| = 5": "absolute value of x equals five", "5-6x a day": "five to six times a day",
            "formulas as they are said: 7x as \u201cseven x\u201d": "formulas as they are said: seven x as \u201cseven x\u201d",
            "read 7x as a word": "read seven x as a word", "7x a and b": "seven x a and b", "divide it by 7x.": "divide it by seven x.",
            "5x as many": "five times as many", "2x as fast": "two times as fast", "3x a day": "three times a day", "up by 3x.": "up by three times.",
            "It is 10x faster": "It is ten times faster", "2x speed": "two times speed", "sped up 1.5x": "sped up one point five times",
        }.items():
            self.assertEqual(said(words), said(text), text)
        for text in ("Monday - Friday", "9 - 5", "pages 10-15", "2024-11-15", "1/2 cup", "1 / 5", "A/B testing", "y/n", "f*ck", "*bold* text",
                     "x-ray", "x86-64", "Plan B - the best", "the sin of pride", "Wow, only 5!", "ls -a", "(-x) option", "log_files",
                     "2009 - 2013", "a cat over a dog", "0x10", "GHSA-722c-22fv", "Bound to M-x", "Homes over a year old, 5 km/h", "C++"):
            self.assertEqual(text, formulas.said(text))
        for text in ("7x + 3 = 24", "a^2 - b^2 = (a - b)(a + b)"):  # the app calls it before naming symbols
            self.assertEqual(said(text), said(self.api.say_formulas(text)), text)
        self.assertEqual("x minus minus 4 equals 9", " ".join(self.api.say_formulas("x--4=9").split()))
        for together, apart in (("y-x=-4 x-y=4 3x=9-3 x=2", 4), ("x = 3 y = 4", 2), ("x = 3 - 2x = 5", 1), ("a=b", 1), ("2x + 3 = 7", 1),
                                ("if x=3 and y=4", 1), ("CC=gcc CFLAGS=-O2", 1), ("y = 2 x + 1", 1)):
            self.assertEqual(apart, len(self.api.say_formulas(together).splitlines()), together)
        self.assertEqual(said("five factorial equals one hundred twenty"), said(self.api.say_formulas("5! = 120")))
        self.assertEqual("n factorial over (n minus 1) factorial equals n", " ".join(self.api.say_formulas("n!/(n-1)! = n").split()))
        try:
            self.api.set_formulas(False)
            self.assertEqual(said("seven times"), said("7x"))
        finally:
            self.api.set_formulas(True)

    def test_comma_of_a_date_is_a_pause(self):
        if self.only and "en-tinyvoca" not in self.only:
            return
        def said(text):
            return self.api.encode("en", None, text, "en", False)
        for text, words in (("Tuesday, Jan 5, 2027, 3.", "Tuesday January fifth, twenty twenty seven, three."),
                            ("Friday, March 3rd", "Friday March third"), ("on Friday, 8 January, we", "on Friday the eighth of January, we"),
                            ("Tuesday, January is cold", "Tuesday , January is cold"),
                            ("on March 3rd, 1905", "on March third, nineteen oh five"),
                            ("Jan 5 2027", "January fifth twenty twenty seven"),
                            ("Jan 5, 12:30", "January fifth, twelve thirty")):
            self.assertEqual(said(words), said(text), text)

    def test_www(self):
        if self.only and "en-tinyvoca" not in self.only:
            return
        def said(text):
            return self.api.encode("en", None, text, "en", False)
        self.assertEqual(said("WWW"), said("www"))
        phonemizer = self.api._frontend("en", None)._phonemizer  # "kk" was "okay"
        for text in ("kk", "KK"):
            self.assertEqual(list(phonemizer.spell("kk")), [tuple(p) for p in phonemizer.pieces(text)[0][1][0]], text)
        self.assertEqual(said("WWW dot google dot com"), said("www.google.com"))
        self.assertEqual(said("HTTPS colon slash slash WWW dot google dot com"), said("https://www.google.com"))

    def test_russian_words_without_vowels_are_spelled(self):
        if self.only and "ru-tinyvoca" not in self.only:
            return
        def said(text):
            return self.api.encode("ru", None, text, "ru", False)
        for word in ("спб", "рф", "гкчп", "ссср", "html"):
            self.assertEqual(said(word.upper()), said(word), word)
        self.assertEqual(said("BCDFG XT"), said("\u200ebcdfg_xt"))
        self.assertEqual(said("живу в РФ"), said("живу в рф"))
        for text, read in (("10 км", "десять километров"), ("5 km", "пять километров"), ("и т.д.", "и так далее")):
            self.assertEqual(len(said(text)[0][0]), len(said(read)[0][0]), text)
        frontend = self.api._frontend("ru", None)
        for text in ("хмм, понятно.", "тсс.", "брр.", "к нам с ним.", "грррр."):  # sounds and prepositions stay
            self.assertEqual([text], frontend.sentences(text))

    def test_belarusian(self):
        """The dictionary has the stress, short forms are read in full and with the right ending, and the stop in one ends no sentence."""
        config = self.voices / "be-tinyvoca/model.json"
        if self.only and "be-tinyvoca" not in self.only or not config.exists():
            return
        def said(text):
            return self.api.encode("fork:be", str(config), text, "be", False)
        for text, read in (("21 кг", "дваццаць адзін кілаграм"), ("3 кг", "тры кілаграмы"), ("5 кг", "пяць кілаграмаў"), ("50%", "пяцьдзясят працэнтаў"),
                           ("і г.д.", "і гэтак далей"), ("вул. Лясная, д. 5", "вуліца Лясная, дом пяць"), ("БДУ", "бэ дэ у"), ("15:04", "пятнаццаць нуль чатыры")):
            self.assertEqual(said(read), said(text), text)
        self.assertEqual(1, len(said("г. Мінск, вул. Лясная, д. 5")))
        symbols = self.api._symbols(json.loads(config.read_text(encoding="utf-8")))
        for word, vowel in (("вада", 2), ("мова", 1), ("беларуская", 3)):
            ids, stress = said(word)[0]
            place = [i for i, s in enumerate(stress) if s]
            self.assertEqual(1, len(place), word)
            self.assertEqual(vowel, sum(1 for i in ids[:place[0] + 1] if symbols[i] in ("a", "ɔ", "ɛ", "i", "u", "ɨ", "ɐ")), word)

    def test_digits_of_other_scripts(self):
        """Most front ends leave them out."""
        for kind, language in (("en", "en"), ("ru", "ru"), ("kk", "kk")):
            if self.only and not any(p.startswith(language + "-") for p in self.only):
                continue
            plain = self.api.encode(kind, None, "2 15", language, False)
            for other in ("٢ ١٥", "२ १५", "２ １５"):
                self.assertEqual(plain, self.api.encode(kind, None, other, language, False), (kind, other))
        self.assertEqual("٢ 2", self.api._plain_digits("٢ २", "ar"))
        self.assertEqual("x² 3", self.api._plain_digits("x² 3", "ru"))

    def test_numbers_longer_than_the_front_end_knows(self):
        self.assertEqual("a " + "9" * 15, self.api._plain_digits("a " + "9" * 15, "tr"))
        self.assertEqual("a " + " ".join("9" * 16) + " b", self.api._plain_digits("a " + "9" * 16 + " b", "tr"))
        self.assertEqual(" ".join("9" * 14), self.api._plain_digits("9" * 14, "ur"))

    def test_short_parts_keep_every_word(self):
        text = " ".join(f"w{i}" for i in range(500))
        parts = self.api._short(text)
        self.assertLessEqual(max(map(len, parts)), 400)
        self.assertEqual(text, " ".join(parts))

    def test_single_letters_are_named(self):
        if self.only and "ru-tinyvoca" not in self.only:
            return
        for letter in ("С.", "в", "б)", "Т"):
            named = self.api.encode("ru", None, letter, "ru", False)
            self.assertGreaterEqual(sum(len(u[0]) for u in named), 5, letter)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    FrontEnds.voices = Path(sys.argv[1]).resolve()
    FrontEnds.only = sys.argv[2:]
    unittest.main(argv=sys.argv[:1])
