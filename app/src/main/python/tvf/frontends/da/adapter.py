"""Tiny Voca Fast for Android: what api.py needs of tiny-voca-da, whose published files are next to this one (danish_g2p.py is ours).
The pronunciation dictionary (NST, 216,000 entries) and the reading model come as the package da-g2p; the dictionary is searched in
the file. Addresses, signs, units, amounts and spelled words are written out here. English is recognised by its commonest words
and spellings, where the published code uses lingua, which there is no Android version of."""
import mmap
import re
import unicodedata
from functools import lru_cache

from . import danish_g2p, danish_lexicon, danish_numbers, text as published
from .languages import DANISH

PACKAGE = "da-g2p"
SYMBOLS = DANISH.symbols
_NAMES = {"a": '"a:?', "b": '"be:?', "c": '"se:?', "d": '"de:?', "e": '"e:?', "f": '"Ef', "g": '"ge:?', "h": '"hO:?', "j": '"jOD', "k": '"kO:?',
          "l": '"El', "m": '"Em', "n": '"En', "o": '"o:?', "p": '"pe:?', "q": '"ku:?', "r": '"E6', "s": '"Es', "t": '"te:?', "u": '"u:?', "v": '"ve:?',
          "w": '"d6$b@ld$%ve:?', "x": '"Egs', "y": '"y:?', "z": '"sEd', "æ": '"E:?', "ø": '"2:?', "å": '"O:?'}  # in the dictionary some are words: "m" medium
_PLAIN = {"ł": "l", "đ": "d", "œ": "ø", "ß": "ss", "ı": "i", "ð": "d", "þ": "t"}
_SIGNS = {".": "punktum", "/": "skråstreg", "@": "snabel-a", "-": "bindestreg", "_": "understreg", ":": "kolon", "?": "spørgsmålstegn", "=": "lig med",
          "&": "og", "%": "procent", "#": "havelåge", "+": "plus", "~": "tilde"}
_IN_TEXT = {**{k: v for k, v in _SIGNS.items() if k in "/@_#~"}, "$": "dollar", "€": "euro", "£": "pund", "*": "stjerne", "<": "mindre end",
            ">": "større end", "|": "lodret streg", "\\": "omvendt skråstreg", "×": "gange", "÷": "divideret med"}
_ADDRESS = re.compile(r"(?<![\w@.])(?:https?://\S+|www\.\S+|[\w.+-]+@[\w-]+(?:\.[\w-]+)+|[^\W\d_][\w-]*(?:\.[\w-]+)*\.(?:dk|eu|com|org|net|info|io|app|dev|tv|ai|kz|ru)\b(?:/\S*)?)",
                      re.IGNORECASE)
_UNITS = {**danish_numbers._UNITS, "m": "meter", "l": "liter", "g": "gram", "mg": "milligram", "ml": "milliliter", "cl": "centiliter", "dl": "deciliter",
          "km/t": "kilometer i timen", "m/s": "meter i sekundet", "kb": "kilobyte", "mb": "megabyte", "gb": "gigabyte", "tb": "terabyte"}
_UNIT = re.compile(r"(?<=\d)\s?(" + "|".join(sorted(map(re.escape, _UNITS), key=len, reverse=True)) + r")(?![\w/])", re.IGNORECASE)
danish_numbers._UNITS = {}  # the published code writes them out anywhere, also "MM" alone
_SHORT = re.compile(r"(?<![\w.])(" + "|".join(sorted(map(re.escape, DANISH.expansions), key=len, reverse=True)) + r")\.(?=\s+\S|$)", re.IGNORECASE)
_expand = True
_ENGLISH = frozenset("the and of to is are you your that it this was were with what my be by not we they he she his will would can could or on if when how there "
                     "which where who why about from do does did don't i'm it's please has had their our been than then these those".split())
_DANISH = frozenset("og er det at en et den der som på til med har ikke jeg du vi de af var kan skal vil om så fra han hun min din sin mig dig sig hvad hvor "
                    "hvordan hvorfor når efter eller også men blev bliver være havde os jer dem deres vores i for".split())
_ENGLISH_SPELLING = re.compile(r"w|^(?:th|sh)|ough|(?:th|sh|ck|ay|tch|ies)$")


class NothingToPronounce(ValueError):
    pass


def frontend_fingerprint():
    return published.frontend_fingerprint(DANISH)


class _Dictionary:
    """nst.tsv: "key TAB spelling, if it has capitals TAB sounds", sorted by the bytes of the key."""

    def __init__(self, path):
        with open(path, "rb") as file:
            self.data = mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ)

    @lru_cache(maxsize=8192)
    def find(self, key):
        data, wanted = self.data, key.casefold().encode("utf-8")
        low, high = 0, len(data)
        while low < high:  # to the first line whose key is not before the wanted one
            start = data.rfind(b"\n", low, (low + high) // 2) + 1 or low
            end = data.find(b"\n", start) + 1 or len(data)
            if data[start:end].partition(b"\t")[0] < wanted:
                low = end
            else:
                high = start
        first = None
        while low < len(data):
            end = data.find(b"\n", low) + 1 or len(data)
            found, spelling, sounds = data[low:end].decode("utf-8").rstrip("\n").split("\t")
            if found.encode("utf-8") != wanted:
                break
            if (spelling or found) == key:
                return sounds
            first, low = first or sounds, end
        return first


_dictionary = None


def _lookup(key):
    sounds = _NAMES.get(key.lower()) if len(key) == 1 else None
    sounds = sounds or _dictionary.find(key)
    return sounds and {"orthography": key, "sampa": sounds, "source_id": "", "match": "exact"}


@lru_cache(maxsize=1024)
def _english(text):
    """1 for English, 0 for anything else."""
    words = re.findall(r"[^\W\d_]+(?:'[^\W\d_]+)?", text.lower())
    if len(words) == 1:
        return float(bool(len(words[0]) > 2 and _ENGLISH_SPELLING.search(words[0])))
    english, danish = (sum(w in some for w in words) for some in (_ENGLISH, _DANISH))
    return float(english > 0 and english > 2 * danish and english * 6 >= len(words))


danish_lexicon._lexicon = lambda: ((), (), (), 7)  # 7 words: the longest entry
danish_lexicon._lookup_nst = _lookup
danish_lexicon.english_confidence = _english
danish_lexicon.ENGLISH_VOICE = "en-gb"  # what the espeak-ng program takes for its "en"


def prepare(voices):
    global _dictionary
    danish_g2p.DIRECTORY = voices / PACKAGE
    _dictionary = _Dictionary(voices / PACKAGE / "nst.tsv")


def expand(on):
    """Settings > Reading text > Abbreviations: in full, or as written."""
    global _expand
    _expand = on


def in_full(text):
    """The text with its short forms in words, or without their stops, so that it is not split after them."""
    return _SHORT.sub(lambda m: DANISH.expansions[m.group(1).lower()] + ("" if m.end() < len(text) else ".") if _expand else m.group(1), text)


def _address(match):
    address = match.group(0)
    end = re.search(r"[.,;:!?)\"']*$", address).group(0)
    parts = re.findall(r"[^\W\d_]+|\d+|.", address[:len(address) - len(end)])
    return " " + " ".join(_SIGNS.get(p, p) for p in parts) + " " + end


def _letter(c):
    if c.isascii() or not c.isalpha() or c.lower() in "æøåéüöä":
        return c
    if c.lower() in _PLAIN:
        return _PLAIN[c.lower()]
    plain = "".join(b for b in unicodedata.normalize("NFKD", c) if not unicodedata.combining(b))
    return plain if plain.isascii() else " "  # other alphabets belong to other voices


def _spelled(match):
    word = match.group(0)
    if word.lower() == "ok":  # the dictionary has another word
        return "O K"
    if len(word) == 1 or _dictionary.find(word) or any(c in "aeiouyæøåéüöä" for c in word.lower()) and not (word.isupper() and len(word) < 4):
        return word
    return " ".join(word.upper())


def _point(match):
    """"12.5" and "1.5.3"; thousands ("1.234.567"), dates and "kl. 14.30" are left to the rules for them."""
    written = match.group(0)
    if re.fullmatch(r"\d{1,3}(\.\d{3})+", written):
        return written
    date = re.fullmatch(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", written)
    if date and _is_date(*date.groups()):
        return written
    return written.replace(".", " punktum ")


def _is_date(day, month, year):
    return 1 <= int(month) <= 12 and 1 <= int(day) <= (29 if int(month) == 2 and int(year) % 4 == 0 and (int(year) % 100 or not int(year) % 400)
                                                       else 28 if int(month) == 2 else 30 if int(month) in (4, 6, 9, 11) else 31) and int(year) > 0


def _written_out(sentence):
    said = unicodedata.normalize("NFC", in_full(sentence)).replace("−", "-")
    said = _ADDRESS.sub(_address, said)
    said = re.sub(r"\b([A-ZÆØÅ]{1,3})&([A-ZÆØÅ]{1,2})\b", lambda m: " ".join(m.group(1)) + " og " + " ".join(m.group(2)), said)
    said = re.sub(r"([$€£])\s?(\d[\d.,]*\d|\d)", lambda m: f"{m.group(2)} {_IN_TEXT[m.group(1)]}", said)
    said = re.sub(r"\b(klokken|kl\.?)\s+(\d{1,2})\.(\d\d)\b", r"\1 \2 \3", said, flags=re.IGNORECASE)
    said = re.sub(r"(?<![\d:])(\d{1,2}):(\d\d)(?::(\d\d))?(?![\d:])", lambda m: " ".join(x for x in m.groups() if x), said)
    said = re.sub(r"(?<=\d):(?=\d)", " ", said)
    said = re.sub(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", lambda m: ".".join(m.groups()) if _is_date(*m.groups()) else " ".join(m.groups()), said)
    said = re.sub(r"\b\d+(?:\.\d+)+\b", _point, said)
    said = _UNIT.sub(lambda m: " " + _UNITS[m.group(1).lower()], said)
    said = re.sub(r"(?<=[^\W\d_])(?=\d)|(?<=\d)(?=[^\W\d_])", " ", said)
    said = "".join(f" {_IN_TEXT[c]} " if c in _IN_TEXT else _letter(c) for c in said)
    said = re.sub(r"(?<=[^\W\d_])[.:](?=[^\W\d_])", " ", said)
    said = re.sub(r"[^\W\d_]+", _spelled, said)
    return re.sub(r"[^\w\s,.;:…–—()?!'\"%°&§=+-]", " ", said)


def phonemize(sentence):
    try:
        phones = published.phonemize(_written_out(sentence), DANISH)
    except ValueError as error:
        raise NothingToPronounce(str(error)) from error
    if phones.unknown:  # a sound of a foreign name that the voice does not have
        kept = [i for i, s in enumerate(phones.symbols) if s != "<unk>"]
        phones = published.Phonemized(*(tuple(row[i] for i in kept) for row in (phones.symbols, phones.ids, phones.stress)), ())
    return phones
