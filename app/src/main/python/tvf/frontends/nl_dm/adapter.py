"""Tiny Voca Fast for Android: what api.py needs of the Dutch front end of dennismaij's tiny voca, whose published text.py (with the changes
marked "Tiny Voca Fast") is next to this one. Numbers, dates, amounts and abbreviations are written out by the other Dutch voice (../nl)."""
import re
from importlib import import_module

from tvf import frontends

from . import text as _text
from .text import NothingToPronounce, SYMBOLS, frontend_fingerprint  # noqa: F401

_SIGNS = {"@": "apenstaartje", "/": "slash", "&": "en", "#": "hekje", "=": "is", "_": "laag streepje", "+": "plus", "~": "tilde", "*": "sterretje", "\\": "backslash"}
_LETTER_SIGNS = re.compile(r"(?<=[^\W\d_])(?=\d)|(?<=\d)(?=[^\W\d_])")


def phonemize(sentence):
    dutch = import_module(frontends.load("nl").__package__ + ".dutch")
    try:
        said = dutch.spoken_text(sentence)
    except ValueError:  # 25:70, 99-99-2026: no time and no date
        said = dutch.spoken_text(re.sub(r"(?<=\d)[-:/.](?=\d)", " ", sentence))
    said = "".join(f" {_SIGNS[c]} " if c in _SIGNS else c for c in said)
    said = re.sub(r"(?<=\w)\.(?=\w)", " punt ", said)  # example.com
    return _text.phonemize(_LETTER_SIGNS.sub(" ", said))


ACCEPTED = ("ac63ba43df9d1b48f95dff3e24393113de6dfce4dcd7c40c4bedddba3c4e0cb2",)  # named by the model: an older version, the symbols are the same
