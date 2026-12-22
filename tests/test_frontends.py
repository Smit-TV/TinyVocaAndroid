"""No front end may leave out part of a text: each word has to give sounds, alone and in its sentence.

    TVF_ESPEAK_LIB=/path/to/libespeak-ng.so python3 tests/test_frontends.py VOICES [package ...]

VOICES holds the unpacked voice packages (<id>/model.json, and en-phonemizer, ar-diacritizer, he-g2p, fa-g2p);
a package that is not there is reported as skipped. Needs Python 3.14 with numpy (and onnxruntime for Arabic,
Hebrew and Persian). Korean and Japanese run in Android's JavaScript sandbox and are tested on the phone
(NothingSkippedTest). The texts are the app's own, in all its languages, and the hard cases below."""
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
}
# Alphabets these front ends do not read; the app writes such words in the voice's own (Transliteration.kt), and
# api.unread has to name them.
LATIN_IS_FOREIGN = {"ar", "fa", "he", "hi", "ur"}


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
        sys.path.insert(0, str(ROOT / "app/src/main/python"))
        from tvf import api
        cls.api = api
        api.set_dictionary(str(cls.voices / "en-phonemizer/phonemizer"))

    def test_every_word_gives_sounds(self):
        for pid, p in CATALOG.items():
            kind = p.get("frontend") or "en"
            if "voices" not in p or kind in ("fork:ko", "fork:ja") or (self.only and pid not in self.only):
                continue
            with self.subTest(package=pid):
                config = self.voices / pid / "model.json"
                if not config.exists() and kind.startswith(("fork:", "vanya")):
                    self.skipTest("not in the voices folder")
                self.check(pid, kind, str(config) if config.exists() else None, p["language"])

    def check(self, pid, kind, config, language):
        start, words, lost = time.time(), 0, {}
        lines = texts(language)
        lines = lines[-12:] + lines[:-12]
        for text in lines:
            if time.time() - start > self.seconds:
                print(f"{pid}: stopped after {self.seconds} s")
                break
            parts = [w for w in text.split() if any(c.isalnum() for c in w)]
            foreign = [w for w in parts if language not in ("ru", "kk") and any(0x400 <= ord(c) < 0x530 for c in w)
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
                    max(1, len(re.sub(r"\W|\d", "", w))) * (0.3 if language in ("ar", "fa", "he", "ur", "zh", "hi", "gu", "te", "si") else 0.6) for w in known.split()):
                lost[known] = "too few sounds"
        print(f"{pid}: {words} words, {len(lost)} lost", flush=True)
        self.assertEqual({}, lost)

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
