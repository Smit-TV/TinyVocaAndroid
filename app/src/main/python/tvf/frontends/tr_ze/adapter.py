"""Tiny Voca Fast for Android: what api.py needs of zerre-tts, whose published files (text.py, lang/) are next to this one.
Numbers, dates and short forms are written out by the rules of the other Turkish voice (../tr/tr_normalize.py)."""
import re
import unicodedata

from tvf.frontends.tr.tr_normalize import normalize

from . import text as zerre
from .text import NothingToPronounce, SYMBOLS, frontend_fingerprint  # noqa: F401

LETTERS = {"q": "kü", "w": "çift ve", "x": "iks"}  # eSpeak NG names the others
_PLAIN = {"ł": "l", "đ": "d", "ø": "ö", "æ": "e", "œ": "ö", "ß": "ss", "ð": "d", "þ": "t", "ə": "e"}
_SIGNS = {"/": "eğik çizgi", "@": "et", "_": "alt çizgi", "=": "eşittir", "&": "ve", "#": "kare", "+": "artı", "~": "tilde"}


_TITLES = {"Dr": "Doktor", "Prof": "Profesör", "Doç": "Doçent", "Av": "Avukat", "Sn": "Sayın", "Yrd": "Yardımcı", "Uzm": "Uzman"}


def in_full(text):
    """"Dr. Yılmaz" in words, so that the text is not split after the stop."""
    return re.sub(r"\b(" + "|".join(_TITLES) + r")\.(?=\s+\S)", lambda m: _TITLES[m.group(1)], text)


def _letter(c):
    """Letters of other Latin alphabets without their marks: eSpeak NG names the mark."""
    if c.isascii() or not c.isalpha() or c in "çğıöşüâîûÇĞİÖŞÜÂÎÛ":
        return c
    plain = _PLAIN.get(c.lower()) or "".join(b for b in unicodedata.normalize("NFKD", c) if not unicodedata.combining(b))
    return plain if plain.isascii() or plain in "ö" else c


def phonemize(text):
    text = normalize("".join(map(_letter, unicodedata.normalize("NFC", text))))
    text = re.sub(r"(?<=[^\W\d_])\.(?=[^\W\d_]{2})", " nokta ", text)  # an address: example.com
    text = re.sub("[/@_=&#+~]", lambda m: f" {_SIGNS[m.group(0)]} ", text)
    return zerre.phonemize(text)
