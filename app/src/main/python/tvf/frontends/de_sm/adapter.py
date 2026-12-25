"""Tiny Voca Fast for Android: German for the voices of small_tts: read as for Fraunhofer IEM's voices (../de_fr), with the sounds of its model."""
from tvf import frontends
from tvf.frontends.small import SYMBOLS, frontend_fingerprint, renamed  # noqa: F401

_german = frontends.load("de_fr")
LETTERS, NothingToPronounce = _german.LETTERS, _german.NothingToPronounce
in_full, expand, prepare = _german.in_full, _german.expand, _german.prepare
_NAMES = {"pf": ("p", "f"), "n̩": ("ə", "n"), "əl": ("ə", "l"), "eɪ": ("eː",), "oʊ": ("oː",)}


def phonemize(text):
    phones = renamed(_german.phonemize(text), _german.SYMBOLS, _NAMES)
    if phones is None:
        raise NothingToPronounce(text)
    return phones
