"""Tiny Voca Fast for Android: what api.py needs of the Bengali voices of Shobdo, whose published files (text.py, phonology_v2.json and the
folder norm) are next to this one. Addresses, single letters and signs are written out here."""
import functools
import re
from types import SimpleNamespace

from tvf import frontends
from tvf.frontends import espeakcli, hansda

from . import text
from .norm import latin
from .norm.latin import LETTER_NAMES

SYMBOLS = text.SYMBOLS_V2
LETTERS = frontends.load("bn").LETTERS
_SIGNS = {".": "ডট", "/": "স্ল্যাশ", "@": "অ্যাট", "-": "হাইফেন", "_": "আন্ডারস্কোর", ":": "কোলন", "?": "প্রশ্নচিহ্ন", "=": "সমান", "&": "অ্যান্ড", "%": "শতাংশ",
          "#": "হ্যাশ", "+": "প্লাস", "*": "স্টার", "~": "টিল্ডা", "<": "ছোট", ">": "বড়", "×": "গুণ", "÷": "ভাগ"}
_VOWELLESS = re.compile(r"(?<![A-Za-z])[b-df-hj-np-tv-xz]{2,}(?![A-Za-z])", re.IGNORECASE)


#: English sounds in Bengali letters, for the words the published list does not have
_CONSONANTS = {"p": "প", "b": "ব", "t": "ট", "d": "ড", "k": "ক", "ɡ": "গ", "f": "ফ", "v": "ভ", "θ": "থ", "ð": "দ", "s": "স", "z": "জ", "ʃ": "শ", "ʒ": "জ", "h": "হ", "m": "ম",
               "n": "ন", "ŋ": "ঙ", "l": "ল", "ɹ": "র", "ɾ": "ট", "ʔ": "ট", "tʃ": "চ", "dʒ": "জ", "x": "খ", "r": "র", "j": "য়", "w": "ওয়"}
_VOWELS = {"ə": ("আ", "া"), "ɐ": ("আ", "া"), "ʌ": ("আ", "া"), "ɑ": ("আ", "া"), "ɑː": ("আ", "া"), "a": ("আ", "া"), "æ": ("অ্যা", "্যা"), "ɪ": ("ই", "ি"), "i": ("ই", "ি"),
           "iː": ("ই", "ি"), "ᵻ": ("ই", "ি"), "ɛ": ("এ", "ে"), "e": ("এ", "ে"), "ʊ": ("উ", "ু"), "uː": ("উ", "ু"), "u": ("উ", "ু"), "ɔ": ("অ", ""), "ɔː": ("অ", ""), "oː": ("ও", "ো"),
           "oʊ": ("ও", "ো"), "eɪ": ("এই", "েই"), "aɪ": ("আই", "াই"), "aʊ": ("আউ", "াউ"), "ɔɪ": ("অয়", "য়"), "iə": ("ইয়া", "িয়া"), "ɚ": ("আর", "ার"), "ɜː": ("আর", "ার"),
           "əl": ("আল", "াল"), "n̩": ("ন", "ন"), "ʔn̩": ("টন", "টন"), "aɪə": ("আইয়া", "াইয়া"), "aɪɚ": ("আইয়ার", "াইয়ার")}
_letters_only = latin.latin_to_bangla_lts


@functools.lru_cache(maxsize=2048)
def _in_bengali(word):
    out, after = "", False  # after: a consonant that may take a vowel sign
    for unit in re.split(r"[_\s]+", espeakcli.ipa(word, "en-us")):
        unit = unit.replace("ˈ", "").replace("ˌ", "")
        rhotic = unit not in _VOWELS and unit.endswith("ɹ") and len(unit) > 1
        unit = unit[:-1] if rhotic else unit
        if unit in _VOWELS:
            out += _VOWELS[unit][after]
            after = False
        elif unit in _CONSONANTS:
            out += ("্" if after and _CONSONANTS[unit][0] not in "ওয়ঙ" else "") + _CONSONANTS[unit]
            after = unit not in "wŋ"
            if unit == "w":
                after = True
        if rhotic:
            out += "র"
            after = True
    return out or _letters_only(word)


latin.latin_to_bangla_lts = _in_bengali


class NothingToPronounce(ValueError):
    pass


def frontend_fingerprint():
    return text.frontend_fingerprint(2)


def _spelled(match):
    return " ".join(LETTER_NAMES[c] for c in match.group(0).upper())


def phonemize(sentence):
    said = re.sub(r"(?<=\d)\s?%", " শতাংশ", sentence)
    said = re.sub(r"(?<=\d),(?=\d)", "", said)  # 1,250 and 1,50,000
    said = hansda.before(said, _SIGNS, "মাইনাস")
    said = _VOWELLESS.sub(_spelled, said) if re.search("[A-Za-z]", said) else said
    said = hansda.plain_signs(said, {s: n for s, n in _SIGNS.items() if s not in "-"})
    said = re.sub(r"(?<=[^\W\d_])[-_](?=[^\W\d_])", " ", said).replace("×", " গুণ ").replace("÷", " ভাগ ")
    said = said.replace(".", "।") if not re.search("[০-৯0-9]", said) else re.sub(r"\.(?=\s|$)", "।", said)
    try:
        phones = text.phonemize(said, rules="v2", schema=2, normalize=True)
    except ValueError as error:
        raise NothingToPronounce(sentence) from error
    keep = [i for i, s in enumerate(phones.symbols) if s != text.UNK]
    return SimpleNamespace(ids=[phones.ids[i] for i in keep], stress=[phones.weight[i] for i in keep])
