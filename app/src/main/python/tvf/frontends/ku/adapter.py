"""Tiny Voca Fast for Android: Badini (Northern Kurdish of Duhok, in Arabic letters) for our own Tiny Voca voices: the front end of Sorani
(../ckb) with Badini numbers and sounds. The voices were trained with these rules: do not change them without training again."""
import re
import unicodedata

from tvf import frontends
from tvf.frontends import kurdish

_sorani = frontends.load("ckb")
SYMBOLS, NothingToPronounce, LETTERS = _sorani.SYMBOLS, _sorani.NothingToPronounce, _sorani.LETTERS
_words = kurdish.Words(kurdish.BADINI, lambda c: "\u0600" <= c <= "\u06ff" and c.isalpha())
_CONSONANTS = "ʔbptcçḧxdrřzjsşƹẍfvqkglłmnhw"
_OWN = {"و": "û", "نوی": "nwî", "خودێ": "xudê", "دونیا": "dunya", "دونیایێ": "dunyayê", "دنیا": "dunya",
        "هاتنە": "hatine", "هاتبوو": "hatibû", "نەرم": "nerm", "مەزنی": "mezinî", "نمایش": "nimayiş", "پرسیار": "pirsyar", "بەرپرسیار": "berpirsyar"}
_SHORT_I = re.compile(rf"(?<=[{_CONSONANTS}])y(?=[aeê]n?$)|(?<=^[{_CONSONANTS}])y(?=[{_sorani.VOWELS}])")
_UNSTRESSED = _sorani._UNSTRESSED | {"bi", "di", "li", "ji", "ku", "ya", "yê", "yên", "da", "dê", "řa"}


def frontend_fingerprint():
    return "badini-tiny-voca/1"


def expand(on):
    """Settings > Reading text > Abbreviations: in full, or as written."""
    _words.full = on


def _latin(word):
    if word in _OWN:
        return _OWN[word]
    said = _SHORT_I.sub("iy", _sorani._latin(word))  # هاتیە: hatiye, not hatye
    return "ř" + said[1:] if said[:1] == "r" else said  # a first r is always rolled


def _clean(text):
    return re.sub("[\"()']", " ", unicodedata.normalize("NFKC", text).replace("\u200c", "").replace("ـ", ""))


def phonemize(text):
    return _sorani.phonemize(text, _words, _clean, _latin, _UNSTRESSED)
