"""Letters are said by name when they stand alone, as when one types.

    TVF_ESPEAK_LIB=/path/to/libespeak-ng.so python3 tests/test_letters.py VOICES

VOICES as in test_frontends.py; needs the same things. A language without its package is skipped."""
import json
import sys
import tempfile
import time
import unittest
from pathlib import Path

import onnxruntime  # noqa: F401  the real one, before the Android stand-in in python/ is found

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app/src/main/python"))
sys.path.insert(0, str(ROOT / "scripts"))
from tvf import api, arabic, js  # noqa: E402
import js_in_node  # noqa: E402

js.run = js_in_node.run

VOICES = Path(sys.argv.pop(1))
LETTERS = [chr(c) for c in [*range(0x621, 0x63B), *range(0x641, 0x64B)]]


class Letters(unittest.TestCase):
    def setUp(self):
        api.set_dictionary(str(VOICES / "en-phonemizer/phonemizer"))

    def read(self, package, language, text):
        config = VOICES / package / "model.json"
        if not config.parent.exists():
            self.skipTest(package)
        return api.encode("fork:" + language, str(config), text, language.split("_")[0], False, True)

    def test_arabic(self):
        read = lambda text: self.read("ar-tinyvoca", "ar", text)
        read("ب")
        text = api._frontend("fork:ar", str(VOICES / "ar-tinyvoca/model.json"))._phonemize.__globals__
        said = lambda t: " ".join("".join(text["SYMBOLS"][i] for i in ids[1:-1]) for ids, _ in read(t)).replace("<sp>", " ")
        for letter, name in {"ب": "baːʔ", "ج": "dʒiːm", "ع": "ʕajn", "و": "waːw", "ة": "taːʔ marbuːtˤɑ", "ب.": "baːʔ", "ب\u064e": "baːʔ fatħa",
                             "لا": "laː", "بيت": "bajt"}.items():
            self.assertEqual(name, said(letter), letter)
        names = [said(letter) for letter in LETTERS]
        self.assertEqual(len(set(names)), len(names) , names)
        for letter in arabic.NAMES:
            self.assertGreater(len(read(letter)[0][0]), 4, letter)

    def test_arabic_of_countries(self):
        """Their rules change sounds in words, which is not to change the names of letters; written marks are kept."""
        for package, folder, jim in (("ar-saudi-neural", "ar_sa", "dʒiːm"), ("ar-levantine-neural", "ar_lv", "ʒiːm"), ("ar-code-switching", "ar_cs", "dʒiːm")):
            with self.subTest(package):
                self.read(package, folder, "ب")
                text = api._frontend("fork:" + folder, str(VOICES / package / "model.json"))._phonemize.__globals__
                said = lambda t: " ".join("".join(text["SYMBOLS"][i] for i in ids[1:-1]) for ids, _ in self.read(package, folder, t)).replace("<sp>", " ")
                for written, sounds in {"ق": "qɑːf", "ج": jim, "ب": "baːʔ", "\u064e": "fatħa", "كَتَبَ": "katab", "كُتِبَ": "kutib", "hello": "həloʊ"}.items():
                    self.assertEqual(sounds, said(written), written)
                names = [said(letter) for letter in LETTERS]
                self.assertEqual(len(set(names)), len(names), names)
                if folder == "ar_lv":
                    self.assertEqual("bɔ̃ʒuʁ", said("Bonjour"))

    def test_egyptian(self):
        """Its published code leaves out signs that stand with numbers, and says "15:04" as "3 and 4 minutes"."""
        self.read("ar-egyptian-neural", "arz", "ب")
        text = api._frontend("fork:arz", str(VOICES / "ar-egyptian-neural/model.json"))._phonemize.__globals__
        said = lambda t: " ".join("".join(text["SYMBOLS"][i] for i in ids[1:-1]) for ids, _ in self.read("ar-egyptian-neural", "arz", t)).replace("<sp>", " ")
        for written, sounds in {"ج": "ɡiːm", "ب": "baːʔ", "\u0651": "ʃadda", "كَتَبَ": "kataba", "15:04": "xamastaːʃar wuʔarbaʕa", "الساعة 5:30": "ʔissaːʕa xamsa wu noss",
                                "25%": "xamsa wu ʕiʃriːn fi lmijja", "٥٠٪": "xamsiːn fi lmijja", "$20": "ʕiʃriːn dulɑːr", "-5": "nɑːʔes xamsa", "012": "sefr waːħid ʔitneːn",
                                "1.5.3": "waːħid nuʔtɑ xamas nuʔtɑ talaːta", "C++": "siː plʌs plʌs", "a.b@example.com": "ɐ dɑːt biː æɾ ɛɡzæmpəl dɑːt kɑːm"}.items():
            with self.subTest(written):
                self.assertEqual(sounds, said(written).rstrip("."))
        names = [said(letter) for letter in LETTERS]
        self.assertEqual(len(set(names)), len(names), names)

    def test_spanish_of_argentina(self):
        config = str(VOICES / "es-alpa/model.json")
        if not Path(config).exists():
            self.skipTest("es-alpa")
        said = lambda t: str(api.encode("fork:es_al", config, t, "es", False, True))
        for written, words in {"b": "be", "Ñ": "eñe", "w": "doble ve", "TV": "te uve", "21 kg": "veintiún kilos", "21000000": "veintiún millones",
                               "1.234.567": "un millón doscientos treinta y cuatro mil quinientos sesenta y siete", "$5": "cinco pesos",
                               "C++": "ce más más", "007": "cero cero siete", "15:04": "quince cero cuatro", "-5": "menos cinco"}.items():
            self.assertEqual(said(words), said(written), written)
        names = [said(c) for c in "abcdefghijklmnñopqrstuvwxz"]
        self.assertEqual(len(set(names)), len(names))

    def test_marks_alone(self):
        for language, package in (("ar", "ar-tinyvoca"), ("fa", "fa-ava"), ("ur", "ur-tinyvoca")):
            with self.subTest(language):
                marks = [chr(c) for c in range(0x64B, 0x656)] + ["\u0670"]
                heard = {str(self.read(package, language, m)): m for m in marks}
                self.assertEqual(len(marks), len(heard), heard)
                self.assertNotIn("[]", heard)
                for several in ("\u0651\u064e", "\u0654\u0650", "ب\u0651\u064e"):
                    self.assertEqual([u for c in several for u in self.read(package, language, c)], self.read(package, language, several))

    def test_marks_in_words_are_read(self):
        """Those that are written stay as they are; only the missing ones are guessed."""
        self.read("ar-tinyvoca", "ar", "ب")
        text = api._frontend("fork:ar", str(VOICES / "ar-tinyvoca/model.json"))._phonemize.__globals__
        said = lambda t: " ".join("".join(text["SYMBOLS"][i] for i in ids[1:-1]) for ids, _ in self.read("ar-tinyvoca", "ar", t)).replace("<sp>", " ")
        for written, sounds in {"مُدَرِّسَة": "mudarrisa", "مَدْرَسَة": "madrɑsa", "مدرسة": "madrɑsa", "عِلْم": "ʕilm", "عَلَم": "ʕalam", "عُلِمَ": "ʕulim", "عَلَّمَ": "ʕallam",
                                "شكراً": "ʃukrɑː", "رَحْمَٰن": "rɑħmaːn", "ٱلْكِتَابُ": "ʔalkitaːb", "لَكِنَّ الوَلَدَ": "laːkinna lwalad", "صَلَوٰة": "sˤɑlaː",
                                "هَٰذَا كِتَابٌ": "haːðaː kitaːb", "يُرِيدُ أَنْ يَكْتُبَ": "juriːdu ʔan jaktub"}.items():
            self.assertEqual(sounds, said(written), written)
        for written in ("مدرّسة", "الشّمس", "اللّه", "بِسْمِ ٱللَّٰهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ", "ب\u064e\u064f\u0650ت"):
            self.assertNotEqual("", said(written))
            print(written, said(written))

    def test_persian_and_urdu(self):
        for language, package, more in (("fa", "fa-ava", "پچژگکی"), ("ur", "ur-tinyvoca", "پٹچڈڑژگکںہھیے")):
            with self.subTest(language):
                for letter in [*LETTERS, *more]:
                    ids = self.read(package, language, letter)[0][0]
                    self.assertGreaterEqual(len(ids), 3 if letter == "آ" else 4, letter)  # Persian: "â"

    def test_letters_and_vowel_signs(self):
        """A letter or a vowel sign alone is heard, and two of them are not heard alike (but for letters that people say alike too)."""
        for language, package, letters in (("bn", "bn-swara", "অআইঈউঊঋএঐওঔকখগঘঙচছজঝঞটঠডঢণতথদধনপফবভমযরলশষসহািীুূৃেৈোৌ্ংঃঁ"),
                                           ("sa", "sa-alpa", "अआइईउऊऋएऐओऔकखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसहािीुूृेैोौ्ंःँ"),
                                           ("ml", "ml-tui", "അആഇഈഉഊഋഎഏഐഒഓഔകഖഗഘങചഛജഝഞടഠഡഢണതഥദധനപഫബഭമയരലവശഷസഹളഴറാിീുൂൃെേൈൊോൌ്ംഃൺൻർൽൾ"),
                                           ("ta", "ta-indic", "அஆஇஈஉஊஎஏஐஒஓஔகஙசஜஞடணதநபமயரலவழளறனஷஸஹாிீுூெேைொோௌ்ஃ"),
                                           ("kn", "kn-indic", "ಅಆಇಈಉಊಋಎಏಐಒಓಔಕಖಗಘಚಛಜಝಟಠಡಢಣತಥದಧನಪಫಬಭಮಯರಲವಶಷಸಹಳಾಿೀುೂೃೆೇೈೊೋೌ್ಂಃ"),
                                           ("mr", "mr-indic", "अआइईउऊऋएऐओऔकखगघचछजझटठडढणतथदधनपफबभमयरलवशषसहळािीुूृेैोौ्ंःँ"),
                                           ("pa", "pa-indic", "ਅਆਇਈਉਊਏਐਓਔਕਖਗਘਚਛਜਝਟਠਡਢਣਤਥਦਧਨਪਫਬਭਮਯਰਲਵਸਹਾਿੀੁੂੇੈੋੌੰੱ੍"),
                                           ("or", "or-indic", "ଅଆଇଈଉଊଋଏଐଓଔକଖଗଘଚଛଜଝଟଠଡଢଣତଥଦଧନପଫବଭମଯରଲଶଷସହଳାିୀୁୂୃେୈୋୌ୍ଂଃଁ"),
                                           ("sd", "sd-indic", "अआइईउऊएऐओऔकखगॻघचछजॼझटठडॾढणतथदधनपफबॿभमयरलवशसहािीुूेैोौ्ंःँ"),
                                           ("mni", "mni-indic", "ꯀꯁꯂꯃꯄꯅꯆꯇꯈꯉꯊꯋꯌꯍꯎꯏꯐꯑꯒꯓꯔꯕꯖꯗꯘꯙꯚꯛꯜꯝꯞꯟꯠꯡꯢꯣꯤꯥꯦꯧꯨꯩꯪ꯭"),
                                           ("ckb", "ckb-tinyvoca", "ائبپتثجچحخدرڕزژسشصضعغفڤقکگلڵمنهوۆیێە"),
                                           ("be", "be-tinyvoca", "абвгдеёжзійклмнопрстуўфхцчшыьэюя’")):
            with self.subTest(language):
                heard = {}
                for letter in letters:
                    said = self.read(package, language, letter)
                    self.assertGreaterEqual(sum(len(u[0]) for u in said), 3, letter)
                    heard.setdefault(str(said), []).append(letter)
                print(language, "alike:", [v for v in heard.values() if len(v) > 1])
                self.assertGreater(len(heard), 0.8 * len(letters))

    def test_kurdish(self):
        sorani = lambda text: self.read("ckb-tinyvoca", "ckb", text)
        self.assertEqual(sorani("پێنجەم"), sorani("5ەم"))
        self.assertEqual(sorani("0 1 2 3"), sorani("0123"))
        self.assertEqual(sorani("150000"), sorani("150,000"))
        self.assertEqual(sorani("15 0 4"), sorani("15:04"))
        started = time.time()
        for row in ("ک" * 300, "و" * 200, "بی" * 150, "ستکپچجخ" * 20, "شگشاشبکشنیوبوتوبکەرۆشسدۆ", "راەێم"):  # no words: the converter's time doubles with each letter
            self.assertGreater(len(sorani(row)[0][0]), 6, row)
        self.assertLess(time.time() - started, 5)
        self.assertEqual(sorani("سەد و بیست و سێ"), sorani("١٢٣"))
        self.assertEqual(sorani("یەک ە ک"), sorani("يەك ە ك"))  # typed on an Arabic keyboard

    def test_badini(self):
        badini = lambda text: self.read("ku-badini", "ku", text)
        for digits, words in {"463": "چارسەد و شێست و سێ", "2024": "دوو هزار و بیست و چار", "3%": "سێ ژ سەدێ", "10ێ": "دەهێ", "١٥": "پازدە", "0.8": "سفر پوینت هەشت"}.items():
            self.assertEqual(badini(words), badini(digits), digits)
        self.assertNotEqual(badini("5"), self.read("ckb-tinyvoca", "ckb", "1"))

    def test_danish(self):
        said = lambda text: self.read("da-tinyvoca", "da", text)
        self.assertEqual(said("fem"), said("5"))
        self.assertEqual(said("femten nul fire"), said("15:04"))
        self.assertEqual(said("et hundrede og halvtreds tusinde"), said("150.000"))
        self.assertNotEqual(said("5"), said("-5"))
        self.assertEqual(said("n p"), said("np"))
        letters = "abcdefghijklmnopqrstuvwxyzæøå"
        self.assertEqual(len(letters), len({str(said(x)) for x in letters}))
        self.assertEqual(said("m"), said("M"))

    def test_bulgarian(self):
        said = lambda text: self.read("bg-glas", "bg", text)
        self.assertEqual(said("пет"), said("5"))
        self.assertNotEqual(said("5"), said("-5"))
        self.assertEqual(said("ка ка"), said("кк"))
        letters = "абвгдежзийклмнопрстуфхцчшщъьюя"
        self.assertEqual(len(letters), len({str(said(x)) for x in letters}))
        self.assertEqual(said("м"), said("М"))
        config = str(VOICES / "bg-glas/model.json")
        self.assertEqual(1, len(api.encode("fork:bg", config, "Това струва 5 млн. лв. и тежи 3 кг.", "bg", False)))

    def test_chibi_zh_short(self):
        """One or two syllables begin with a pause and end without one: written as in a sentence they were nearly silent."""
        from tvf.frontends.zh_cz.adapter import SYMBOLS
        sounds = lambda text: " ".join(SYMBOLS[i] for i in self.read("zh-chibi-zh", "zh_cz", text)[0][0][1:-1])
        for written, read in {"大": "_ d a", "我": "_ uo ? ?", "网": "_ _ u ang <sp>", "你好！": "_ n i h ao !", "天，地": "_ t ian _ d i", "我们走": "uo m en <sp> z ou _"}.items():
            self.assertEqual(read, sounds(written), written)

    def test_one_kana(self):
        from tvf.frontends.ja_ch import text
        sounds = lambda said: " ".join(text.SYMBOLS[i] for i in self.read("ja-fuuka-sin", "ja_ch", said)[0][0][1:-1])
        self.assertEqual("s u _", sounds("す"))  # not a whisper
        self.assertTrue(sounds("行きます").endswith("s U _"))

    def test_https(self):
        """Not "http" with a plural "s"."""
        readers = {"en": lambda text: api.encode("en", None, text, "en", False, False), "en_em": lambda text: self.read("en-aula-emma", "en_em", text)}
        for name, said in readers.items():
            for text in ("https", "a https link", "https colon", "ftps"):
                with self.subTest(name, text=text):
                    self.assertEqual(said(text.replace("https", "HTTPS").replace("ftps", "FTPS")), said(text))
            self.assertNotEqual(said("HTTP"), said("https"))

    def test_schemes(self):
        """In capitals, alone, or not of the web: the signs of an address are still read."""
        readers = {"en": lambda text: api.encode("en", None, text, "en", False, False), "en_em": lambda text: self.read("en-aula-emma", "en_em", text)}
        for name, said in readers.items():
            for text, same in {"Https://example.com/page": "https://example.com/page", "HTTPS://example.com": "https://example.com",
                               "open https:// now": "open https colon slash slash now", "ftp://example.com": "ftp colon slash slash example.com",
                               "720p60": "720p 60",
                               # some voices stopped before the quoted address, as if a sentence had ended
                               'the "https://" part': "the https:// part", 'the "https colon slash slash " part': "the https colon slash slash part",
                               'open "example.com", please': "open example.com, please"}.items():
                with self.subTest(name, text=text):
                    self.assertEqual(said(same), said(text))

    def test_indonesian(self):
        said = lambda text: self.read("id-tinyvoca", "id", text)
        for written, read in {"5": "lima", "21": "dua puluh satu", "150.000": "seratus lima puluh ribu", "2000000": "dua juta"}.items():
            self.assertEqual(said(read), said(written), written)
        self.assertNotEqual(said("5"), said("-5"))
        self.assertNotEqual(said("15"), said("15:04"))
        self.assertEqual(said("k k"), said("kk"))
        letters = "abcdefghijklmnopqrstuvwxyz"
        self.assertEqual(len(letters), len({str(said(x)) for x in letters}))
        self.assertEqual(said("m"), said("M"))

    def test_nepali(self):
        letters = "अआइईउऊऋएऐओऔकखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसह"
        for package, folder in (("ne-sakhiya", "ne"), ("ne-sakhiya-v2", "ne"), ("ne-sakhiya-bi", "ne_bi")):
            with self.subTest(package):
                said = lambda text: self.read(package, folder, text)
                symbols = json.loads((VOICES / package / "model.json").read_text(encoding="utf-8"))["symbols"]
                heard = lambda text: [symbols[i] for ids, stress in said(text) for i, level in zip(ids[1:-1], stress[1:-1]) if not level & 4 and symbols[i] not in ".,|?!;"]
                self.assertEqual(heard("पाँच"), heard("5"))
                self.assertEqual(heard("5"), heard("५"))
                self.assertNotEqual(said("5"), said("-5"))
                names = {x: str(heard(x)) for x in letters}
                same = [x for x in letters if list(names.values()).count(names[x]) > 1]
                self.assertLessEqual(len(same), 14, same)  # letters that sound alike in the language
                self.assertEqual(26, len({str(heard(x)) for x in "abcdefghijklmnopqrstuvwxyz"}))
                for text in ("5", "हो", "क", "a"):  # what is made and cut away stands at the ends only, and never is all there is
                    for ids, stress in said(text):
                        cut = "".join("x" if level & 4 else "." for level in stress[1:-1])
                        self.assertRegex(cut, r"^x*\.+x*$", text)

    def test_front_end_of_a_zip(self):
        """What the app finds out from model.json when a voice is imported."""
        packages = json.loads((Path(__file__).parent.parent / "app/src/main/assets/catalog.json").read_text(encoding="utf-8"))["packages"]
        for package in ("ne-sakhiya", "ne-sakhiya-v2", "ne-sakhiya-bi", "en-sakhiya", "ml-jahnavi", "zh-mili", "ru-tinyvoca", "en-k2-3481", "id-tinyvoca"):
            with self.subTest(package):
                with tempfile.TemporaryDirectory() as folder:
                    (Path(folder) / "model.json").write_bytes((VOICES / package / "model.json").read_bytes())
                    self.assertEqual(packages[package]["frontend"], api.detect(str(Path(folder) / "model.json")))

    def test_sakhiya_english(self):
        config = str(VOICES / "en-sakhiya/model.json")
        for text in ("a", "B.", "yes", "Open the menu, please.", "5"):
            plain, cut = api.encode("en", None, text, "en", True), api.encode("en", config, text, "en", True)
            for (ids, stress), (more, levels) in zip(plain, cut, strict=True):
                kept = [(i, level & 3) for i, level in zip(more[1:-1], levels[1:-1]) if not level & 4]
                self.assertEqual(list(zip(ids[1:-1], stress[1:-1])), kept, text)

    def test_thai(self):
        config = str(VOICES / "th-xajja/model.json")
        said = lambda text: self.read("th-xajja", "th", text)
        for written, read in {"5": "ห้า", "21": "ยี่สิบเอ็ด", "2000000": "สองล้าน", "๑๒": "สิบสอง", "กม.": "กิโลเมตร", "15:04": "สิบห้านาฬิกาสี่นาที", "50%": "ห้าสิบเปอร์เซ็นต์",
                              "2-3": "สองถึงสาม", "A/B": "เอทับบี", "มากๆ": "มากมาก"}.items():
            sounds = lambda text: [i for u in said(text) for i in u[0] if i > 11]
            self.assertEqual(sounds(read), sounds(written), written)
        self.assertNotEqual(said("5"), said("-5"))
        self.assertGreater(len(said("1234567890123")[0][0]), len(said("หนึ่งล้านล้าน")[0][0]))
        for letters in ("abcdefghijklmnopqrstuvwxyz", "กขฃคฅฆงจฉชซฌญฎฏฐฑฒณดตถทธนบปผฝพฟภมยรลวศษสหฬอฮะัาำิีึืุูเแโไ็่้๊๋์ๆฯ"):
            self.assertEqual(len(letters), len({str(said(x)) for x in letters}), letters)
        self.assertEqual(said("m"), said("M"))
        # what its author's program refuses is read too, and a stop after an abbreviation ends nothing
        self.assertEqual(1, len(api.encode("fork:th", config, "ดร. สมชาย อยู่ที่ จ. เชียงใหม่", "th", False)))
        self.assertEqual(sounds("ราคา 5 ขีด 3 คน"), sounds("ราคา 5-3 คน"))
        long = "วันนี้อากาศดีมากฉันจะไปเดินเล่นที่สวนสาธารณะกับเพื่อนๆแล้วเราจะกินข้าวด้วยกัน" * 8
        units = said(long)
        self.assertLessEqual(max(len(u[0]) for u in units), 150)
        self.assertEqual([i for u in units for i in u[0] if i > 11], [i for i in said(long[:len(long) // 8])[0][0] if i > 11] * 8)
        try:
            api.set_abbreviations(False)
            self.assertNotEqual(said("ดร. สมชาย"), said("ด็อกเตอร์ สมชาย"))
        finally:
            api.set_abbreviations(True)

    def test_serbian(self):
        from tvf.frontends.small import SYMBOLS
        config = str(VOICES / "sr-small/model.json")
        said = lambda text: self.read("sr-small", "sr", text)
        sounds = lambda text: " ".join("".join(SYMBOLS[i] for i in ids[1:-1]) for ids, _ in said(text)).replace("<sp>", " ")
        for written, read in {"5": "pet", "-5": "minus pet", "15:04": "petnaest nula četiri", "21 km": "dvadeset jedan kilometar", "2 s": "dve sekunde", "1.234,5": "hiljadu dvesta trideset četiri zarez pet",
                              "24. decembra 2026. godine": "dvadeset četvrtog decembra dve hiljade dvadeset šeste godine", "kk": "ka ka", "TV": "te ve", "2000000": "dva miliona",
                              "C++": "ce plus plus", "Љубав и џем": "Ljubav i džem", "ЊЕГОШ": "Njegoš", "itd.": "i tako dalje.", "a.rs": "a tačka er es", "2-3 puta": "dva do tri puta", "3000": "tri hiljade"}.items():
            self.assertEqual(said(read), said(written), written)
        self.assertEqual("injektsija.", sounds("инјекција."))
        self.assertEqual("koɲ.", sounds("konj."))
        self.assertEqual("tsr̩kva pr̩st radio.", sounds("crkva prst radio."))
        self.assertIn(9, said("Srbija")[0][1] + said("dobar")[0][1])  # accents are found
        self.assertEqual(1, len(api.encode("fork:sr", config, "Dr. Jovan živi u ul. Kneza Miloša br. 5 od 24. decembra.", "sr", False)))
        for letters in ("abcčćdđefghijklmnoprsštuvzžqwxy", "абвгдђежзијклљмнњопрстћуфхцчџш"):
            self.assertEqual(len(letters), len({str(said(x)) for x in letters}), letters)
        self.assertEqual(said("m"), said("М"))
        self.assertEqual(said("b"), said("б"))
        try:
            api.set_abbreviations(False)
            self.assertEqual(said("pet ka em"), said("5 km"))
            self.assertEqual(said("pet odsto"), said("5%"))
        finally:
            api.set_abbreviations(True)

    def test_small_tts(self):
        """The other languages of its model, and Gapiring: the sounds of front ends that were there, by this model's names."""
        from tvf import frontends
        from tvf.frontends.small import SYMBOLS
        for language, folder, wanted in (
                ("es", "es_sm", {"hola": "ola", "zapato": "θapato", "calle": "kaʎe", "guerra, vergüenza": "ɡera,beɾɡwenθa", "huevo": "webo"}),
                ("fr", "fr_sm", {"huit": "ɥit", "la nuit": "la nɥi", "les amis": "lez ami", "cruel": "kʁyɛl"}),
                ("de", "de_sm", {"Pferd": "pfeːɐt", "Zeit": "tsaɪt", "lesen": "leːzən"}),
                ("zh", "zh_sm", {"北京": "peitɕiŋ", "你好吗？": "nixauma?", "四十": "sɨʂɨ"}),
                ("ar", "ar_sm", {"كِتَاب": "kitaːb", "مُدَرِّس": "mudarris"})):
            whole = lambda text: self.read(f"{language}-small", folder, text)
            said = lambda text: " ".join("".join(SYMBOLS[i] for i in ids[1:-1]) for ids, _ in whole(text)).replace("<sp>", " ")
            for written, sounds in wanted.items():
                with self.subTest(written):
                    self.assertEqual(sounds, said(written).rstrip("."))
            letters = dict(es="abcdefghijklmnñopqrstuvwxyz", fr="abcdefghijklmnopqrstuvwxyz", de="abcdefghijklmnopqrstuvwxyzäöüß", zh="ABCDEFGHIJKLMNOPQRSTUVWXYZ", ar="".join(LETTERS))[language]
            with self.subTest(language):
                self.assertEqual([], [x for x in letters if [str(whole(y)) for y in letters].count(str(whole(x))) > 1])
        russian = lambda text: "".join(SYMBOLS[i] + "ˈ" * s for unit in api.encode("ru", str(VOICES / "ru-small/model.json"), text, "ru", False) for i, s in zip(unit[0][1:-1], unit[1][1:-1])).replace("<sp>", " ")
        for written, sounds in {"вода": "vɐdaˈ", "сегодня": "sʲɪvoˈdɲə", "что": "ʂtoˈ", "ничего": "ɲitɕɪvoˈ", "много": "mnoˈɡə", "учиться": "utɕiˈtsə", "просьба": "proˈzʲbə", "друг": "druˈk",
                                "жизнь": "ʐɨˈzɲ", "семья": "sʲɪmʲjaˈ", "ёлка": "joˈlkə", "счастье": "ɕaˈstʲjɪ", "отдых": "oˈddɨx"}.items():
            with self.subTest(written):
                self.assertEqual(sounds + ".", russian(written))
        said = lambda text: self.read("uz-gapiring", "uz_ga", text)
        self.assertEqual(said("besh"), said("5"))
        self.assertNotEqual(said("5"), said("-5"))
        letters = "abdefghijklmnopqrstuvxyz"
        self.assertEqual(len(letters), len({str(said(x)) for x in letters}))
        self.assertEqual("o'g'il shahar choy tong.", " ".join("".join(frontends.load("uz_ga").SYMBOLS[i] for i in ids[1:-1]) for ids, _ in said("O‘g‘il shahar choy tong")).replace("<sp>", " "))

    def test_finnish(self):
        said = lambda text: self.read("fi-tinyvoca-neural", "fi", text)
        self.assertEqual(len(said("viisi")[0][0]), len(said("5")[0][0]))
        self.assertNotEqual(said("5"), said("-5"))
        self.assertEqual([x for x in said("n p")[0][0] if x != 3], said("np")[0][0])  # 3: the space
        letters = "abcdefghijklmnopqrstuvwxyzåäö"
        self.assertEqual(len(letters), len({str(said(x)) for x in letters}))
        self.assertEqual(said("m"), said("M"))

    def test_small_indian_voices(self):
        for code, letters, five, digits in (("bn", "অআইঈউঊঋএঐওঔকখগঘঙচছজঝঞটঠডঢণতথদধনপফবভমযরলশষসহ", "পাঁচ", "৫"), ("gu", "અઆઇઈઉઊએઐઓઔકખગઘચછજઝટઠડઢણતથદધનપફબભમયરલવશસહળ", "પાંચ", "૫"),
                                            ("hi", "अआइईउऊएऐओऔकखगघचछजझटठडढणतथदधनपफबभमयरलवशसह", "पाँच", "५"), ("ml", "അആഇഈഉഊഎഏഐഒഓഔകഖഗഘങചഛജഝഞടഠഡഢണതഥദധനപഫബഭമയരലവശഷസഹളഴറ", "അഞ്ച്", "൫"),
                                            ("ml_ja", "അആഇഈഉഊഎഏഐഒഓഔകഖഗഘങചഛജഝഞടഠഡഢണതഥദധനപഫബഭമയരലവശഷസഹളഴറ", "അഞ്ച്", "൫")):
            with self.subTest(language=code):
                said = lambda text: self.read("ml-jahnavi", code, text) if code == "ml_ja" else self.read(f"{code}-hansda", f"{code}_ha", text)
                self.assertEqual(said(five), said("5"))
                self.assertEqual(said("5"), said(digits))
                self.assertNotEqual(said("5"), said("-5"))
                names = {x: str(said(x)) for x in letters}
                same = [x for x in letters if list(names.values()).count(names[x]) > 1]
                self.assertLessEqual(len(same), 8, same)  # letters that sound alike in the language

    def test_arabic_without_end(self):
        """One letter over and over, and a number longer than the program that adds the vowels can take."""
        for text in ("ا" * 60, "س" * 150, "1234567890" * 30):
            self.assertTrue(self.read("ar-tinyvoca", "ar", text), text[:10])

    def test_aula(self):
        from tvf.frontends.aula import SYMBOLS
        voices = {"en_em": "en-aula-emma", "en_au": "en-aula-george", "es_au": "es-aula", "pt_au": "pt-aula"}
        for folder, wanted in {
                "en_em": {"b": "bˈiː.", "a": "ˈA.", "xt": "ˌɛkstˈiː.", "the apple": "ði ˈapᵊl.", "Read it": "ɹˈiːd ɪt.", "C++": "sˈiː plˈʌs plˈʌs."},
                "en_au": {"b": "bˈiː.", "a": "ˈeɪ.", "xt": "ˌɛkstˈiː.", "the apple": "ði ˈæpəl.", "I read it yesterday": "aɪ ɹˈɛd ɪt jˈɛstədˌeɪ.",
                          "one last example": "wˈʌn lˈɑːst ɪɡzˈɑːmpəl.", "a_b": "ˈeɪ bˈiː."},
                "es_au": {"b": "bˈe.", "ñ": "ˈeɲe.", "a": "ˈa.", "TV": "tˈe ˈube.", "de la calle": "de la kˈaʝe.", "C++": "sˈe mˈas mˈas.", "vitamina A": "bitamˈina ˈa."},
                "pt_au": {"b": "bˈe.", "a": "ˈa.", "TV": "tˌevˈe.", "as amigas": "az ɐmˈiɡɐs.", "cafezinho": "kafˌɛzˈiɲʊ.", "C++": "sˈe mˈajz mˈajs."}}.items():
            with self.subTest(folder):
                said = lambda text: " ".join("".join(SYMBOLS[i] for i in ids[1:-1]) for ids, _ in self.read(voices[folder], folder, text))
                for written, sounds in wanted.items():
                    self.assertEqual(sounds, said(written), written)
                letters = "abcdefghijklmnopqrstuvwxyz"
                same = [x for x in letters if [said(y) for y in letters].count(said(x)) > 1]
                self.assertEqual([], same)
                self.assertNotEqual(said("5"), said("-5"))
                self.assertEqual(said("m"), said("M"))

    def test_fraunhofer(self):
        said = lambda text: self.read("de-fraunhofer", "de_fr", text)
        self.assertEqual(said("fünf"), said("5"))
        self.assertEqual(said("fünfzehn Uhr vier"), said("15:04 Uhr"))
        self.assertNotEqual(said("5"), said("-5"))
        self.assertEqual(said("n p"), said("np"))
        self.assertEqual(said("so, gut"), said("so (gut"))
        self.assertEqual(said("gut"), said("„gut“"))
        self.assertEqual(said("Strasse"), said("Straße"))
        letters = "bcdefghijklmnopqrstuvwxyzößü"  # "a" is a word too, and "ä" sounds like "e" in this model
        self.assertEqual(len(letters), len({str(said(x)) for x in letters}))

    def test_japanese(self):
        for package, folder in (("ja-chibi", "ja_ch"), ("ja-gachimoto", "ja_ga"), ("ja-jvnv-f1", "ja_ms")):
            with self.subTest(package):
                self.japanese(lambda text: self.read(package, folder, text))

    def japanese(self, said):
        self.assertEqual(said("百二十三"), said("123"))
        self.assertEqual(said("203"), said("0203"[1:]))
        self.assertEqual(said("1234567"), said("1,234,567"))
        self.assertEqual(said("十五 ゼロ四"), said("15:04"))
        self.assertNotEqual(said("5"), said("-5"))
        self.assertEqual(said("エックスティー"), said("xt"))
        self.assertEqual(said("ちょうおん"), said("ー"))
        self.assertEqual(said("か"), said("カ"))
        self.assertTrue(said("っ、ー、か"))
        kana = "あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわんがぎぐげござずぜぞだでどばびぶべぼぱぴぷぺぽ"
        self.assertEqual(len(kana), len({str(said(x)) for x in kana}))

    def test_indian_languages(self):
        """Numbers, addresses and endings, each as the words they are read with."""
        for language, five, address in (("ta", ("5க்கு", "ஐந்துக்கு"), "கோலன் ஸ்லாஷ் ஸ்லாஷ்"), ("kn", ("5ಕ್ಕೆ", "ಐದುಕ್ಕೆ"), "ಕೋಲನ್ ಸ್ಲ್ಯಾಶ್ ಸ್ಲ್ಯಾಶ್"),
                                        ("mr", ("5वा", "पाचवा"), "कोलन स्लॅश् स्लॅश्"), ("pa", ("5ਵਾਂ", "ਪੰਜਵਾਂ"), "ਕੋਲਨ ਸਲੈਸ਼ ਸਲੈਸ਼"),
                                        ("or", ("୫ଟି", "ପାଞ୍ଚଟି"), "କୋଲନ୍ ସ୍ଲାସ୍ ସ୍ଲାସ୍"), ("sd", ("5", "पंज"), "कोलन स्लैश स्लैश"), ("mni", ("꯵", "ꯃꯉꯥ"), "ꯀꯣꯂꯟ ꯁ꯭ꯂꯦꯁ ꯁ꯭ꯂꯦꯁ")):
            with self.subTest(language):
                def said(text):
                    return self.read(f"{language}-indic", language, text)
                self.assertEqual(said(five[1]), said(five[0]))
                self.assertEqual(said(f"https {address} b"), said("https://b"))
                self.assertEqual(said("0 1 2 3"), said("0123"))
                self.assertEqual(said("150000"), said("1,50,000"))
                self.assertEqual(said("15 0 4"), said("15:04"))
                self.assertNotEqual(said("5"), said("-5"))
                self.assertEqual(said("hello"), said("hello Привет"))  # another alphabet is left out



class RussianAsWritten(unittest.TestCase):
    """Abbreviations "as written": letters, not the words they stand for; signs keep their words."""

    def tearDown(self):
        api.set_abbreviations(True)

    def said(self, text):
        return " | ".join(api._frontend("ru", None).sentences(text)).replace("+", "")

    def test_as_written(self):
        api.set_abbreviations(False)
        for text, wanted in {
            "5г.": "пять гэ.", "5 г": "пять гэ.", "5 кг": "пять ка гэ.", "10 км/ч": "десять ка эм че.", "5 руб.": "пять руб.",
            "5 тыс.": "пять тыс.", "2026 г.": "две тысячи двадцать шесть гэ.", "XX в.": "двадцатый вэ.", "5 мин": "пять мин.",
            "кг": "ка гэ.", "г.": "гэ.", "стр. 5": "эс тэ эр пять.", "5 м²": "пять эм в квадрате.", "5 с половиной": "пять с половиной.",
            "5%": "пять процентов.", "20 °C": "двадцать градусов Цельсия.", "5-й": "пятый.",
            "дом 5б": "дом пять бэ.", "кабинет б12": "кабинет бэ двенадцать.", "а1": "а один.", "в 5 с другом": "в пять с другом.",
        }.items():
            with self.subTest(text):
                self.assertEqual(self.said(text), wanted)

    @unittest.skipUnless((VOICES / "ru-vanya-f1/model.json").exists(), "no ru-vanya-f1")
    def test_numbers_of_tiny_vanya(self):
        """Its own front end reads "5-й" as "пять и краткое" and "5 000" as "пять ноль ноль ноль"."""
        config = str(VOICES / "ru-vanya-f1/model.json")
        read = lambda text: [ids for ids, _ in api.encode("vanya", config, text, "ru", False, False)]
        for text, words in {"5-й дом": "пятый дом", "5 000 руб.": "пять тысяч рублей", "5 кг": "пять килограммов", "№5": "номер пять", "50 м²": "пятьдесят квадратных метров"}.items():
            with self.subTest(text):
                self.assertEqual(read(words), read(text))

    def test_spellings_that_were_taken_apart(self):
        for text, wanted, written in (
            ("5 000,00 руб.", "пять тысяч рублей ноль копеек.", "пять тысяч руб."), ("12 500,50 руб.", "двенадцать тысяч пятьсот рублей пятьдесят копеек.", None),
            ("$1,234.00", "тысяча двести тридцать четыре доллара ноль центов.", None), ("7 000,00 рублей", "семь тысяч рублей.", "семь тысяч рублей."),
            ("№5", "номер пять.", "номер пять."), ("1ый", "первый.", "первый."), ("21ая", "двадцать первая.", None), ("5й", "пятый.", None), ("8ми", "восьми.", None),
            ("50 м²", "пятьдесят квадратных метров.", "пятьдесят эм в квадрате."), ("50 м2", "пятьдесят квадратных метров.", None), ("м²", "квадратных метров.", "эм в квадрате."),
            ("цена за м²", "цена за квадратный метр.", None), ("встреча в\u2060", "встреча в.", "встреча в."), ("к\u2060", "к.", "к."), ("буква в", "буква вэ.", "буква вэ."),
        ):
            for expand, said in ((True, wanted), (False, written)):
                if said:
                    with self.subTest(text, expand=expand):
                        api.set_abbreviations(expand)
                        self.assertEqual(self.said(text), said)

    def test_words_stay_whole(self):
        """A stress mark after the first letter ("д+ом") must not cut it off."""
        words = "дом год метров литров тонн город рублей долларов человек"
        for on in (True, False):
            api.set_abbreviations(on)
            self.assertEqual(self.said(words), words + ".")

    def test_beside_a_number_of_another_voice(self):
        """What is left of "5-й", "x = 5" and "5 Ω" when the number is read by the voice for numbers."""
        for text, wanted in {"-й": "и краткое.", "-го мая": "го мая.", "x =": "икс равно.", "x-": "икс минус.", "- x": "минус икс.", "- а вот": "— а вот.",
                             "х^": "икс в степени.", "\u2126": "ом.", "\u03a9": "омега.", "\u03bcm": "микро эм."}.items():
            with self.subTest(text):
                self.assertEqual(self.said(api.say_formulas(text, "ru")), wanted)
        for text, wanted in {"x =": "x equals", "x - ": "x minus", "x^": "x to the power of", "\u03bcm": "micro meters", "\u2126": "ohms", "th": "th", "a -": "a -"}.items():
            with self.subTest(text):
                self.assertEqual(" ".join(api.say_formulas(text, "en").split()), wanted)

    def test_expanded_again(self):
        api.set_abbreviations(False)
        self.said("5г.")
        api.set_abbreviations(True)
        self.assertEqual(self.said("5г."), "пять граммов.")
        self.assertEqual(self.said("ул. Ленина, д. 5"), "улица Ленина, дом пять.")


class ChineseWords(unittest.TestCase):
    def test_sounds_that_depend_on_the_word(self):
        from tvf import frontends
        text = frontends.load("zh_mi")
        def read(said):
            phones = text.phonemize(said)
            return "".join(text.SYMBOLS[i] + (f"{tone} " if tone else "") for i, tone in zip(phones.ids, phones.stress) if not text.SYMBOLS[i].startswith(("<", "#")))
        for said, sounds in {"长时间": "chang2 shir2 jian1", "校长": "xiao4 zhang3", "检察长": "jian3 cha2 zhang3", "很多长辈": "hen3 duo1 zhang3 bei4", "两只猫": "liang3 zhir1 mao1",
                             "青藏": "qing1 zang4", "他认真地工作": "ta1 ren4 zhen1 de5 gong1 zuo4", "这块地很大": "zhe4 kuai4 di4 hen3 da4"}.items():
            self.assertEqual(sounds, read(said).strip(), said)

class JoinedNumbers(unittest.TestCase):
    def test_a_word_and_a_number_without_a_space(self):
        """"Rooms115" is not a code: its number is an amount, as in "Rooms 115"."""
        for joined, apart in {"Rooms115": "Rooms 115", "The number of trees is1547": "The number of trees is 1547", "115rooms": "115 rooms", "Комната115": "Комната 115"}.items():
            self.assertEqual(apart, api._apart(joined, lambda word: word == "is"), joined)
        for code in ["B737", "SHA256", "sha256", "mp3", "x1000", "https://a.org/page1234", "file1234.txt", "page100-200", "Room12", "sin360", "user_1234", "is1547"]:
            self.assertEqual(code, api._apart(code, lambda word: word == "sin"), code)

    def test_heard(self):
        api.set_dictionary(str(VOICES / "en-phonemizer/phonemizer"))
        read = lambda text: api.encode("en", None, text, "en", False, False)
        self.assertEqual(read("Rooms 115"), read("Rooms115"))
        self.assertEqual(read("is 1547"), read("is1547"))
        self.assertNotEqual(read("B 737"), read("Bank737"))


class ThaiSpellings(unittest.TestCase):
    def test_words_as_they_are_spoken(self):
        from tvf.frontends.th.spoken import spoken
        for text, said in {"เขาไปไหม": "เค้าไปมั้ย", "ฉันชอบผ้าไหม": "ชั้นชอบผ้าไหม", "ดิฉันขึ้นภูเขา": "ดิฉันขึ้นภูเขา"}.items():
            self.assertEqual(said, spoken(text), text)

if __name__ == "__main__":
    unittest.main()
