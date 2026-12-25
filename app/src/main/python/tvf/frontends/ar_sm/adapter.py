"""Tiny Voca Fast for Android: Modern Standard Arabic for the voices of small_tts: read as for tiny-voca-ar (../ar_ab), with the sounds of its
model, which has a doubled consonant twice."""
from tvf import frontends
from tvf.frontends.small import SYMBOLS, frontend_fingerprint, renamed  # noqa: F401

_arabic = frontends.load("ar_ab")
NothingToPronounce, prepare, in_full = _arabic.NothingToPronounce, _arabic.prepare, _arabic.in_full
_NAMES = {s: (s[:-1], s[:-1]) for s in _arabic.SYMBOLS if s[-1] == "ː" and s not in ("aː", "iː", "uː")}


def _here(phones):
    return phones and renamed(phones, _arabic.SYMBOLS, _NAMES)


def phonemize(text):
    phones = _here(_arabic.phonemize(text))
    if phones is None:
        raise NothingToPronounce(text)
    return phones


def spell(character):
    return _here(_arabic.spell(character))
