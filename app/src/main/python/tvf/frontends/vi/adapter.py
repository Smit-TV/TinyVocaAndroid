"""Tiny Voca Fast for Android: what api.py needs of this front end (tones, syllable places and stress marks in one number for each token). The published files are next to this one."""
from types import SimpleNamespace

from . import g2p
from .g2p import SYMBOLS
from .lexicon import LETTERS  # noqa: F401 - names of the letters, for api.py


class NothingToPronounce(ValueError):
    pass


def frontend_fingerprint():
    return "tiny-voca-vi"


def phonemize(text):
    said = g2p.phonemize(text)
    if all(s in g2p.PAUSABLE for s in said.symbols):
        raise NothingToPronounce(text)
    # Engine.kt takes this model's other inputs out of it: tone + 16 * place in the syllable + 256 * stress mark
    packed = [tone + 16 * place + 256 * mark for tone, place, mark in zip(said.tone_ids, said.syl_pos, said.stress)]
    return SimpleNamespace(ids=said.phoneme_ids, stress=packed)
