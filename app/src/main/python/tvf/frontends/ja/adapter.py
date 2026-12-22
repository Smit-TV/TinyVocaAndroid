"""Tiny Voca Fast for Android: what api.py needs of the Japanese front end, which is JavaScript (assets/js/ja, run by tvf/js.py)."""
from types import SimpleNamespace

from tvf import js

SYMBOLS = ("<pad>", "<bos>", "<eos>", "<sp>", ",", ".", "?", "!", ";", ":", "—", "p", "b", "t", "d", "k",
           "ɡ", "ts", "tɕ", "dʑ", "s", "z", "ɕ", "ʑ", "h", "ç", "ɸ", "v", "m", "n", "ɾ", "j",
           "w", "N", "Q", "a", "i", "ɯ", "e", "o", "aː", "iː", "ɯː", "eː", "oː", "i̥", "ɯ̥", "<r00>",
           "<r01>", "<r02>", "<r03>", "<r04>", "<r05>", "<r06>", "<r07>", "<r08>", "<r09>", "<r10>", "<r11>", "<r12>", "<r13>", "<r14>", "<r15>",)
_FIRST_PHONE = 11


class NothingToPronounce(ValueError):
    pass


def frontend_fingerprint():
    return "pocket-voices-ja"


def phonemize(text):
    ids, packed = js.tokens("ja", text)
    if all(i < _FIRST_PHONE for i in ids):
        raise NothingToPronounce(text)
    return SimpleNamespace(ids=ids, stress=packed)


LETTERS = {"ー": "ちょうおん", "っ": "ちいさい つ", "ッ": "ちいさい つ", "ゃ": "ちいさい や", "ゅ": "ちいさい ゆ", "ょ": "ちいさい よ",
           "ャ": "ちいさい や", "ュ": "ちいさい ゆ", "ョ": "ちいさい よ"}
