"""Tiny Voca Fast for Android: what api.py needs of tiny-voca-it, whose published files (text.py, languages.py,
italian_numbers.py) are next to this one. Numbers, short forms and addresses are written out by the rules of vocina
(../it/g2p_it.py), which know more of them."""
import re
import unicodedata

from tvf import frontends

from . import text as italian
from .italian_numbers import expand_numbers
from .languages import ITALIAN

SYMBOLS = ITALIAN.symbols
LETTERS = frontends.load("it").LETTERS if "it" in frontends.FORKS else {}
_PLAIN = {"ł": "l", "đ": "d", "ø": "o", "æ": "e", "œ": "e", "ß": "ss", "ı": "i", "ð": "d", "þ": "t"}


_ADDRESS = re.compile(r"(?<![\w@.])(?:https?://\S+|www\.\S+|[\w.+-]+@[\w-]+(?:\.[\w-]+)+|[^\W\d_][\w-]*(?:\.[\w-]+)*\.(?:it|eu|ch|com|org|net|info|io|app|dev|tv|ai|kz|ru)\b(?:/\S*)?)",
                      re.IGNORECASE)
_SIGNS = {".": "punto", "/": "barra", "@": "chiocciola", "-": "trattino", "_": "trattino basso", ":": "due punti", "?": "punto interrogativo",
          "=": "uguale", "&": "e", "%": "per cento", "#": "cancelletto", "+": "più", "~": "tilde"}
_SHORT = re.compile(r"\b(" + "|".join(sorted(ITALIAN.expansions, key=len, reverse=True)) + r")\.(?=\s+\S)", re.IGNORECASE)


class NothingToPronounce(ValueError):
    pass


def frontend_fingerprint():
    return italian.frontend_fingerprint("it")


def _letter(c):
    if c.isascii() or not c.isalpha() or c in "àèéìíòóùúÀÈÉÌÍÒÓÙÚ":
        return c
    plain = _PLAIN.get(c.lower()) or "".join(b for b in unicodedata.normalize("NFKD", c) if not unicodedata.combining(b))
    return plain if plain.isascii() else c


def in_full(text):
    """"sig. Rossi" in words, so that the text is not split after the stop."""
    return _SHORT.sub(lambda m: ITALIAN.expansions[m.group(1).lower()], text)


def _address(match):
    address = match.group(0)
    end = re.search(r"[.,;:!?)\"']*$", address).group(0)
    parts = re.findall(r"[^\W\d_]+|\d+|.", address[:len(address) - len(end)])
    return " " + " ".join(_SIGNS.get(p, p) for p in parts) + " " + end


def phonemize(text):
    text = _ADDRESS.sub(_address, "".join(map(_letter, unicodedata.normalize("NFC", in_full(text)))))
    words = frontends.load("it").g2p_it.normalizza(text)
    try:
        return italian.phonemize(expand_numbers(words), "it")
    except ValueError as error:
        raise NothingToPronounce(str(error)) from error
