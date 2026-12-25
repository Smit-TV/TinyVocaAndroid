"""Tiny Voca Fast for Android: what api.py needs of dizione-ptbr, whose files are next to this one. The tokens are put together as
text.py of SemFence/tiny-voca-ptbr does."""
import hashlib
import json
import re
import unicodedata
from types import SimpleNamespace

from . import engine, normalize as _normalize
from .symbols import BOS, EOS, ID, PHONES, SP, SYMBOLS

_PHONES = frozenset(PHONES)
_ABBREVIATIONS = dict(_normalize.ABBREVIATIONS)
_TITLES = {"dr", "dra", "sr", "sra", "srta", "prof", "profa"}
LETTERS = {**engine.LETTER_NAMES, "ç": "cê cedilha", "á": "á agudo", "é": "é agudo", "í": "í agudo", "ó": "ó agudo", "ú": "ú agudo",
           "â": "á circunflexo", "ê": "é circunflexo", "ô": "ó circunflexo", "ã": "á til", "õ": "ó til", "à": "á crase", "ü": "u trema"}
_ADDRESS = re.compile(r"(?<![\w@.])(?:https?://\S+|www\.\S+|[\w.+-]+@[\w-]+(?:\.[\w-]+)+|[\w-]+(?:\.[\w-]+)*\.(?:com|br|org|net|gov|edu|io|app|dev|info|tv|ai)\b(?:/\S*)?)",
                      re.IGNORECASE)
_SIGNS = {".": "ponto", "/": "barra", "@": "arroba", "-": "hífen", "_": "sublinhado", ":": "dois pontos", "?": "interrogação", "=": "igual",
          "&": "e", "%": "por cento", "#": "cerquilha", "+": "mais", "~": "til"}
_SPOKEN = {"com": "com", "org": "órgui", "net": "néti", "gov": "góvi"}


class NothingToPronounce(ValueError):
    pass


def frontend_fingerprint():
    identity = {"frontend_version": engine.VERSION, "phonemizer": "dizione-ptbr", "symbols": list(SYMBOLS)}
    return hashlib.sha256(json.dumps(identity, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def expand(on):
    """Settings > Reading text > Abbreviations: in full, or as written."""
    _normalize.ABBREVIATIONS.clear()
    _normalize.ABBREVIATIONS.update({k: v for k, v in _ABBREVIATIONS.items() if on or k in _TITLES})


def _letters(word):
    return " ".join(engine.LETTER_NAMES[c] for c in word)


def _address(match):
    """dizione-ptbr has no rule for addresses: their dots and slashes would be pauses."""
    address = match.group(0)
    end = re.search(r"[.,;:!?)\"']*$", address).group(0)
    address = address[:len(address) - len(end)]
    out = []
    for part in re.findall(r"[^\W\d_]+|\d+|.", address):
        low = part.lower()
        if low in ("http", "https", "www", "br"):
            out.append(_letters(low))
        else:
            out.append(_SPOKEN.get(low) or _SIGNS.get(part, part))
    return " " + " ".join(out) + " " + end


_LETTER = re.compile(r"[a-záàâãéêíóôõúüçñ]", re.IGNORECASE)
_PLAIN = {"ł": "l", "đ": "d", "ø": "o", "æ": "e", "œ": "e", "ß": "ss", "ı": "i", "ð": "d", "þ": "t"}


def _portuguese_letters(text):
    """Letters of other Latin alphabets without their marks; dizione-ptbr leaves them out."""
    out = []
    for c in unicodedata.normalize("NFC", text):
        if c.isalpha() and not _LETTER.match(c):
            plain = _PLAIN.get(c.lower()) or "".join(b for b in unicodedata.normalize("NFKD", c) if not unicodedata.combining(b))
            c = plain if plain.isascii() else c
        out.append(c)
    return "".join(out)


def phonemize(text):
    text = _ADDRESS.sub(_address, _portuguese_letters(text))
    text = re.sub(r"(?<![\w.,-])[-−](?=\d)", "menos ", text)
    symbols, stress = [BOS], [0]
    for punctuation, value in engine.pieces(text):
        if punctuation:
            if symbols[-1] != value:
                symbols.append(value)
                stress.append(0)
            continue
        for word in value:
            if symbols[-1] in _PHONES:
                symbols.append(SP)
                stress.append(0)
            for phone, level in word:
                if phone in _PHONES:
                    symbols.append(phone)
                    stress.append(level)
    if not _PHONES.intersection(symbols):
        raise NothingToPronounce("the text has nothing to pronounce")
    if symbols[-1] in _PHONES:  # the stop of "etc." went with the abbreviation
        symbols.append(".")
        stress.append(0)
    symbols.append(EOS)
    stress.append(0)
    return SimpleNamespace(ids=[ID[s] for s in symbols], stress=stress, symbols=symbols)
