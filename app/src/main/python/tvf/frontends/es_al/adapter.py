"""Tiny Voca Fast for Android: what api.py needs of alpa-es, whose published file (text.py) is next to this one. It reads letters only:
numbers, dates, amounts, addresses, short forms and spelled words are written out here, dates and amounts by the rules of
mini-voz (../es_mv/text.py) and numbers up to 999 by those of tiny-voca-es (../es/numbers_es.py)."""
import re
import unicodedata
from types import SimpleNamespace

from tvf.frontends.es.numbers_es import below_thousand
from tvf.frontends.es_mv.text import normalize_text

from . import text
from .text import SYMBOLS, frontend_fingerprint  # noqa: F401

LETTERS = {"b": "be", "c": "ce", "d": "de", "f": "efe", "g": "ge", "h": "hache", "j": "jota", "k": "ka", "l": "ele", "m": "eme", "n": "ene",
           "ñ": "eñe", "p": "pe", "q": "cu", "r": "erre", "s": "ese", "t": "te", "v": "uve", "w": "doble ve", "x": "equis", "y": "i griega", "z": "zeta"}
_PLAIN = {"ł": "l", "đ": "d", "ø": "o", "æ": "e", "œ": "e", "ß": "ss", "ı": "i", "ð": "d", "þ": "t", "ç": "s", "ş": "sh", "š": "sh", "č": "ch", "ž": "ll", "ã": "an", "õ": "on"}
_SHORT = {"sr": "señor", "sra": "señora", "srta": "señorita", "sres": "señores", "dr": "doctor", "dra": "doctora", "ud": "usted", "uds": "ustedes",
          "prof": "profesor", "etc": "etcétera", "av": "avenida", "núm": "número", "pág": "página", "tel": "teléfono"}
_UNITS = {"km": ("kilómetro", "kilómetros"), "m": ("metro", "metros"), "cm": ("centímetro", "centímetros"), "mm": ("milímetro", "milímetros"),
          "kg": ("kilo", "kilos"), "g": ("gramo", "gramos"), "mg": ("miligramo", "miligramos"), "l": ("litro", "litros"), "ml": ("mililitro", "mililitros"),
          "km/h": ("kilómetro por hora", "kilómetros por hora"), "°c": ("grado", "grados"), "°": ("grado", "grados"), "%": ("por ciento", "por ciento"),
          "kb": ("kilobyte", "kilobytes"), "mb": ("megabyte", "megabytes"), "gb": ("gigabyte", "gigabytes"), "tb": ("terabyte", "terabytes"),
          "min": ("minuto", "minutos"), "s": ("segundo", "segundos"), "h": ("hora", "horas")}
_SIGNS = {"/": "barra", "@": "arroba", "_": "guion bajo", "=": "igual", "&": "y", "#": "numeral", "+": "más", "~": "tilde", "%": "por ciento", "°": "grados",
          "*": "asterisco", "$": "pesos", "€": "euros", "<": "menor que", ">": "mayor que", "|": "barra vertical", "\\": "barra invertida"}
_ADDRESS = re.compile(r"(?<![\w@.])(?:https?://\S+|www\.\S+|[\w.+-]+@[\w-]+(?:\.[\w-]+)+|[^\W\d_][\w-]*(?:\.[\w-]+)*\.(?:es|ar|uy|mx|cl|co|com|org|net|info|io|app|dev|tv|ai|kz|ru)\b(?:/\S*)?)", re.IGNORECASE)
_IN_ADDRESS = {**_SIGNS, ".": "punto", "-": "guion", ":": "dos puntos", "?": "signo de pregunta"}
_NUMBER = re.compile(r"(?P<sign>(?<![\w-])[-−])?(?P<whole>\d{1,3}(?:\.\d{3})+(?!\d)|\d{1,3}(?:,\d{3}){2,}(?!\d)|\d+)(?:(?P<mark>[.,])(?P<part>\d+)(?![.,]?\d))?"
                     r"(?:\s?(?P<unit>" + "|".join(sorted(map(re.escape, _UNITS), key=len, reverse=True)) + r")(?![\w/]))?", re.IGNORECASE)
_VOWELS = "aeiouáéíóúü"


class NothingToPronounce(ValueError):
    pass


def _shortened(words):
    """"veintiuno" before a noun: "veintiún millones"."""
    return re.sub("veintiuno$", "veintiún", re.sub(r"\buno$", "un", words))


def cardinal(number):
    if number >= 10 ** 6:
        high, number = divmod(number, 10 ** 6)
        words = "un millón" if high == 1 else _shortened(cardinal(high)) + " millones"
    elif number >= 1000:
        high, number = divmod(number, 1000)
        words = "mil" if high == 1 else _shortened(below_thousand(high)) + " mil"
    else:
        return below_thousand(number) if number else "cero"
    return f"{words} {cardinal(number)}" if number else words


def _pesos(said):
    """Dates and amounts in words; "$" is the peso where this voice is from, "US$" the dollar."""
    words = normalize_text(re.sub(r"(?:US|U\$S|USD)\s?\$?(?=\s?\d)", "$", said))
    return words if re.search(r"US|U\$S|d[oó]lar", said, re.IGNORECASE) else words.replace("dólares", "pesos").replace("dólar", "peso")


def _digits(digits):
    return " ".join(cardinal(int(d)) for d in digits)


def _number(match):
    whole = re.sub("[.,]", "", match["whole"])
    said = _digits(whole) if len(whole) > 12 or len(whole) > 1 and whole[0] == "0" else cardinal(int(whole))
    if match["part"]:
        said += (" punto " if match["mark"] == "." else " coma ") + (_digits(match["part"]) if match["part"][0] == "0" or len(match["part"]) > 2 else cardinal(int(match["part"])))
    if match["sign"]:
        said = "menos " + said
    if match["unit"]:
        said = _shortened(said) + " " + _UNITS[match["unit"].lower()][whole != "1" or bool(match["part"])]
    return f" {said} "


def _address(match):
    address = match.group(0)
    end = re.search(r"[.,;:!?)\"']*$", address).group(0)
    parts = re.findall(r"[^\W\d_]+|\d+|.", address[:len(address) - len(end)])
    return " " + " ".join(_IN_ADDRESS.get(p, p) for p in parts) + " " + end


def _letter(c):
    low = c.lower()
    if c.isascii() or not c.isalpha() or low in "áéíóúüñ":
        return c
    if low in _PLAIN:
        return _PLAIN[low]
    plain = "".join(b for b in unicodedata.normalize("NFKD", c) if not unicodedata.combining(b))
    return plain if plain.isascii() else " "  # letters of other alphabets belong to another voice


def _spelled(match):
    """A word nobody can say (TV, xt), or one letter: by the names of its letters."""
    word = match.group(0)
    if len(word) == 1 and word.lower() not in LETTERS or word.lower() == "y" or any(c in _VOWELS + "y" for c in word.lower()) and len(word) > 1:
        return word
    return " " + " ".join(LETTERS.get(c, c) for c in word.lower()) + " "


def in_full(written):
    """"Sr. López" in words, so that the text is not split after the stop."""
    return re.sub(r"\b(" + "|".join(_SHORT) + r")\.(?=\s+\S)", lambda m: _SHORT[m.group(1).lower()], written, flags=re.IGNORECASE)


def in_words(sentence, spelled=_spelled):
    """The sentence in Spanish words and a few marks. For ../es_la too; `spelled` writes out a word of consonants."""
    said = unicodedata.normalize("NFC", in_full(sentence))
    said = re.sub(r"\b[Cc]\+\+", "ce más más", _ADDRESS.sub(_address, said))
    said = re.sub(r"(?<=\d):(?=\d)", " ", _pesos(said))
    said = re.sub(r"(?<=\d)(?=[^\W\d_]{3})|(?<=[^\W\d_])(?=\d)", " ", said)
    said = _NUMBER.sub(_number, said)
    said = re.sub("[" + re.escape("".join(_SIGNS)) + "]", lambda m: f" {_SIGNS[m.group(0)]} ", said)
    said = re.sub(r"(?<=\w)[-.](?=\w)", " ", said)
    said = re.sub(r"[^\W\d_]+", spelled, "".join(map(_letter, said)))
    said = re.sub(r"[^\w\s,;:…–—().?!]|_", " ", said)
    if not any(c.isalpha() for c in said):
        raise NothingToPronounce(sentence)
    return said


def phonemize(sentence):
    phones = text.phonemize(in_words(sentence))
    return SimpleNamespace(ids=phones.ids, stress=phones.weight)
