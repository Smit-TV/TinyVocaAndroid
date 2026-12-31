"""Tiny Voca Fast for Android: Jahnavi, the Malayalam voice of AslamSDM/malayalam-tiny-voca, written here after its malayalam.py: every word is
read alone by eSpeak NG, with its stress. phones.json is the author's list of the sounds the voice has learned; the rest of its table are English
sounds kept for later, so English words are read with the nearest Malayalam ones."""
import hashlib
import json
from pathlib import Path

from tvf.frontends import hansda
from tvf.frontends.hansda import NothingToPronounce  # noqa: F401
from tvf.frontends.ml.adapter import LETTERS  # noqa: F401
from tvf.frontends.ml_ha.adapter import _SIGNS

_SOUNDS = tuple(json.loads((Path(__file__).parent / "phones.json").read_text(encoding="utf-8")))
_ENGLISH = ("θ ð z ʃ ʒ ɹ w tʃ dʒ ʔ ɚ ᵻ æ ʌ ɑː ɔ ɔː ʊ ɜː eɪ ɔɪ oʊ iə ɑːɹ ɔːɹ oːɹ ɪɹ ɛɹ ʊɹ aɪɚ aɪə əl n̩").split()
SYMBOLS = hansda.SPECIALS + hansda.PUNCTUATION + _SOUNDS + tuple(_ENGLISH)

_reader = hansda.espeak_reader("ml", SYMBOLS, known=_SOUNDS, stressed=True)


def frontend_fingerprint():
    """As the author's text.py calculates it: from what the reader is and from its symbols."""
    reader = {"language": "ml-IN", "phonemizer": "espeak-ng", "voice": "ml", "per_word": True, "version": 1, "symbols": list(SYMBOLS)}
    return hashlib.sha256(json.dumps(reader, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def phonemize(text):
    text = hansda.before(text, _SIGNS, "മൈനസ്")
    return _reader.phonemize(hansda.plain_signs(text, _SIGNS))
