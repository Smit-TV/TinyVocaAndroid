"""Tiny Voca Fast for Android: what api.py needs of the voices of hadith-tts, whose published files (frontend.py and phones.py) are next to
this one. They read Arabic that has all its vowel marks: these, and numbers, dates, signs and Latin letters in words, come from the front
end of another voice (../ar_ab), as for ../ar_hb."""
import re
from types import SimpleNamespace

from tvf import arabic, frontends

from . import frontend as rules
from .phones import SYMBOL_TO_ID, SYMBOLS

_other = frontends.load("ar_ab")
prepare, in_full = _other.prepare, _other.in_full
_AS = str.maketrans({"ٱ": "ا", "ک": "ك", "ی": "ي", "ھ": "ه", "ہ": "ه", "ە": "ه", "پ": "ب", "چ": "ش", "ژ": "ز", "ڤ": "ف", "گ": "ك", "ـ": None})
_LONGEST = 200  # sounds: what the voices learned to say at once
_MARKS = frozenset(SYMBOL_TO_ID[s] for s in rules.PAUSE_SYMBOLS)
_COMMA, _STOP = SYMBOL_TO_ID[","], SYMBOL_TO_ID["."]


class NothingToPronounce(ValueError):
    pass


def frontend_fingerprint():
    return "f27b22a4bbde93f412db2afa8e8ac0f1d2596d6b2f90712331dd6a00f1b9b9fb"


def _read(said):
    sounds = rules.phonemize(said.translate(_AS))
    if not any(s in rules.ARABIC_PHONES for s in sounds.symbols):
        raise NothingToPronounce(said)
    if len(sounds.ids) > _LONGEST and len(said.split()) > 1:
        return SimpleNamespace(ids=[0] * 513, stress=[0] * 513)  # more than a voice takes: api.py cuts it
    # the voices know two marks: a stop at the end and commas before it (rules.cut)
    ids = [_COMMA if i in _MARKS else i for i in sounds.ids[1:-1]]
    while ids[-1] == _COMMA:
        ids.pop()
    ids = [SYMBOL_TO_ID[rules.BOS], *ids, _STOP, SYMBOL_TO_ID[rules.EOS]]
    return SimpleNamespace(ids=ids, stress=[0] * len(ids))


def phonemize(sentence):
    return _read(_other.rules.normalize_text(_other.with_marks(sentence)))


def spell(character):
    name = arabic.NAMES.get(character)
    return _read(name + ".") if name else None
