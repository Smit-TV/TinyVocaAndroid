"""Tiny Voca Fast for Android: Urdu text for zafar205's tiny-urdu-tts, a model made for Urdu in Latin letters. Words in Urdu letters are read
by the other Urdu voice's front end (../ur) and its sounds are written with this model's symbols; words in Latin letters by the rules here.
Written for this app: of the author's project only the model and its list of symbols are used."""
import re
import unicodedata
from types import SimpleNamespace

from tvf import frontends
from tvf.arabic import URDU as LETTERS  # noqa: F401 - names of the letters, for api.py

_N = "\u0303"
SYMBOLS = tuple(unicodedata.normalize("NFD", s) for s in (
    "<pad> <bos> <eos> <sp> <unk> , . ? ! ; : \" ' ( ) — … p b t d k ɡ f v θ ð s z ʃ ʒ h m n ŋ l ɹ j w tʃ dʒ ɾ ʔ ə ɐ ɚ ᵻ ɪ i iː ɛ æ ʌ ɑː ɔ ɔː ʊ uː ɜː eɪ aɪ "
    "ɔɪ oʊ aʊ iə oː ɑːɹ ɔːɹ oːɹ ɪɹ ɛɹ ʊɹ aɪɚ aɪə əl n̩ ʈ ɖ ɽ q x ɣ ʋ r ɟ c ʂ ʐ ɳ ɲ ɭ kʰ pʰ tʰ ʈʰ bʰ dʰ ɖʰ ɡʰ ɟʰ cʰ a aː e eː o u ɛː ɪː ʊː "
    "ã ẽ ẽː õ ĩ ũ ɛ̃ ɔ̃ ɐ̃ ɑ̃").split())
_ID = {s: i for i, s in enumerate(SYMBOLS)}
_FIRST_PHONE = 17
_URDU = {unicodedata.normalize("NFD", k): v for k, v in {
    "ə": "a", "ɛː": "ɛ", "ɔː": "ɔ", "ãː": "ã", "ẽː": "ẽ", "õː": "õ", "ĩː": "ĩ", "ũː": "ũ", "ɽʰ": "ɽ h"}.items()}
_NASAL = {"aː": "a" + _N, "eː": "e" + _N, "oː": "o" + _N, "iː": "i" + _N, "uː": "u" + _N, "ɛ": "e" + _N}
_MARKS = {"،": ",", "۔": ".", "؟": "?", "؛": ";", ",": ",", ".": ".", "?": "?", "!": "!", ";": ";", ":": ":", "—": "—", "…": "…"}
# Roman Urdu: how the common small words are said, which their spelling does not show
_WORDS = {k: v.split() for k, v in {
    "hai": "h ɛ", "hain": "h ẽ", "hoon": "h ũ", "hun": "h ũ", "ho": "h oː", "main": "m ẽ", "mein": "m ẽ", "aur": "ɔ r", "nahi": "n a h iː",
    "nahin": "n a h ĩ", "ka": "k aː", "ki": "k i", "ke": "k eː", "ko": "k oː", "se": "s eː", "ne": "n eː", "pe": "p eː", "ye": "j eː", "yeh": "j eː",
    "wo": "ʋ oː", "woh": "ʋ oː", "to": "t oː", "tha": "tʰ aː", "thi": "tʰ iː", "the": "tʰ eː", "aap": "aː p", "ap": "aː p", "kya": "k j aː", "kyun": "k j ũ",
    "kyon": "k j ũ", "do": "d oː", "jo": "ɟ oː", "hum": "h a m", "tum": "t ʊ m", "ek": "eː k", "is": "ɪ s", "us": "ʊ s", "mera": "m eː r aː",
    "tera": "t eː r aː", "ok": "oː k eː"}.items()}
_SPELLING = (("chh", "cʰ"), ("kh", "kʰ"), ("gh", "ɡʰ"), ("ch", "c"), ("sh", "ʃ"), ("th", "tʰ"), ("dh", "dʰ"), ("ph", "pʰ"), ("bh", "bʰ"), ("jh", "ɟʰ"),
             ("zh", "ʒ"), ("ck", "k"), ("aa", "aː"), ("ee", "iː"), ("ii", "iː"), ("oo", "uː"), ("ai", "ɛ"), ("ay", "eː"), ("ey", "eː"), ("ei", "ɛ"),
             ("au", "ɔ"), ("ou", "ɔ"), ("a", "a"), ("e", "eː"), ("i", "ɪ"), ("o", "oː"), ("u", "ʊ"), ("g", "ɡ"), ("j", "ɟ"), ("y", "j"), ("w", "ʋ"),
             ("v", "ʋ"), ("c", "k"), ("x", "k s"), *((c, c) for c in "bdfhklmnpqrstz"))
_NAMES = dict(zip("abcdefghijklmnopqrstuvwxyz", (
    "eː|b iː|s iː|ɖ iː|iː|ɛ f|ɟ iː|eː c|aː ɪ|ɟ eː|k eː|ɛ l|ɛ m|ɛ n|oː|p iː|k j uː|aː r|ɛ s|ʈ iː|j uː|ʋ iː|ɖ a b l j uː|ɛ k s|ʋ aː ɪ|z ɛ ɖ").split("|")))


class NothingToPronounce(ValueError):
    pass


def frontend_fingerprint():
    return "64f5034f3c3f5df340b2bfe86aa130542435bb15cd2dc530d4c30a51d99c3166"  # the model's own; the symbols are compared too


def _latin(word):
    plain = "".join(c for c in unicodedata.normalize("NFKD", word) if c.isascii() and c.isalpha())
    low = plain.lower()
    if low in _WORDS:
        return _WORDS[low]
    if plain.isupper() and len(plain) < 5 or not re.search("[aeiouy]", low):  # USB, "np"
        return " ".join(_NAMES[c] for c in low).split()
    out, i = [], 0
    while i < len(low):
        spelled, sound = next(((a, b) for a, b in _SPELLING if low.startswith(a, i)), (low[i], ""))
        i += len(spelled)
        if i == len(low) and len(spelled) == 1 and len(low) > 1:
            sound = {"a": "aː", "ɪ": "iː"}.get(sound, sound)
        if sound and not (out and out[-1] == sound and spelled not in "aeiou"):  # "achha", "accha"
            out += sound.split()
    return out


def _urdu(word):
    front = frontends.load("ur")
    try:
        said = front.phonemize(word)
    except front.NothingToPronounce:
        return []
    names = [front.SYMBOLS[i] for i in said.ids]
    out = []
    for s in names:
        s = unicodedata.normalize("NFD", s)
        if s == "<sp>" and out and out[-1] != "<sp>":
            out.append(s)
        elif s not in _MARKS and not s.startswith("<"):
            out += [unicodedata.normalize("NFD", p) for p in _URDU.get(s, s).split()]
    written, spoken = word.split(), " ".join(out).split(" <sp> ")
    if len(written) == len(spoken):  # "ہوں": its last letter is no sound of its own
        for i, w in enumerate(written):
            *before, vowel, last = ["", *spoken[i].split()][-20:] if len(spoken[i].split()) > 1 else ["", "", ""]
            if w.endswith("ں") and last == "n" and vowel in _NASAL:
                spoken[i] = " ".join([*before, _NASAL[vowel]]).strip()
        out = " <sp> ".join(spoken).split()
    return out


def phonemize(text):
    from importlib import import_module
    normalize = import_module(frontends.load("ur").__package__ + ".ur_normalize").normalize
    symbols = ["<bos>"]
    # the letters and marks of one alphabet together: the Urdu rules look at the words around
    for urdu, latin, mark in re.findall(r"([ؐ-ؚ]*[ء-ي٠-ۓە-ۿ][؀-؋؍-ؚ؜-؞ؠ-ۓە-ۿ ]*)|([^\W\d_؀-ۿ]+(?:['’][^\W\d_]+)*)|([،۔؟؛,.?!;:—…])", normalize(text)):
        if mark:
            if len(symbols) > 1 and symbols[-1] not in _MARKS.values():
                symbols.append(_MARKS[mark])
            continue
        sounds = _urdu(urdu) if urdu else _latin(latin)
        if sounds:
            if _ID[symbols[-1]] >= _FIRST_PHONE:
                symbols.append("<sp>")
            symbols += sounds
    if len(symbols) == 1:
        raise NothingToPronounce(text)
    symbols.append("<eos>")
    ids = [_ID[unicodedata.normalize("NFD", s)] for s in symbols]
    return SimpleNamespace(ids=ids, stress=[0] * len(ids))
