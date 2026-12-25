"""Tiny Voca Fast for Android: Serbian, in both of its alphabets, for the voices of small_tts (written for this app). Serbian is written as it is
said; the accents, which are not written, are looked up in the dictionary of the package sr-accents (Factory Group, CC BY-SA 4.0,
packed by scripts/pack_accents.py)."""
import re
import struct
import unicodedata
import zlib
from bisect import bisect_right
from functools import lru_cache

from tvf.frontends.small import MARKS, SYMBOLS, frontend_fingerprint, inputs  # noqa: F401

PACKAGE = "sr-accents"
LETTERS = dict(b="be", c="ce", č="če", ć="će", d="de", đ="đe", f="ef", g="ge", h="ha", j="je", k="ka", l="el", m="em", n="en", p="pe", q="ku", r="er",
               s="es", š="eš", t="te", v="ve", w="duplo ve", x="iks", y="ipsilon", z="ze", ž="že")
_CUT = "\u200c"  # between two letters that are not one sound here: "нј" in "инјекција"
_CYRILLIC = dict(zip("абвгдђежзијклљмнњопрстћуфхцчџшйыэёюящіїєґъь",
                     "a b v g d đ e ž z i j k l lj m n nj o p r s t ć u f h c č dž š j i e jo ju ja šč i ji je g".split() + ["", ""]))
_CYRILLIC.update({"нј": f"n{_CUT}j", "лј": f"l{_CUT}j", "дж": f"d{_CUT}ž"})
LETTERS.update({c: LETTERS[latin] for c, latin in _CYRILLIC.items() if latin in LETTERS}, љ="elj", њ="enj", џ="dže")
_PLAIN = {"ł": "l", "ø": "o", "æ": "e", "œ": "e", "ß": "ss", "ı": "i", "ð": "d", "þ": "t", "ə": "a"}
_SOUNDS = {**{c: (c,) for c in "abdefijklmnoprstuvz"}, "c": ("ts",), "č": ("tʃ",), "ć": ("tɕ",), "đ": ("dʑ",), "g": ("ɡ",), "h": ("x",), "š": ("ʃ",), "ž": ("ʒ",),
           "q": ("k",), "w": ("v",), "x": ("k", "s"), "y": ("i",), "dž": ("dʒ",), "lj": ("ʎ",), "nj": ("ɲ",)}
# where "nj", "dž" are two sounds, at the end of a prefix
_TWO = re.compile("(?<=^in)(?=jek|junk)|(?<=^kon)(?=jug)|(?<=kon)(?=junk)|(?<=van)(?=jezič)|(?<=^tan)(?=jug)|(?<=nad)(?=živ|žnj)|(?<=pod)(?=žnj|žup|žan)")
_LEVEL = {"0": 0, "1": 8, "2": 9, "3": 10, "4": 11, "5": 12}
_VOWELS = "aeiou"

_ONES = "nula jedan dva tri četiri pet šest sedam osam devet deset jedanaest dvanaest trinaest četrnaest petnaest šesnaest sedamnaest osamnaest devetnaest".split()
_TENS = "dvadeset trideset četrdeset pedeset šezdeset sedamdeset osamdeset devedeset".split()
_HUNDREDS = "sto dvesta trista četiristo petsto šeststo sedamsto osamsto devetsto".split()
_GROUPS = ((10 ** 12, False, "bilion", "biliona", "biliona"), (10 ** 9, True, "milijarda", "milijarde", "milijardi"),
           (10 ** 6, False, "milion", "miliona", "miliona"), (1000, True, "hiljada", "hiljade", "hiljada"))
_NTH = {1: "prv", 2: "drug", 3: "treć", 4: "četvrt", 7: "sedm", 8: "osm", 100: "stot", 200: "dvestot", 300: "tristot"}
_MONTHS = "januar februar mart april maj jun jul avgust septembar oktobar novembar decembar".split()
_OF_MONTH = "januara februara marta aprila maja juna jula avgusta septembra oktobra novembra decembra".split()
#: one, two to four, more; and is it feminine
_UNITS = {"km": ("kilometar", "kilometra", "kilometara"), "m": ("metar", "metra", "metara"), "cm": ("centimetar", "centimetra", "centimetara"),
          "mm": ("milimetar", "milimetra", "milimetara"), "kg": ("kilogram", "kilograma", "kilograma"), "g": ("gram", "grama", "grama"), "mg": ("miligram", "miligrama", "miligrama"),
          "l": ("litar", "litra", "litara"), "ml": ("mililitar", "mililitra", "mililitara"), "km/h": ("kilometar na sat", "kilometra na sat", "kilometara na sat"),
          "m/s": ("metar u sekundi", "metra u sekundi", "metara u sekundi"), "°c": ("stepen", "stepena", "stepeni"), "°": ("stepen", "stepena", "stepeni"), "%": ("odsto",) * 3,
          "din": ("dinar", "dinara", "dinara"), "rsd": ("dinar", "dinara", "dinara"), "€": ("evro", "evra", "evra"), "eur": ("evro", "evra", "evra"), "$": ("dolar", "dolara", "dolara"),
          "usd": ("dolar", "dolara", "dolara"), "£": ("funta", "funte", "funti"), "h": ("sat", "sata", "sati"), "č": ("čas", "časa", "časova"), "min": ("minut", "minuta", "minuta"),
          "sek": ("sekunda", "sekunde", "sekundi"), "s": ("sekunda", "sekunde", "sekundi"), "kb": ("kilobajt", "kilobajta", "kilobajta"),
          "mb": ("megabajt", "megabajta", "megabajta"), "gb": ("gigabajt", "gigabajta", "gigabajta"), "tb": ("terabajt", "terabajta", "terabajta")}
_FEMININE = frozenset(("£", "s", "sek"))
_SIGNS_BY_NUMBERS = frozenset(("%", "°", "°c", "€", "$", "£"))  # these are said with the setting "as written" too
_SHORT = {"npr": "na primer", "itd": "i tako dalje", "tj": "to jest", "dr": "doktor", "mr": "magistar", "prof": "profesor", "gđa": "gospođa", "ul": "ulica", "br": "broj",
          "str": "strana", "sl": "slično", "tzv": "takozvani", "god": "godina", "tel": "telefon", "čl": "član", "inž": "inženjer", "sv": "sveti", "mil": "miliona", "mlrd": "milijardi",
          "bul": "bulevar", "tač": "tačka", "red": "redni"}
_WITHOUT_STOP = frozenset("npr itd tj dr mr".split())
_CAPITALS = {"EU": "e u", "SAD": "es a de", "USB": "u es be", "UN": "u en", "AI": "a i", "IT": "i te", "ID": "i de", "URL": "u er el", "CPU": "ce pe u", "GPU": "ge pe u", "APK": "a pe ka",
             "API": "a pe i", "USD": "u es de", "OK": "okej"}
_SIGNS = {"/": "kosa crta", "\\": "obrnuta kosa crta", "@": "et", "_": "donja crta", "=": "jednako", "&": "i", "#": "taraba", "+": "plus", "~": "tilda", "%": "odsto",
          "*": "zvezdica", "$": "dolar", "€": "evro", "£": "funta", "<": "manje od", ">": "veće od", "|": "uspravna crta", "°": "stepeni", "×": "puta", "÷": "podeljeno sa", "§": "paragraf"}
_IN_ADDRESS = {**_SIGNS, ".": "tačka", "-": "crtica", ":": "dve tačke", "?": "upitnik"}
_ADDRESS = re.compile(r"(?<![\w@.])(?:https?://\S+|www\.\S+|[\w.+-]+@[\w-]+(?:\.[\w-]+)+|[^\W\d_][\w-]*(?:\.[\w-]+)*\.(?:rs|srb|com|org|net|info|io|app|dev|tv|ai|me|ba|hr|eu|kz|ru)\b(?:/\S*)?)",
                      re.IGNORECASE)
_WORD = r"[^\W\d_]"
_NUMBER = re.compile(r"(?P<money>[$€£]\s?)?(?P<sign>(?<![\w.,)-])[-−])?(?P<whole>\d{1,3}(?:\.\d{3})+(?!\d)|\d{1,3}(?:,\d{3}){2,}(?!\d)|\d{1,3},\d{3}(?=\.\d)|\d+)(?:(?P<mark>[.,])(?P<part>\d+)(?![.,]?\d))?"
                     r"(?:\s?(?P<unit>" + "|".join(sorted(map(re.escape, _UNITS), key=len, reverse=True)) + r")(?![\w/]))?", re.IGNORECASE)
_expand = True


class NothingToPronounce(ValueError):
    pass


def expand(on):
    """Settings > Reading text > Abbreviations: in full, or as written."""
    global _expand
    _expand = on


# --- numbers ---

def _form(number, forms):
    if number % 10 == 1 and number % 100 != 11:
        return forms[0]
    return forms[1] if 2 <= number % 10 <= 4 and not 12 <= number % 100 <= 14 else forms[2]


def _below_1000(number, feminine):
    words = [_HUNDREDS[number // 100 - 1]] if number > 99 else []
    number %= 100
    if number > 19:
        words.append(_TENS[number // 10 - 2])
        number %= 10
    if number:
        words.append({1: "jedna", 2: "dve"}.get(number, _ONES[number]) if feminine else _ONES[number])
    return words


def cardinal(number, feminine=False):
    if not number:
        return "nula"
    words = []
    for size, group_feminine, *forms in _GROUPS:
        many, number = divmod(number, size)
        if many == 1:
            words.append("hiljadu" if size == 1000 else forms[0])
        elif many:
            words += [cardinal(many, group_feminine), _form(many, forms)]
    return " ".join(words + _below_1000(number, feminine))


def ordinal(number, ending="i"):
    """"dvadeset četvrti"; the ending: i, a, o, e, og, om, u."""
    last = number % 100 if number % 100 and number % 100 <= 20 else number % 10 or number % 100 or number % 1000
    if not last:
        return cardinal(number)[:-1] + "iti" if number == 1000 else cardinal(number)
    stem = _NTH.get(last) or cardinal(last) + ("t" if last >= 100 else "")
    if stem == "treć":
        ending = {"o": "e", "og": "eg", "om": "em"}.get(ending, ending)
    return (cardinal(number - last) + " " if number > last else "") + stem + ending


def _digits(digits):
    return " ".join(_ONES[int(d)] for d in digits)


def _number(match):
    whole, part = re.sub("[.,]", "", match["whole"]), match["part"]
    unit = (match["unit"] or (match["money"] or "").strip()).lower()
    if unit not in _SIGNS_BY_NUMBERS and not _expand and match["unit"]:
        unit, rest = "", " " + match["unit"]
    else:
        rest = ""
    said = _digits(whole) if len(whole) > 15 or len(whole) > 1 and whole[0] == "0" else cardinal(int(whole), unit in _FEMININE and not part)
    if part:
        said += (" tačka " if match["mark"] == "." else " zarez ") + (_digits(part) if part[0] == "0" or len(part) > 3 else cardinal(int(part)))
    if match["sign"]:
        said = "minus " + said
    if unit:
        said += " " + (_UNITS[unit][1] if part else _form(int(whole), _UNITS[unit]))
    if match["money"] and match["unit"]:
        said += " " + match["unit"]
    return f" {said}{rest} "


def _date(match):
    day, month, year = int(match[1]), int(match[2]), match[3]
    if not (1 <= day <= 31 and 1 <= month <= 12):
        return match[0]
    return f"{ordinal(day)} {ordinal(month)}" + (f" {ordinal(int(year), 'e')}" if year else "") + match[4]


def _nth(match):
    """"24. decembra", "2026. godine", "5. sprat": which one, with the ending of the word after it."""
    word = to_latin(match[2]).lower()
    if word in _OF_MONTH or word in ("veka", "razreda", "sprata", "dana", "reda", "meseca"):
        ending = "og"
    elif word in ("veku", "razredu", "spratu", "danu", "redu", "mesecu", "mestu"):
        ending = "om"
    else:
        ending = {"a": "a", "e": "e", "o": "o", "u": "u"}.get(word[-1], "i")
    return ordinal(int(match[1]), ending) + " " + match[2]


# --- letters and words ---

def to_latin(text):
    if text.isascii():
        return text

    def one(match):
        found = match.group(0)
        latin = _CYRILLIC.get(found.lower(), found)
        return latin if found.islower() else latin.upper() if len(found) > 1 and found.isupper() else latin[:1].upper() + latin[1:]
    # "ЊЕГОШ" as "NJEGOŠ": small second letters would hide that the word is in capitals
    text = re.sub("[нН][јЈ]|[лЛ][јЈ]|[дД][жЖ]|[\u0400-\u045f\u0490\u0491]", one, unicodedata.normalize("NFC", text))
    return "".join(map(_letter, text))


def _letter(c):
    low = c.lower()
    if c.isascii() or not c.isalpha() or low in "čćšžđ":
        return c
    plain = _PLAIN.get(low) or "".join(b for b in unicodedata.normalize("NFKD", c) if not unicodedata.combining(b))
    return plain if plain.isascii() else " "  # letters of other alphabets belong to another voice


def _address(match):
    address = match.group(0)
    end = re.search(r"[.,;:!?)\"']*$", address).group(0)
    parts = re.findall(r"[^\W\d_]+|\d+|.", address[:len(address) - len(end)])
    return " " + " ".join(_IN_ADDRESS.get(p, p) for p in parts) + " " + end


def in_full(text):
    """Short forms, and "24. decembra", in words, so that the text is not split after their stops."""
    def short(match):
        word = to_latin(match[1]).lower()
        stop = match[2] or text[match.end():][:1] == "."
        if word not in _SHORT or not stop and (word not in _WITHOUT_STOP or match[1].isupper()):
            return match[0]
        return _SHORT[word] if _expand else match[1]
    text = re.sub(rf"(?<![\w.])({_WORD}{{2,4}})(\.(?=\s*[\w,;:)]))?(?!\w|\.\w)", short, text)
    text = re.sub(r"(?<![\w.,:])(\d{1,2})\.\s?(\d{1,2})\.(?:\s?(\d{4})(?!\d)\.?)?()(?=\W|$)", _date, text)
    text = re.sub(r"(?<![\w.,:])(\d{1,2})\.(\d{1,2})\.(\d{4})()(?![\w.])", _date, text)
    return re.sub(rf"(?<![\w.,:])(\d{{1,4}})\.\s+({_WORD}+)", lambda m: _nth(m) if m[2][0].islower() else m[0], text)


def _spelled(match):
    """A word nobody can say (TV, xt), and one letter, by the names of the letters."""
    word = match.group(0)
    low = word.lower()
    if word in _CAPITALS:
        return _CAPITALS[word]
    if any(c in _VOWELS for c in low) or low in ("s", "k", "hm", "hmm", "pst", "psst", "ššš", "brr", "grr") or word == "":
        return word
    if "r" in low and (_accents(low) and (len(low) > 2 or not word.isupper()) or len(low) > 4 and not word.isupper()):
        return word  # "krv", "prst", "rt"
    return " " + " ".join(LETTERS.get(c, c) for c in low) + " "


def in_words(sentence):
    said = to_latin(in_full(sentence))
    said = re.sub(r"\b[Cc]\+\+", "ce plus plus", _ADDRESS.sub(_address, said))
    said = re.sub(r"(?<=\d):(?=\d)", " ", said)
    said = re.sub(r"(?<![\d.])\d+(?:\.\d+){2,}(?![\d.]*\d)", lambda m: m[0] if re.fullmatch(r"\d{1,3}(\.\d{3})+", m[0]) else m[0].replace(".", " tačka "), said)
    said = re.sub(r"(?<![\w.,-])(\d{1,4})\s?[-–]\s?(\d{1,4})(?![\w-]|[.,]\d)", lambda m: f"{m[1]} do {m[2]}" if int(m[1]) < int(m[2]) else m[0], said)
    said = _NUMBER.sub(_number, re.sub(rf"(?<={_WORD})(?=\d)", " ", said))
    said = re.sub("[" + re.escape("".join(_SIGNS)) + "]", lambda m: f" {_SIGNS[m.group(0)]} ", said)
    said = re.sub(rf"(?<=\w)[-.'’](?=\w)", " ", said)
    return re.sub(f"{_WORD}[^\\W\\d_{_CUT}]*(?:{_CUT}{_WORD}+)*", _spelled, said)


# --- sounds ---

class _Accents:
    """accents.bin: see scripts/pack_accents.py."""
    def __init__(self, path):
        self.path = path
        with open(path, "rb") as file:
            file.seek(-4, 2)
            end = file.tell()
            start = struct.unpack("<I", file.read(4))[0]
            file.seek(start)
            lines = [line.split(b"\t") for line in zlib.decompress(file.read(end - start)).split(b"\n")]
        self.first, self.places = [line[0] for line in lines], [(int(line[1]), int(line[2])) for line in lines]

    @lru_cache(maxsize=64)
    def _block(self, number):
        with open(self.path, "rb") as file:
            file.seek(self.places[number][0])
            return b"\n" + zlib.decompress(file.read(self.places[number][1])) + b"\n"

    def find(self, word):
        form = word.encode("utf-8")
        number = bisect_right(self.first, form) - 1
        if number < 0:
            return ""
        block, wanted = self._block(number), b"\n" + form + b"\t"
        at = block.find(wanted)
        return block[at + len(wanted):block.index(b"\n", at + 1)].decode() if at >= 0 else ""


_dictionary = None


def prepare(voices):
    global _dictionary
    if _dictionary is None:
        _dictionary = _Accents(voices / PACKAGE / "accents.bin")


@lru_cache(maxsize=8192)
def _accents(word):
    """A digit for each syllable of a known word, or ""."""
    return _dictionary.find(word) if _dictionary else ""


def word_sounds(word):
    """[(sound, level)] of a word: the accent goes to the sound its syllable is built on."""
    low = word.lower()
    accents = _accents(low.replace(_CUT, ""))
    low = _TWO.sub(_CUT, low)
    sounds, i = [], 0
    while i < len(low):
        pair, c = low[i:i + 2], low[i]
        if pair in _SOUNDS:
            sounds += _SOUNDS[pair]
            i += 2
            continue
        if c == "r" and len(low) > 1 and (low[i - 1] if i else "b") not in _VOWELS + _CUT and low[i + 1:i + 2] not in tuple(_VOWELS):
            sounds.append("r̩")
        else:
            sounds += _SOUNDS.get(c, ())
        i += 1
    syllables = [i for i, sound in enumerate(sounds) if sound in _VOWELS or sound == "r̩"]
    levels = dict(zip(syllables, accents)) if len(accents) == len(syllables) else {}
    return [(sound, _LEVEL[levels.get(i, "0")]) for i, sound in enumerate(sounds)]


def phonemize(sentence):
    said = in_words(sentence).replace("„", '"').replace("“", '"').replace("”", '"').replace("«", '"').replace("»", '"').replace("...", "…")
    said = re.sub(r"\s[-–]\s", " — ", said)
    parts = [part if part in MARKS else word_sounds(part) for part in re.findall("[" + re.escape("".join(MARKS)) + rf"]|{_WORD}(?:{_CUT}?{_WORD})*", said)]
    words = [part for part in parts if not isinstance(part, str)]
    if len(words) == 1 and len(words[0]) == 1:  # a vowel alone, "а" or "и", is hardly heard without an accent
        words[0][0] = (words[0][0][0], _LEVEL["4"])
    phones = inputs(parts)
    if phones is None:
        raise NothingToPronounce(sentence)
    return phones
