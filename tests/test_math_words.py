"""Mathematics in the languages other than English (tvf/math_words.py). python3 tests/test_math_words.py [VOICES]
With VOICES (as in test_frontends.py) every front end is asked too whether it has sounds for the words."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOICES = Path(sys.argv.pop(1)) if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else None
if VOICES:
    import onnxruntime  # noqa: F401  the real one, before the Android stand-in in python/ is found
sys.path[:0] = [str(ROOT / "app/src/main/python"), str(ROOT / "scripts")]
from tvf import formulas, greek, math_words  # noqa: E402

SAID = {
    "7x + 3 = 10": "7 икс плюс 3 равно 10",
    "Решите 2х + 3 = 7": "Решите 2 икс плюс 3 равно 7",
    "x² - 5x + 6 = 0": "икс в квадрате минус 5 икс плюс 6 равно 0",
    "√16 = 4": "корень из 16 равно 4",
    "5! = 120": "5 факториал равно 120",
    "10 / 2 = 5": "10 разделить на 2 равно 5",
    "15 - 7 = 8": "15 минус 7 равно 8",
    "y = sin x - cos 2x": "игрек равно синус икс минус косинус 2 икс",
    "2^10 ≥ 1000": "2 в степени 10 больше или равно 1000",
    "|x - 3| = 5": "модуль икс минус 3 равно 5",
    "S = πr²": "эс равно пи эр в квадрате",
    "π ≈ 3,14": "пи приблизительно равно 3,14",
}
#: pi is a letter of Greek words too, and the raised dot is the Greek semicolon
GREEK = {
    "4 + π = 7": "4 συν πι ίσον 7",
    "2 · π": "2 επί πι",
    "S = πr²": "S ίσον πι r στο τετράγωνο",
    "όπου π ≈ 3,14": "όπου πι περίπου ίσο με 3,14",
    "5 παιδιά + 3 = 8": "5 παιδιά συν 3 ίσον 8",
    "π.χ. 5 + 3 = 8": "π.χ. 5 συν 3 ίσον 8",
    "ο πατέρας πίνει νερό": "ο πατέρας πίνει νερό",
    "Ήρθε· έφυγε": "Ήρθε· έφυγε",
}
LETTERS = {"ru": "7 икс плюс 3 игрек равно 24", "be": "7 ікс плюс 3 ігрэк роўна 24", "kk": "7 икс плюс 3 игрек тең 24", "ur": "7 ایکس جمع 3 وائی برابر 24"}
#: nothing here is mathematics
UNTOUCHED = ["Москва - Париж", "10-15 км/ч", "и/или", "2024-11-15", "+7 900 123-45-67", "C++ < Java", "логин = пароль", "Это верно - да", "1/2 стакана",
             "https://example.org/a=b", "Скидка 5 - 10%", "A/B-тест", "5 км²", "файл_1-2.txt", "**важно**", "a@b.ru", "<b>текст</b>", "--- 5 ---", "Он сказал: 5!"]


class MathWords(unittest.TestCase):
    def test_russian(self):
        for text, said in SAID.items():
            self.assertEqual(said, math_words.said(text, "ru"), text)

    def test_greek(self):
        for text, said in GREEK.items():
            self.assertEqual(said, math_words.said(text, "el"), text)

    def test_letters_have_names(self):
        for language, names in math_words.LETTERS.items():
            self.assertEqual(26, len(names), language)
        for language, said in LETTERS.items():
            self.assertEqual(said, math_words.said("7x + 3y = 24", language))

    def test_other_text_is_left(self):
        for text in UNTOUCHED:
            for language in math_words.WORDS:
                self.assertEqual(text, math_words.said(text, language))

    def test_table(self):
        for language, words in math_words.WORDS.items():
            for key in ("plus", "minus", "times", "divided", "equals"):
                self.assertTrue(words[key], (language, key))
            for key in ("power", "absolute", "base"):
                self.assertTrue(not words[key] or "{}" in words[key], (language, key))
            self.assertNotIn("=", math_words.said("7x + 3 = 10 / 2", language))

    def test_greek_letters_have_names(self):
        self.assertEqual(set(math_words.WORDS) - {"el"} | {"en"}, set(greek.NAMES))
        for text, said in {"α + β": "альфа плюс бета", "sin α = 1": "синус альфа равно 1", "угол α": "угол альфа", "α²": "альфа в квадрате",
                           "Δt = 5": "дельта тэ равно 5", "2α": "2 альфа", "β2": "бета 2", "TNF-α": "TNF-альфа"}.items():
            self.assertTrue(" ".join(math_words.said(text, "ru").split()).startswith(said), (text, math_words.said(text, "ru")))
        for text, said in {"α² = 5": "alpha squared equals 5", "2α + 3": "2 alpha plus 3", "the angle α": "the angle alpha", "z = α y": "z equals alpha y"}.items():
            self.assertEqual(said, " ".join(formulas.said(text).split()))
        for text in ("καλημέρα", "ο λόγος α", "https://a.example/α"):  # words, units, addresses
            self.assertEqual(text, math_words.said(text, "ru"))
            self.assertEqual(text, formulas.said(text))
        self.assertEqual("α", math_words.said("α", "el"))
        self.assertEqual(set(greek.NAMES), set(greek.UNITS))
        for text, said in {"5 Ω": "5 ом", "5Ω": "5 ом", "10 kΩ": "10 кило ом", "2 МОм": "2 МОм", "3 MΩ": "3 мега ом", "4 \u2126": "4 ом", "5 μΩ": "5 микро ом",
                           "5 μm": "5 микро m", "7 \u00b5g": "7 микро g", "Ω = 5": "омега равно 5"}.items():
            self.assertEqual(said, " ".join(math_words.said(text, "ru").split()), text)
        for text, said in {"5 Ω": "5 ohms", "1 Ω": "1 ohm", "4.7 kΩ": "4.7 kilo ohms", "5 μm": "5 μm", "11 Ω": "11 ohms"}.items():
            self.assertEqual(said, " ".join(formulas.said(text).split()), text)
        self.assertEqual("5 Ω", math_words.said("5 Ω", "el"))
        for language, names in greek.NAMES.items():
            self.assertFalse(any("α" <= c <= "ω" for name in names.values() for c in name), language)

    @unittest.skipUnless(VOICES, "no voices given")
    def test_every_front_end_says_the_words(self):
        import json
        from tvf import api, js
        import js_in_node
        js.run = js_in_node.run
        api.set_dictionary(str(VOICES / "en-phonemizer/phonemizer"))
        catalog = json.loads((ROOT / "app/src/main/assets/catalog.json").read_text())["packages"]
        done, silent = set(), []
        for ident, p in catalog.items():
            kind, language = p.get("frontend"), p["language"]
            if not kind or language == "en" or kind in done or not (VOICES / ident).exists():
                continue
            done.add(kind)
            size = lambda text: sum(len(ids) for ids, _ in api.encode(kind, str(VOICES / ident / "model.json"), text, language, True))
            few = size("5 5")
            for key, word in math_words.WORDS[language].items():
                if word and size(f"5 {word.format(3) if '{}' in word else word} 5") <= few:
                    silent.append((kind, key, word))
            for name in [*greek.NAMES.get(language, {}).values(), *greek.UNITS.get(language, [])]:
                if size(f"5 {name} 5") <= few:
                    silent.append((kind, name))
            for letter in "xyz":
                if size(math_words.said(f"5{letter} + 3 = 7", language)) <= size(math_words.said("5 + 3 = 7", language)):
                    silent.append((kind, letter))
        self.assertGreater(len(done), 80)
        self.assertEqual([], silent)


unittest.main()
