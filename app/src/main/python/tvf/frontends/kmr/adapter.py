"""Tiny Voca Fast for Android: Kurmanji for Homam TTS v2.1 (Ayoob Nazi, CC BY-SA 4.0), which reads Arabic letters: Latin ones are
written as those first. See ../kurdish."""
from types import SimpleNamespace

from tvf.frontends import kurdish
from tvf.frontends.kurdish import NothingToPronounce, SYMBOLS  # noqa: F401
from tvf.frontends.ku.adapter import KEEP, LETTERS, latin_words, words


def frontend_fingerprint():
    return "homam-kurdish/kmr"


def expand(on):
    """Settings > Reading text > Abbreviations: in full, or as written."""
    words.full = on


def phonemize(text):
    ids = kurdish.arabic_ids(kurdish.hawar(latin_words(text)))
    return SimpleNamespace(ids=ids, stress=[0] * len(ids))
