"""Tiny Voca Fast for Android: what api.py needs of the Chinese front end of datmt24/pocket-voices, which is JavaScript (assets/js/zh_po,
run by tvf/js.py). Numbers, signs and Latin letters are written in characters by the other Chinese voice (../zh)."""
from types import SimpleNamespace

from tvf import frontends, js

SYMBOLS = ("<pad>", "<bos>", "<eos>", "<sp>", ",", ".", "?", "!", ";", ":", "—", "p", "pʰ", "m", "f", "t", "tʰ", "n", "l", "k", "kʰ", "x", "tɕ", "tɕʰ",
           "ɕ", "ʈʂ", "ʈʂʰ", "ʂ", "ʐ", "ts", "tsʰ", "s", "ŋ", "ɻ", "a", "ɑ", "ə", "ɛ", "e", "o", "ɤ", "i", "u", "y", "z̩", "ʐ̩", "ɚ", "aɪ", "eɪ", "aʊ",
           "oʊ", "j", "w", "ɥ", "<r00>", "<r01>", "<r02>", "<r03>", "<r04>", "<r05>", "<r06>", "<r07>", "<r08>", "<r09>", "<r10>", "<r11>", "<r12>",
           "<r13>", "<r14>", "<r15>")
_FIRST_PHONE = 11


class NothingToPronounce(ValueError):
    pass


def frontend_fingerprint():
    return "pocket-voices-zh"


def phonemize(sentence):
    ids, packed = js.tokens("zh_po", frontends.load("zh").in_characters(sentence).replace(" ", ""))
    if all(i < _FIRST_PHONE for i in ids):
        raise NothingToPronounce(sentence)
    return SimpleNamespace(ids=ids, stress=packed)
