"""Tiny Voca Fast for Android: the very small Malayalam voice of Tamal Hansda (see ../hansda). It was made with an older eSpeak NG, which
wrote the first sound of a word otherwise."""
import json
from pathlib import Path

from tvf.frontends import hansda
from tvf.frontends.hansda import NothingToPronounce  # noqa: F401
from tvf.frontends.ml.adapter import LETTERS  # noqa: F401

SYMBOLS = hansda.SPECIALS + hansda.PUNCTUATION + tuple(json.loads((Path(hansda.__file__).parent / "sounds.json").read_text(encoding="utf-8"))["ml"])
_SIGNS = {".": "ഡോട്ട്", "/": "സ്ലാഷ്", "@": "അറ്റ്", "-": "ഹൈഫൻ", "_": "അണ്ടർസ്കോർ", ":": "കോളൻ", "?": "ചോദ്യചിഹ്നം", "=": "സമം", "&": "ആൻഡ്", "%": "ശതമാനം",
          "#": "ഹാഷ്", "+": "പ്ലസ്", "~": "ടിൽഡ", "<": "ചെറുത്", ">": "വലുത്", "*": "സ്റ്റാർ"}
_FIRST = {"k": "ɡ", "p": "b", "t": "d", "ʈ": "ɖ"}


def _older(word, sounds):
    # a letter alone keeps its own sound, or "ക" and "ഗ" would be the same
    if sounds and len(word) > 1 and word[1:2] != "\u0d4d" and "\u0d00" <= word[:1] < "\u0d80":
        return [_FIRST.get(sounds[0], sounds[0]), *sounds[1:]]
    return sounds


_reader = hansda.espeak_reader("ml", SYMBOLS, _older)


def frontend_fingerprint():
    return hansda.fingerprint(SYMBOLS)


def phonemize(text):
    text = hansda.before(text, _SIGNS, "മൈനസ്")
    return _reader.phonemize(hansda.plain_signs(text, _SIGNS))
