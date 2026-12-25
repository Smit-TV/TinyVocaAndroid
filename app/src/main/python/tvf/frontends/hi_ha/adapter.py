"""Tiny Voca Fast for Android: the very small Hindi voice of Tamal Hansda (see ../hansda), its numbers and dates by the rules of ../hi."""
import json
import re
from pathlib import Path

from tvf.frontends import hansda
from tvf.frontends.hansda import NothingToPronounce  # noqa: F401
from tvf.frontends.hi.adapter import LETTERS  # noqa: F401
from tvf.frontends.hi.hindi_text import normalize_hi

SYMBOLS = hansda.SPECIALS + hansda.PUNCTUATION + tuple(json.loads((Path(hansda.__file__).parent / "sounds.json").read_text(encoding="utf-8"))["hi"])
_SIGNS = {".": "डॉट", "/": "स्लैश", "@": "ऐट", "-": "हाइफ़न", "_": "अंडरस्कोर", ":": "कोलन", "?": "प्रश्नचिह्न", "=": "बराबर", "&": "और", "%": "प्रतिशत",
          "#": "हैश", "+": "प्लस", "~": "टिल्ड", "<": "छोटा", ">": "बड़ा", "*": "स्टार"}
_reader = hansda.espeak_reader("hi", SYMBOLS)


def frontend_fingerprint():
    return hansda.fingerprint(SYMBOLS)


def _before(text):
    """Times are left to the rules, which know them."""
    text = re.sub(r"\b[Cc]\+\+", "C प्लस प्लस", hansda.address(text, _SIGNS))
    return re.sub(r"\d+(?:\.\d+){2,}", lambda m: m.group(0).replace(".", " डॉट "), text)


def phonemize(text):
    return _reader.phonemize(hansda.plain_signs(normalize_hi(_before(text)), _SIGNS))
