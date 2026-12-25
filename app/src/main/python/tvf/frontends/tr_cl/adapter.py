"""Tiny Voca Fast for Android: what api.py needs of clarvia-phonemizer, whose files are next to this one (changes in them are
marked "Tiny Voca Fast")."""
import unicodedata

from . import g2p, rules
from .engine import Phonemizer
from .symbols import SYMBOLS, tokenize
from .turkish import upper

# Short names stay short: the package reads "API" as "uygulama programlama arayüzü" and "PTT" as "Posta ve Telgraf Teşkilatı".
rules.TECH_ACRONYMS.clear()
rules.TECH_ACRONYMS.update({"API": "ey pi ay", "AI": "ey ay", "GPS": "ci pi es", "IBAN": "iban"})
rules.INSTITUTIONS.clear()
rules.INSTITUTIONS.update({"TEDAŞ": "tedaş", "TEİAŞ": "teiaş", "EPİAŞ": "epiaş", "YÖK": "yök", "TÜİK": "tüik"})
_TITLES = {"Dr.", "Prof.", "Doç.", "Av.", "Hz.", "No.", "Nu."}
_ABBREVIATIONS = dict(rules.ABBREVIATIONS)
_phonemizer = Phonemizer()


class NothingToPronounce(ValueError):
    pass


def frontend_fingerprint():
    return "clarvia-phonemizer 0.1.0"


def expand(on):
    """Settings > Reading text > Abbreviations: in full, or as written."""
    rules.ABBREVIATIONS.clear()
    rules.ABBREVIATIONS.update(_ABBREVIATIONS if on else {k: v for k, v in _ABBREVIATIONS.items() if k in _TITLES})


_KNOWN = g2p.LETTERS | set(g2p._FOREIGN)
_PLAIN = {"ł": "l", "đ": "d", "ø": "ö", "æ": "e", "œ": "ö", "ð": "d", "þ": "t", "ə": "e"}


def _turkish_letters(text):
    """Letters of other Latin alphabets as the nearest Turkish ones; the package drops them."""
    if text.isascii():
        return text
    out = []
    for c in unicodedata.normalize("NFC", text):
        low = c.lower()
        if c.isalpha() and low not in _KNOWN and c not in "Iİ":
            plain = _PLAIN.get(low) or "".join(b for b in unicodedata.normalize("NFKD", low) if not unicodedata.combining(b))
            if plain and plain.isascii():
                c = upper(plain) if c.isupper() else plain
        elif low in g2p._FOREIGN and low not in "wxq":  # the text rules know only the Turkish letters
            c = upper(g2p._FOREIGN[low]) if c.isupper() else g2p._FOREIGN[low]
        out.append(c)
    return "".join(out)


def _tokens(pieces):
    try:
        return tokenize(pieces)
    except ValueError as error:
        raise NothingToPronounce(str(error)) from error


def phonemize(text):
    pieces = _phonemizer.pieces(_turkish_letters(text))
    if pieces and not pieces[-1][0]:  # the stop of "vb." went with the abbreviation
        pieces.append((True, "."))
    return _tokens(pieces)


def spell(character):
    name = rules.LETTER_NAMES.get(upper(character))
    return _tokens([(False, _phonemizer.spelled(name.split())), (True, ".")]) if name else None
