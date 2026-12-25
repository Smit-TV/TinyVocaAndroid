"""Tiny Voca Fast for Android: Erdapfel-TinyVoca reads with the front end of Kartoffel (../de_kf), and its dictionary; austrian.py, as
published, then writes the sounds as they are said in Austria."""
from types import SimpleNamespace

from tvf import frontends

from .austrian import austrianize

_german = frontends.load("de_kf")
SYMBOLS, LETTERS, NothingToPronounce = _german.SYMBOLS, _german.LETTERS, _german.NothingToPronounce
prepare, in_full, expand, frontend_fingerprint = _german.prepare, _german.in_full, _german.expand, _german.frontend_fingerprint
_ID = {s: i for i, s in enumerate(SYMBOLS)}
_PHONES = frozenset(s for s in SYMBOLS[SYMBOLS.index("…") + 1:])


def phonemize(text):
    said = _german.phonemize(text)
    symbols = austrianize([SYMBOLS[i] for i in said.ids], said.stress, _PHONES)
    return SimpleNamespace(symbols=tuple(symbols), ids=tuple(_ID[s] for s in symbols), stress=said.stress)
