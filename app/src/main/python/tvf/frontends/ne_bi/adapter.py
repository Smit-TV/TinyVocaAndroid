"""Tiny Voca Fast for Android: the voice of Sakhiya that reads Nepali and English. See ../ne/adapter.py."""
import json
from pathlib import Path

from tvf import frontends

_ne = frontends.load("ne")
SYMBOLS = tuple(json.loads((Path(__file__).parent / "symbols.json").read_text(encoding="utf-8")))
NothingToPronounce, prepare, sentences = _ne.NothingToPronounce, _ne.prepare, _ne.sentences
_reader = _ne.Reader(SYMBOLS, True)
phonemize, spell = _reader.phonemize, _reader.spell


def frontend_fingerprint():
    return "sakhiya-ne-en"
