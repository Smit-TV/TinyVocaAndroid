"""Tiny Voca Fast for Android: what api.py needs of nano-uzbek-tts, whose published files are next to this one (text.py as uz_text.py).
It wants numbers in words: the normalizer of the other Uzbek voice writes them, and Cyrillic in Latin letters."""
import re
import unicodedata
from types import SimpleNamespace

from tvf.frontends.uz import uzbek_normalize as _numbers

from . import uz_text
from .uz_text import NothingToPronounce, SYMBOLS, UNK

# frontend_identity() hashes uz_text.py and loan_o.json themselves; in the APK only a compiled uz_text.py is there
_CODE = "f047ced5e80a34e477ebc92e262e52a9b270ae2e600f7d6f4a0c046d3d4c0e9c"
_LOANS = "602a52f7ebc0829a0981a05978850d5fe56105918f2f791cb8aa6a1ed713a4e5"
LETTERS = dict(b="be", c="se", d="de", f="ef", g="ge", h="ha", j="je", k="ka", l="el", m="em", n="en", p="pe", q="qa", r="er",
               s="es", t="te", v="ve", w="dubl ve", x="xa", y="ye", z="ze")
_ADDRESS = re.compile(r"(?<![\w@.])(?:https?://\S+|www\.\S+|[\w.+-]+@[\w-]+(?:\.[\w-]+)+|[a-z][\w-]*(?:\.[\w-]+)*\.(?:uz|com|org|net|ru|info|io|app|dev|tv)\b(?:/\S*)?)", re.IGNORECASE)
_SIGNS = {".": "nuqta", "/": "slesh", "@": "et", "-": "defis", "_": "pastki chiziq", ":": "ikki nuqta", "?": "so'roq", "=": "teng", "&": "va",
          "%": "foiz", "#": "panjara", "+": "plyus", "~": "tilda"}
_PLAIN = {"ł": "l", "đ": "d", "ø": "o", "æ": "e", "œ": "e", "ß": "ss", "ı": "i", "ð": "d", "þ": "t", "ə": "a"}
_SOUNDS = re.compile("h+m+|m+|sh+|ts+|br+")
_expand = True


def frontend_fingerprint():
    import hashlib
    import json
    identity = {"frontend_version": uz_text.FRONTEND_VERSION, "language": "uz", "symbols": list(SYMBOLS), "map": uz_text.MAP,
                "stress": "last vowel; baseline", "loanwords": _LOANS, "code_sha256": _CODE}
    return hashlib.sha256(json.dumps(identity, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def expand(on):
    """Settings > Reading text > Abbreviations: in full, or as written."""
    global _expand
    _expand = on


def _address(match):
    address = match.group(0)
    end = re.search(r"[.,;:!?)\"']*$", address).group(0)
    parts = re.findall(r"[^\W\d_]+|\d+|.", address[:len(address) - len(end)])
    return " " + " ".join(_SIGNS.get(p, p) for p in parts) + " " + end


def _letter(c):
    if c.isascii() or not c.isalpha():
        return c
    plain = _PLAIN.get(c.lower()) or "".join(b for b in unicodedata.normalize("NFKD", c) if not unicodedata.combining(b))
    return plain if plain.isascii() else c


def _number(match):
    digits = match.group(0)
    if len(digits) > 12 or digits[0] == "0" and len(digits) > 1:
        return " ".join(digits)
    return digits


def _word(match):
    """A word without a vowel is read by the names of its letters."""
    word = match.group(0).lower()
    if re.search("[aeiou]", word) or _SOUNDS.fullmatch(word) or word in ("o'", "g'"):
        return match.group(0)
    return " ".join(LETTERS.get(c, c) for c in word if c != "'")


def _words(text):
    text = _numbers.cyrillic_to_latin(_numbers.canonicalize_apostrophes(unicodedata.normalize("NFC", text)))
    text = _ADDRESS.sub(_address, "".join(map(_letter, text)))
    text = _numbers._expand_ordinals(_numbers._expand_time(_numbers._expand_dates(text)))
    if _expand:
        text = _numbers._expand_units(text)
    text = re.sub(r"(?<![\w.,-])[-−](?=\d)", "minus ", text)
    text = re.sub(r"(?<![\d.,])\d+(?![\d.,]*\d)", _number, text)
    text = _numbers._expand_numbers(re.sub(r"(?<=[^\W\d_])(?=\d)|(?<=\d)(?=[^\W\d_])", " ", text))
    text = re.sub(r"\d+", lambda m: _numbers.number_to_words(m.group(0)), text)
    text = re.sub("[@%&=+#]", lambda m: f" {_SIGNS[m.group(0)]} ", text)
    return re.sub(r"[A-Za-z][A-Za-z']*", _word, text)


def phonemize(text):
    said = uz_text.phonemize(_words(text))
    kept = [(s, i, level) for s, i, level in zip(said.symbols, said.ids, said.stress) if s != UNK]  # a sign it has no sound for
    symbols, ids, stress = zip(*kept)
    return SimpleNamespace(symbols=symbols, ids=ids, stress=stress)
