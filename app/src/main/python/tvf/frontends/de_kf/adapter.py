"""Tiny Voca Fast for Android: what api.py needs of the German dizione of SebastianBodza/Kartoffel-TinyVoca-Nano, whose files are next to
this one. Its dictionary (lexicon.tsv) and the model for words not in it (g2p.npz) come with the voice."""
import re
import unicodedata

from .engine import Phonemizer
from .symbols import SYMBOLS, tokenize

PACKAGE = "de-kartoffel-neural"
LETTERS = {**{c: c for c in "bcdfghjklmnpqrstvwxyzaeiouäöü"}, "ß": "ß"}  # one letter alone is read by its name
_ADDRESS = re.compile(r"(?<![\w@.])(?:https?://\S+|www\.\S+|[\w.+-]+@[\w-]+(?:\.[\w-]+)+|[^\W\d_][\w-]*(?:\.[\w-]+)*\.(?:de|at|ch|eu|com|org|net|info|io|app|dev|tv|ai)\b(?:/\S*)?)",
                      re.IGNORECASE)
_SIGNS = {".": "Punkt", "/": "Schrägstrich", "@": "ät", "-": "Bindestrich", "_": "Unterstrich", ":": "Doppelpunkt", "?": "Fragezeichen",
          "=": "gleich", "&": "und", "%": "Prozent", "#": "Raute", "+": "plus", "~": "Tilde"}
_SPELLED = {"http", "https", "www", "de", "at", "ch", "eu", "io", "tv", "ai"}
_PLAIN = {"ł": "l", "đ": "d", "ø": "ö", "æ": "ä", "œ": "ö", "ẞ": "ß", "ı": "i", "ð": "d", "þ": "t"}
_phonemizer = None
_expand = True


class NothingToPronounce(ValueError):
    pass


def frontend_fingerprint():
    return None  # the model names none; the catalog pins its files


def prepare(voices):
    global _phonemizer
    if _phonemizer is None:
        _phonemizer = Phonemizer(voices / PACKAGE)
        _phonemizer.normalizer.expand = _expand


def expand(on):
    """Settings > Reading text > Abbreviations: in full, or as written."""
    global _expand
    _expand = on
    if _phonemizer is not None:
        _phonemizer.normalizer.expand = on


_JOIN = "\u2060"  # after a stop that ends no sentence
_MONTHS = "Jan|Feb|Mär|Apr|Mai|Jun|Jul|Aug|Sep|Okt|Nov|Dez"
_NO_END = re.compile(r"\b(?:[zZ]\. ?B|[dD]\. ?h|[uU]\. ?[aAU]|[iI]\. ?d\. ?R|m\. ?E|[vn]\. ?(?=Chr)|(?:Dr|Prof|Hr|Fr|St|Dipl|Ing|Nr|Kap|Abs|Abb|Bd|Tel|ca|bzw|vs|evtl|ggf|inkl|exkl|"
                     r"max|min|[vV]gl|sog|Mio|Mrd|Tsd))\.(?= )|\b[a-zA-ZäÄ]\.(?= (?:Chr|B|h|a|U|ä|E|v|m|d|R)\.)"
                     rf"|\b(?:[aA]m|[zZ]um|[vV]om|[iI]m|[sS]eit|[aA]b|[dD]e[nmrs]|[dD]ie|[dD]as|[eE]ine[mnr]?|[bB]is|[bB]eim) \d{{1,3}}\.(?= )|\b\d{{1,3}}\.(?= (?:{_MONTHS}|[a-zäöü]))")


def in_full(text):
    """The text with a joiner after the stops of "Dr. Müller", "z. B." and "3. Mai", so that it is not split there."""
    return _NO_END.sub(lambda m: m.group(0).replace(".", "." + _JOIN), text)


def _address(match):
    address = match.group(0)
    end = re.search(r"[.,;:!?)\"']*$", address).group(0)
    parts = re.findall(r"[^\W\d_]+|\d+|.", address[:len(address) - len(end)])
    return " " + " ".join(" ".join(p) if p.lower() in _SPELLED else _SIGNS.get(p, p) for p in parts) + " " + end


def _letter(c):
    """Letters of other Latin alphabets without their marks; dizione leaves them out."""
    if c.isascii() or c in "äöüßÄÖÜ" or not c.isalpha():
        return c
    plain = _PLAIN.get(c.lower()) or "".join(b for b in unicodedata.normalize("NFKD", c) if not unicodedata.combining(b))
    return plain if plain.isascii() or plain in "öäß" else c


def phonemize(text):
    if not _expand:  # "max. 5": its stop is no pause
        text = re.sub(rf"(?i)\b(?!(?:dr|prof|hr|fr|st|dipl|ing)\b)([^\W\d_]+)\.{_JOIN}", r"\1", text)
    text = "".join(map(_letter, unicodedata.normalize("NFC", text.replace(_JOIN, ""))))
    text = _ADDRESS.sub(_address, text)
    text = re.sub(r"(?<=[^\W\d_])(?=\d)|(?<=\d)(?=[^\W\d_])", " ", text)  # mp3, 7x: their digits were left out
    text = re.sub(r"(?<![\w.,-])−(?=\d)", "-", text)
    pieces = _phonemizer.pieces(text)
    if not any(not mark for mark, _ in pieces):
        raise NothingToPronounce("the text has nothing to pronounce")
    if not pieces[-1][0]:  # the stop of "usw." went with the abbreviation
        pieces.append((True, "."))
    return tokenize(pieces)
