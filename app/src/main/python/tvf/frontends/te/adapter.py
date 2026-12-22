"""Tiny Voca Fast for Android: what api.py needs of this front end (the class the others have, names of the vowel signs). The published files are next to this one."""
import hashlib
import json
from types import SimpleNamespace

from .phonemizer import SPECIAL_TOKENS, TeluguPhonemizer, VOCAB

SYMBOLS = tuple(VOCAB)
_phonemizer = TeluguPhonemizer()


class NothingToPronounce(ValueError):
    pass


def frontend_fingerprint():  # the project has none; model.json written by scripts/export_te.py carries this one
    return hashlib.sha256(json.dumps({"frontend": "telugu-tiny-voca v3", "symbols": list(SYMBOLS)}, ensure_ascii=False).encode()).hexdigest()


def phonemize(text):
    ids, stress, symbols = _phonemizer.encode(text)
    if all(s in SPECIAL_TOKENS for s in symbols):
        raise NothingToPronounce(text)
    return SimpleNamespace(ids=ids, stress=stress)


LETTERS = {"ా": "దీర్ఘం", "ి": "గుడి", "ీ": "గుడి దీర్ఘం", "ు": "కొమ్ము", "ూ": "కొమ్ము దీర్ఘం", "ె": "ఎత్వం", "ే": "ఏత్వం",
           "ై": "ఐత్వం", "ొ": "ఒత్వం", "ో": "ఓత్వం", "ౌ": "ఔత్వం", "్": "పొల్లు", "ం": "సున్నా", "ః": "విసర్గ"}
