"""Tiny Voca Fast for Android: what api.py needs of tiny-voca-zh by feixiao, whose published files (text.py, g2p.py, with the changes
marked "Tiny Voca Fast") are next to this one. Numbers, signs and Latin letters are written in characters by the other Chinese voice (../zh)."""
import os

os.environ.setdefault("PYPINYIN_NO_DICT_COPY", "1")  # half the memory

from tvf import frontends

from . import text
from .text import NothingToPronounce, SYMBOLS, frontend_fingerprint  # noqa: F401

_MARKS = str.maketrans({"，": ",", "、": ",", "。": ".", "？": "?", "！": "!", "；": ";", "：": ":", " ": None})


def phonemize(sentence):
    simplified = frontends.load("zh_al").tranditional_to_simplified  # its table of old characters
    said = simplified(frontends.load("zh").in_characters(sentence)).translate(_MARKS)
    return text.phonemize(said.replace("……", "…").replace("——", "—"))
