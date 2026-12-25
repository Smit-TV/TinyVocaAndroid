"""Tiny Voca Fast for Android: the front end of apptor-tiny-tts (../de_ap) with its Austrian readings, for apptor-tiny-tts-at."""
from tvf import frontends

_german = frontends.load("de_ap")
SYMBOLS, LETTERS, NothingToPronounce = _german.SYMBOLS, _german.LETTERS, _german.NothingToPronounce
prepare, in_full, expand, frontend_fingerprint = _german.prepare, _german.in_full, _german.expand, _german.frontend_fingerprint


def phonemize(text):
    return _german.phonemize(text, austrian=True)
