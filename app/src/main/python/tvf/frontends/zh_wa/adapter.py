"""Tiny Voca Fast for Android: what api.py needs of tiny-voca-zh by xiaoliukuailiu, whose published file (text.py, with the change of
tone that tiny-voca-zh-warm ships) is next to this one. Numbers, signs and Latin letters are written in characters by the other
Chinese voice (../zh)."""
from tvf import frontends

from . import text
from .text import NothingToPronounce, SYMBOLS, frontend_fingerprint  # noqa: F401


def phonemize(sentence):
    return text.phonemize(frontends.load("zh").in_characters(sentence))
