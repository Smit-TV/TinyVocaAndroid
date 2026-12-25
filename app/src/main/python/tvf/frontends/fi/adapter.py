"""Tiny Voca Fast for Android: what api.py needs of the Finnish tiny-voca, whose published text.py is next to this one. eSpeak NG reads
numbers; dates, units, short forms, signs and addresses are written out here."""
import re
import unicodedata

from . import text as published
from .text import SYMBOLS, NothingToPronounce, frontend_fingerprint  # noqa: F401

_SHORT = {"esim": "esimerkiksi", "tri": "tohtori", "prof": "professori", "jne": "ja niin edelleen", "yms": "ynnä muuta sellaista", "ym": "ynnä muuta", "mm": "muun muassa",
          "ns": "niin sanottu", "vrt": "vertaa", "ks": "katso", "klo": "kello", "nro": "numero", "puh": "puhelin", "ts": "toisin sanoen", "eli": "eli", "s": "sivu",
          "em": "edellä mainittu", "ko": "kyseessä oleva", "huom": "huomaa", "milj": "miljoonaa", "mrd": "miljardia"}
_UNITS = {"km": ("kilometri", "kilometriä"), "m": ("metri", "metriä"), "cm": ("senttimetri", "senttimetriä"), "mm": ("millimetri", "millimetriä"), "kg": ("kilo", "kiloa"),
          "g": ("gramma", "grammaa"), "mg": ("milligramma", "milligrammaa"), "l": ("litra", "litraa"), "dl": ("desilitra", "desilitraa"), "ml": ("millilitra", "millilitraa"),
          "km/h": ("kilometri tunnissa", "kilometriä tunnissa"), "°c": ("aste", "astetta"), "°": ("aste", "astetta"), "%": ("prosentti", "prosenttia"), "€": ("euro", "euroa"),
          "$": ("dollari", "dollaria"), "£": ("punta", "puntaa"), "kb": ("kilotavu", "kilotavua"), "mb": ("megatavu", "megatavua"), "gb": ("gigatavu", "gigatavua"),
          "tb": ("teratavu", "teratavua"), "min": ("minuutti", "minuuttia"), "h": ("tunti", "tuntia")}
_UNIT = re.compile(r"(?<![\w.,:])(\d[\d ]*(?:,\d+)?)\s?(" + "|".join(sorted(map(re.escape, _UNITS), key=len, reverse=True)) + r")(?![\w/])", re.IGNORECASE)
_MONTHS = "tammi helmi maalis huhti touko kesä heinä elo syys loka marras joulu".split()
_ORDINALS = "ensimmäinen toinen kolmas neljäs viides kuudes seitsemäs kahdeksas yhdeksäs kymmenes".split()
_SIGNS = {".": "piste", "/": "kauttaviiva", "@": "ät", "-": "viiva", "_": "alaviiva", ":": "kaksoispiste", "?": "kysymysmerkki", "=": "on yhtä kuin", "&": "ja", "%": "prosentti",
          "#": "risuaita", "+": "plus", "~": "aaltoviiva"}
_IN_TEXT = {**{k: v for k, v in _SIGNS.items() if k in "/@#~=&+%"}, "*": "tähti", "$": "dollari", "€": "euro", "£": "punta", "<": "pienempi kuin", ">": "suurempi kuin",
            "|": "pystyviiva", "\\": "kenoviiva", "×": "kertaa", "÷": "jaettuna", "°": "astetta"}
_ADDRESS = re.compile(r"(?<![\w@.])(?:https?://\S+|www\.\S+|[\w.+-]+@[\w-]+(?:\.[\w-]+)+|[^\W\d_][\w-]*(?:\.[\w-]+)*\.(?:fi|eu|com|org|net|info|io|app|dev|tv|ai|kz|ru)\b(?:/\S*)?)",
                      re.IGNORECASE)
_expand = True


def expand(on):
    """Settings > Reading text > Abbreviations: in full, or as written."""
    global _expand
    _expand = on


def in_full(text):
    """The text with its short forms in words, or without their stops, so that it is not split after them."""
    return re.sub(r"(?<![\w.])(" + "|".join(_SHORT) + r")\.(?=\s+\S)", lambda m: _SHORT[m.group(1).lower()] if _expand else m.group(1), text, flags=re.IGNORECASE)


def _ordinal(day):
    if day <= 10:
        return _ORDINALS[day - 1]
    if day < 20:
        return ("yhdes" if day == 11 else "kahdes" if day == 12 else _ORDINALS[day - 11]) + "toista"
    return ("kahdes" if day < 30 else "kolmas") + "kymmenes" + (_ORDINALS[day % 10 - 1] if day % 10 else "")


def _date(match):
    day, month, year = int(match.group(1)), int(match.group(2)), match.group(3)
    if not (1 <= day <= 31 and 1 <= month <= 12):
        return match.group(0)
    return f"{_ordinal(day)} {_MONTHS[month - 1]}kuuta {year}"


def _address(match):
    address = match.group(0)
    end = re.search(r"[.,;:!?)\"']*$", address).group(0)
    parts = re.findall(r"[^\W\d_]+|\d+|.", address[:len(address) - len(end)])
    return " " + " ".join(_SIGNS.get(p, p) for p in parts) + " " + end


def _letter(c):
    if c.isascii() or not c.isalpha() or c.lower() in "äöåšžüéõ":
        return c
    plain = {"ø": "ö", "æ": "ä", "ß": "ss", "ł": "l", "đ": "d", "ð": "d", "þ": "t", "ı": "i", "œ": "ö"}.get(c.lower())
    plain = plain or "".join(b for b in unicodedata.normalize("NFKD", c) if not unicodedata.combining(b))
    return plain if plain.isascii() or plain in "äö" else " "  # other alphabets belong to other voices


def phonemize(sentence):
    said = unicodedata.normalize("NFC", in_full(sentence)).replace("−", "-")
    said = _ADDRESS.sub(_address, said)
    said = re.sub(r"\b[Cc]\+\+", "C plus plus", said)
    said = re.sub(r"(?<![\d.])(\d{1,2})\.(\d{1,2})\.(\d{4})(?!\.?\d)", _date, said)
    said = re.sub(r"([$€£])\s?(\d[\d ]*(?:[.,]\d+)?)", r"\2 \1", said)
    said = _UNIT.sub(lambda m: f"{m.group(1)} {_UNITS[m.group(2).lower()][m.group(1).strip() != '1']}", said)
    said = re.sub(r"(?<=[^\W\d_])(?=\d)|(?<=\d)(?=[^\W\d_])", " ", said)
    said = "".join(f" {_IN_TEXT[c]} " if c in _IN_TEXT else _letter(c) for c in said)
    said = re.sub(r"(?<=[^\W\d_])\.(?=[^\W\d_])", " ", said)
    if not any(c.isalnum() for c in said):
        raise NothingToPronounce(sentence)
    phones = published.phonemize(said)
    if phones.unknown:  # a sound of a foreign name that the voice does not have
        kept = [i for i, s in enumerate(phones.symbols) if s != "<unk>"]
        phones = published.Phonemized(*(tuple(row[i] for i in kept) for row in (phones.symbols, phones.ids, phones.stress)), ())
    return phones
