"""Letters of the Arabic alphabet are said by name when they stand alone, as when one types.

    TVF_ESPEAK_LIB=/path/to/libespeak-ng.so python3 tests/test_letters.py VOICES

VOICES as in test_frontends.py; needs the same things. A language without its package is skipped."""
import sys
import unittest
from pathlib import Path

import onnxruntime  # noqa: F401  the real one, before the Android stand-in in python/ is found

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app/src/main/python"))
from tvf import api, arabic  # noqa: E402

VOICES = Path(sys.argv.pop(1))
LETTERS = [chr(c) for c in [*range(0x621, 0x63B), *range(0x641, 0x64B)]]


class Letters(unittest.TestCase):
    def setUp(self):
        api.set_dictionary(str(VOICES / "en-phonemizer/phonemizer"))

    def read(self, package, language, text):
        config = VOICES / package / "model.json"
        if not config.exists():
            self.skipTest(package)
        return api.encode("fork:" + language, str(config), text, language, False, True)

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

    def test_persian_and_urdu(self):
        for language, package, more in (("fa", "fa-ava", "پچژگکی"), ("ur", "ur-tinyvoca", "پٹچڈڑژگکںہھیے")):
            with self.subTest(language):
                for letter in [*LETTERS, *more]:
                    ids = self.read(package, language, letter)[0][0]
                    self.assertGreaterEqual(len(ids), 3 if letter == "آ" else 4, letter)  # Persian: "â"


if __name__ == "__main__":
    unittest.main()
