"""German front end (``TINY_VOCA_FRONTEND=de``): text -> eSpeak NG IPA phonemes.

Two ways to run eSpeak NG, chosen with ``TINY_VOCA_ESPEAK`` (``native`` or ``wasm``):

- ``native`` (the default when the ``espeakng-loader`` package is installed): the eSpeak NG 1.52.0 library
  in-process, about 0.05 ms per text piece. Once short ü (``ʏ``, which the training build writes as ``y``) is
  mapped, its output equals the training build's for 98.6 % of the pieces of the training text; the rest are
  small stress and dictionary differences of the newer version.
- ``wasm``: the build the model was trained on, the eSpeak NG WebAssembly build in npm ``espeak-ng`` 1.0.2
  (eSpeak NG 1.52-dev; ``npm install`` in the repository root), run through ``tools/espeak-de.mjs`` with exactly
  these flags, about 20 ms per piece:

    --phonout out --sep=_ -q -b 1 --ipa -v de -f in.txt

``normalize_de``
is deliberately small and table-driven so it can be ported line by line to
TypeScript: abbreviations, ordinals before month names, units and symbols.
Everything else (cardinal numbers, decimals, years) is left to eSpeak.

The symbol inventory is frozen in ``de_symbols.json`` (generated once from the
training corpus by ``tools/de_inventory.py``); it is append-only like the
English one.
"""

import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
INVENTORY_FILE = HERE / "de_symbols.json"
ESPEAK_FLAGS = ["--phonout", "out", "--sep=_", "-q", "-b", "1", "--ipa", "-v", "de", "-f", "in.txt"]
ESPEAK_BUILD = "espeak-ng npm 1.0.2 (eSpeak NG 1.52-dev, WebAssembly)"
NORMALIZER_VERSION = 1


def inventory():
    if not INVENTORY_FILE.exists():
        return None
    data = json.loads(INVENTORY_FILE.read_text(encoding="utf-8"))
    return data


# --- numbers --------------------------------------------------------------

_ONES = ["null", "eins", "zwei", "drei", "vier", "fünf", "sechs", "sieben", "acht", "neun", "zehn",
         "elf", "zwölf", "dreizehn", "vierzehn", "fünfzehn", "sechzehn", "siebzehn", "achtzehn", "neunzehn"]
_TENS = ["", "", "zwanzig", "dreißig", "vierzig", "fünfzig", "sechzig", "siebzig", "achtzig", "neunzig"]


def cardinal(n):
    if n < 0:
        return "minus " + cardinal(-n)
    if n < 20:
        return _ONES[n]
    if n < 100:
        ones, tens = n % 10, n // 10
        return (("ein" if ones == 1 else _ONES[ones]) + "und" if ones else "") + _TENS[tens]
    if n < 1000:
        hundreds, rest = divmod(n, 100)
        return ("ein" if hundreds == 1 else _ONES[hundreds]) + "hundert" + (cardinal(rest) if rest else "")
    if n < 1_000_000:
        thousands, rest = divmod(n, 1000)
        return ("ein" if thousands == 1 else cardinal(thousands)) + "tausend" + (cardinal(rest) if rest else "")
    return str(n)  # eSpeak reads larger numbers itself


def ordinal(n, ending="ten"):
    """Dative/accusative ordinal (``am vierundzwanzigsten``). ``ending`` is the
    suffix for numbers below 20; 20 and up take ``s`` in front of it."""
    words = cardinal(n)
    irregular = {"eins": "ers", "drei": "drit", "sieben": "sieb", "acht": "ach"}
    for tail, stem in irregular.items():
        if n % 100 < 20 and words.endswith(tail):
            return words[: -len(tail)] + stem + ending
    if n % 100 < 20 and n % 100 != 0:
        return words + ending
    return words + "s" + ending


MONTHS = ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober",
          "November", "Dezember", "Jan", "Feb", "Mär", "Apr", "Jun", "Jul", "Aug", "Sep", "Sept", "Okt", "Nov", "Dez")
MONTH_NAMES = ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober",
               "November", "Dezember")

# Longest first. Applied on word boundaries, case-sensitive.
ABBREVIATIONS = [
    ("z. B.", "zum Beispiel"), ("z.B.", "zum Beispiel"), ("d. h.", "das heißt"), ("d.h.", "das heißt"),
    ("u. a.", "unter anderem"), ("u.a.", "unter anderem"), ("v. a.", "vor allem"), ("v.a.", "vor allem"),
    ("o. Ä.", "oder Ähnliches"), ("o.Ä.", "oder Ähnliches"), ("u. U.", "unter Umständen"), ("u.U.", "unter Umständen"),
    ("bzw.", "beziehungsweise"), ("usw.", "und so weiter"), ("etc.", "et cetera"), ("ca.", "circa"),
    ("evtl.", "eventuell"), ("ggf.", "gegebenenfalls"), ("inkl.", "inklusive"), ("exkl.", "exklusive"),
    ("zzgl.", "zuzüglich"), ("vgl.", "vergleiche"), ("Nr.", "Nummer"), ("Str.", "Straße"), ("Tel.", "Telefon"),
    ("Dr.", "Doktor"), ("Prof.", "Professor"), ("Hr.", "Herr"), ("Fr.", "Frau"), ("St.", "Sankt"),
    ("Mio.", "Millionen"), ("Mrd.", "Milliarden"), ("Tsd.", "Tausend"), ("max.", "maximal"), ("min.", "minimal"),
    ("bspw.", "beispielsweise"), ("sog.", "sogenannte"), ("u.", "und"),
]
UNITS = {"km": "Kilometer", "m": "Meter", "cm": "Zentimeter", "mm": "Millimeter", "kg": "Kilogramm", "g": "Gramm",
         "l": "Liter", "ml": "Milliliter", "h": "Stunden", "min": "Minuten", "s": "Sekunden", "ms": "Millisekunden",
         "px": "Pixel", "pt": "Punkt", "MB": "Megabyte", "GB": "Gigabyte", "KB": "Kilobyte", "TB": "Terabyte",
         "kHz": "Kilohertz", "Hz": "Hertz", "km/h": "Kilometer pro Stunde"}
SYMBOLS = {"%": " Prozent", "€": " Euro", "$": " Dollar", "£": " Pfund", "°C": " Grad Celsius", "°": " Grad",
           "&": " und ", "+": " plus ", "§": " Paragraf ", "#": " Nummer ", "@": " at "}

_ORDINAL_DATE = re.compile(r"\b(\d{1,2})\.\s?(" + "|".join(MONTHS) + r")\b\.?")
_NUMERIC_DATE = re.compile(r"\b(\d{1,2})\.(\d{1,2})\.(\d{2,4})?\b")
_TIME = re.compile(r"\b(\d{1,2}):(\d{2})(\s?Uhr)?\b")
_UNIT = re.compile(r"(\d)\s?(" + "|".join(sorted(map(re.escape, UNITS), key=len, reverse=True)) + r")(?![\wÄÖÜäöüß])")
_DIGIT_GROUP = re.compile(r"\b(\d{1,3}(?:\.\d{3})+)\b")


def normalize_de(text):
    for short, long in ABBREVIATIONS:
        text = re.sub(r"(?<![\wÄÖÜäöüß])" + re.escape(short) + r"(?![\wÄÖÜäöüß])", long, text)
    text = _ORDINAL_DATE.sub(lambda m: ordinal(int(m[1])) + " " + _month(m[2]), text)

    def numeric_date(m):
        day, month = int(m[1]), int(m[2])
        if not (1 <= day <= 31 and 1 <= month <= 12):
            return m[0]
        year = (" " + m[3]) if m[3] else ""
        return f"{ordinal(day)} {MONTH_NAMES[month - 1]}{year}"
    text = _NUMERIC_DATE.sub(numeric_date, text)

    def clock(m):
        hours, minutes = int(m[1]), int(m[2])
        if hours > 24 or minutes > 59:
            return m[0]
        return f"{cardinal(hours)} Uhr" + (f" {cardinal(minutes)}" if minutes else "")
    text = _TIME.sub(clock, text)
    text = _DIGIT_GROUP.sub(lambda m: m[1].replace(".", ""), text)
    text = _UNIT.sub(lambda m: m[1] + " " + UNITS[m[2]], text)
    for symbol, word in SYMBOLS.items():
        text = text.replace(symbol, word)
    return re.sub(r"\s+", " ", text).strip()


def _month(name):
    for full in MONTH_NAMES:
        if full.startswith(name):
            return full
    return name


# --- eSpeak ---------------------------------------------------------------
# Tiny Voca Fast: the Node worker and the ctypes loader are left out; the same eSpeak NG library answers through espeakcli.

def _native_ipa(piece):
    """The training build's output for ``piece``: clauses joined by a space, short ü written as y."""
    from tvf.frontends import espeakcli
    return " ".join(espeakcli.ipa(piece.strip(), "de").split()).replace("??", "ʊɐ").replace("ʏ", "y")


def espeak_ipa(piece):
    """IPA with ``_`` between phonemes and spaces between words, for one text piece."""
    return _native_ipa(piece)


def espeak_ipa_many(pieces):
    return [_native_ipa(piece) for piece in pieces]
