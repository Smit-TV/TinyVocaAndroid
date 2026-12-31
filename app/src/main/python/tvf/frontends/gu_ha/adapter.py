"""Tiny Voca Fast for Android: the very small Gujarati voice of Tamal Hansda (see ../hansda), its numbers by the rules of ../gu."""
import json
from pathlib import Path

from tvf.frontends import hansda
from tvf.frontends.hansda import NothingToPronounce  # noqa: F401
from tvf.frontends.gu.adapter import LETTERS  # noqa: F401
from tvf.frontends.gu.gujarati_voca.numbers import expand_numbers
from tvf.frontends.gu.gujarati_voca.phonemizer import expand_abbreviations

SYMBOLS = hansda.SPECIALS + hansda.PUNCTUATION + tuple(json.loads((Path(hansda.__file__).parent / "sounds.json").read_text(encoding="utf-8"))["gu"])
_SIGNS = {".": "ડોટ", "/": "સ્લેશ", "@": "એટ", "-": "હાઇફન", "_": "અન્ડરસ્કોર", ":": "કોલન", "?": "પ્રશ્નચિહ્ન", "=": "બરાબર", "&": "અને", "%": "ટકા",
          "#": "હેશ", "+": "વત્તા", "~": "ટિલ્ડ", "<": "નાનું", ">": "મોટું", "*": "સ્ટાર"}
_reader = hansda.espeak_reader("gu", SYMBOLS)


def frontend_fingerprint():
    return hansda.fingerprint(SYMBOLS)


def phonemize(text):
    text = text.replace("\u0abc", "")  # eSpeak would say the name of the dot
    return _reader.phonemize(hansda.plain_signs(expand_numbers(expand_abbreviations(hansda.before(text, _SIGNS, "માઇનસ"))), _SIGNS))
