"""Tiny Voca Fast for Android: what api.py needs of apptor-tiny-tts, whose published files are next to this one. Its reading model
(apptor-g2p-de.onnx) comes as the package de-g2p. ../de_at is the same with the Austrian readings."""
import re
import unicodedata

from . import g2p_de, normalize_de
from .text import SYMBOLS, chunks, frontend_fingerprint, normalize_text, tokenize  # noqa: F401

PACKAGE = "de-g2p"
_NAMES = dict(b="Be", c="Zeh", d="De", f="Eff", g="Ge", h="Ha", j="Jott", k="Ka", l="Ell", m="Emm", n="Enn", p="Peh", q="Kuh", r="Err",
              s="Ess", t="Te", v="Vau", w="Weh", x="Iks", y="Ypsilon", z="Zett", a="Ah", e="Eh", i="Ih", o="Oh", u="Uh")
LETTERS = {**_NAMES, "ß": "Esszett", "ä": "Äh", "ö": "Öh", "ü": "Üh"}
_PLAIN = {"ł": "l", "đ": "d", "ø": "ö", "æ": "ä", "œ": "ö", "ẞ": "ß", "ı": "i", "ð": "d", "þ": "t"}
_SIGNS = {".": "Punkt", "/": "Schrägstrich", "@": "ät", "-": "Bindestrich", "_": "Unterstrich", ":": "Doppelpunkt", "?": "Fragezeichen",
          "=": "gleich", "&": "und", "%": "Prozent", "#": "Raute", "+": "plus", "~": "Tilde"}
_ADDRESS = re.compile(r"(?<![\w@.])(?:https?://\S+|www\.\S+|[\w.+-]+@[\w-]+(?:\.[\w-]+)+|[^\W\d_][\w-]*(?:\.[\w-]+)*\.(?:de|at|ch|eu|com|org|net|info|io|app|dev|tv|ai)\b(?:/\S*)?)",
                      re.IGNORECASE)
_UNITS = {"km": "Kilometer", "m": "Meter", "cm": "Zentimeter", "mm": "Millimeter", "kg": "Kilogramm", "g": "Gramm", "mg": "Milligramm", "l": "Liter",
          "ml": "Milliliter", "min": "Minuten", "h": "Stunden", "GB": "Gigabyte", "MB": "Megabyte", "kW": "Kilowatt"}
_UNIT = re.compile(r"(?<=\d)\s?(" + "|".join(sorted(_UNITS, key=len, reverse=True)) + r")\b(?![/.]\w)")
_JOIN = "\u2060"  # after a stop that ends no sentence
# The published list replaces "ca." and "St." inside words too ("Afrika." is safe, "America." is not): here they are whole words.
_WORDS = {k: v for k, v in normalize_de.ABBREVIATIONS.items() if k.endswith(".")}
_TITLES = {"Dr.", "Prof.", "Hr.", "Fr.", "St.", "Nr."}
_SHORT = re.compile(r"(?<![\w.])(?:" + "|".join(re.escape(k).replace(r"\ ", r"\s?") for k in sorted(_WORDS, key=len, reverse=True)) + ")")
for _k in _WORDS:
    del normalize_de.ABBREVIATIONS[_k]
_SOUNDS = re.compile("h+m+|p?s+t+|p+f+t*|br+|sch+|ts+|m+|sh+|grr+", re.IGNORECASE)
_expand = True


class NothingToPronounce(ValueError):
    pass


def prepare(voices):
    g2p_de.MODEL = voices / PACKAGE / "apptor-g2p-de.onnx"


def expand(on):
    """Settings > Reading text > Abbreviations: in full, or as written."""
    global _expand
    _expand = on


def in_full(text):
    """The text with its short forms in words, so that it is not split after their stops; also after "3. Mai"."""
    text = _SHORT.sub(lambda m: _WORDS[re.sub(r"\s", "", m.group(0))] if _expand or m.group(0) in _TITLES else m.group(0).replace(".", "." + _JOIN), text)
    if _expand:
        text = re.sub(r"(?<=[^\W\d_])str\.", "straße", text)
    return re.sub(r"(?<![\d.,])(\d{1,3})\.(?= [^\W\d_])", lambda m: m.group(1) + "." + _JOIN, text)


def _ordinal(match):
    """"am 3. Mai", "der 2. Versuch": the published rule knows only the months."""
    before, number = match.group(1) or "", int(match.group(2))
    word = normalize_de._num(number, "ordinal")
    last = before.strip().lower()
    return before + word + ("n" if last in ("am", "vom", "zum", "im", "dem", "den", "des", "beim", "seit", "ab", "bis") else "")


def _address(match):
    address = match.group(0)
    end = re.search(r"[.,;:!?)\"']*$", address).group(0)
    parts = re.findall(r"[^\W\d_]+|\d+|.", address[:len(address) - len(end)])
    return " " + " ".join(_SIGNS.get(p, p) for p in parts) + " " + end


def _letter(c):
    if c.isascii() or c in "äöüßÄÖÜ" or not c.isalpha():
        return c
    plain = _PLAIN.get(c.lower()) or "".join(b for b in unicodedata.normalize("NFKD", c) if not unicodedata.combining(b))
    return plain if plain.isascii() or plain in "öäß" else c


def _digits(match):
    digits = match.group(0)
    return " ".join(digits) if len(digits) > 1 and digits[0] == "0" or len(digits) > 18 else digits


def _word(match):
    """Words in capitals and words without a vowel are read by the names of their letters."""
    word = match.group(0)
    if len(word) > 1 and not _SOUNDS.fullmatch(word) and (not re.search("[aeiouyäöü]", word, re.IGNORECASE) or word.isupper() and len(word) <= 3):
        return " ".join(LETTERS.get(c, c) for c in word.lower())
    return word.capitalize() if len(word) > 3 and word.isupper() else word  # "NATO": capitals mislead the reading model


def _words(text):
    text = "".join(map(_letter, unicodedata.normalize("NFC", in_full(text.replace(_JOIN, "")))))
    text = _ADDRESS.sub(_address, text)
    text = re.sub(r"\b((?:am|vom|zum|im|dem|den|des|beim|seit|ab|bis|der|die|das) )?(\d{1,3})\." + _JOIN, _ordinal, text, flags=re.IGNORECASE)
    text = text.replace("." + _JOIN, "").replace(_JOIN, "")
    text = re.sub(r"(?<![\d.,])(\d{1,3})((?:\.\d{3})+)(?![\d.])", lambda m: m.group(0).replace(".", ""), text)
    text = re.sub(r"[$€£]\s?(\d[\d.,]*\d|\d)", lambda m: f"{m.group(1)} " + {"$": "Dollar", "€": "Euro", "£": "Pfund"}[m.group(0)[0]], text)
    text = re.sub(r"(?<=\d)\s?°\s?C\b", " Grad Celsius", text).replace("§", " Paragraph ")
    if _expand:
        text = _UNIT.sub(lambda m: " " + _UNITS[m.group(1)], text)
    text = re.sub(r"(?<=[^\W\d_])(?=\d)|(?<=\d)(?=[^\W\d_])", " ", text)
    return re.sub(r"(?<![\d.,:])\d+(?![\d.,:]*\d)", _digits, text)


def pieces(text):
    """(is a mark, mark or words) as g2p_de.phonemize() has them; ../de_fr reads the words by its own dictionary."""
    text = normalize_text(normalize_de.normalize(normalize_text(normalize_de.prepare(_words(text)))))
    for mark, piece in chunks(text):
        if mark:
            yield True, piece
            continue
        piece = re.sub(r"[/@_=&#+~%:]", lambda m: f" {_SIGNS[m.group(0)]} ", piece)
        piece = re.sub(r"[^\W\d_]+", _word, piece)
        yield False, " ".join(re.findall(r"[^\W\d_]+(?:['-][^\W\d_]+)*", piece))


def phonemize(text, austrian=False):
    read = [(mark, piece if mark else g2p_de.words(piece, austrian)) for mark, piece in pieces(text)]
    try:
        return tokenize(read)
    except ValueError as error:
        raise NothingToPronounce(str(error)) from error
