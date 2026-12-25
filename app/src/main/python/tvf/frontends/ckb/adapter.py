"""Tiny Voca Fast for Android: Sorani for Homam TTS v2.1 (Ayoob Nazi, CC BY-SA 4.0), which reads letters. See ../kurdish."""
import re
from types import SimpleNamespace

from tvf.frontends import kurdish
from tvf.frontends.kurdish import NothingToPronounce, SYMBOLS  # noqa: F401

_words = kurdish.Words(kurdish.SORANI, lambda c: "\u0600" <= c <= "\u06ff" and c.isalpha())
LETTERS = {"ا": "ئەلف", "ئ": "هەمزە", "ب": "بێ", "پ": "پێ", "ت": "تێ", "ث": "سێ", "ج": "جیم", "چ": "چیم", "ح": "حێ", "خ": "خێ", "د": "داڵ", "ر": "ڕێ",
           "ڕ": "ڕێی گەورە", "ز": "زێ", "ژ": "ژێ", "س": "سین", "ش": "شین", "ص": "ساد", "ض": "زاد", "ط": "تا", "ظ": "زا", "ذ": "زاڵ", "ع": "عەین", "غ": "غەین", "ف": "فێ",
           "ڤ": "ڤێ", "ق": "قاف", "ک": "کاف", "ك": "کاف", "گ": "گاف", "ل": "لام", "ڵ": "لامی گەورە", "م": "میم", "ن": "نوون", "ه": "هێ", "و": "واو", "ۆ": "ئۆ",
           "ی": "یێ", "ي": "یێ", "ێ": "ئێ", "ە": "ئە"}


def frontend_fingerprint():
    return "homam-kurdish/ckb"


def expand(on):
    """Settings > Reading text > Abbreviations: in full, or as written."""
    _words.full = on


def phonemize(text):
    text = _words("".join(map(kurdish.plain_latin, text)))
    ids = kurdish.arabic_ids(re.sub("[A-Za-z]+(?:['’][A-Za-z]+)?", lambda m: f" {kurdish.english(m.group())} ", text))
    return SimpleNamespace(ids=ids, stress=[0] * len(ids))
