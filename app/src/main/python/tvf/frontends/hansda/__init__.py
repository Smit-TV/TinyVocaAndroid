"""Text for the very small Indian voices of Tamal Hansda (github.com/Hansda, Apache-2.0), for the front ends bn_ha, gu_ha, hi_ha and
ml_ha, written here from the project's pipeline/language_frontend.py. The sounds of the Gujarati, Hindi and Malayalam ones are those of
eSpeak NG without stress marks, and with it here all words are read as in the published word lists (checked with 4,000 of each)."""
import functools
import hashlib
import json
import re
import unicodedata
from types import SimpleNamespace

from tvf.frontends import espeakcli

SPECIALS = ("<pad>", "<bos>", "<eos>", "<sp>", "<unk>")
PUNCTUATION = (",", ".", "?", "!", ";", ":", '"', "'", "(", ")", "—", "…")
_FIRST_SOUND = len(SPECIALS) + len(PUNCTUATION)
_MARKS = {"।": ".", "॥": ".", "-": "—", "–": "—", "“": '"', "”": '"', "‘": "'", "’": "'"}
_LANGUAGE = re.compile(r"\((?:_?[a-z]_?){2,3}(?:-(?:_?[a-z0-9]_?)+)*\)")
_ADDRESS = re.compile(r"(?<![\w@.])(?:https?://\S+|www\.\S+|[\w.+-]+@[\w-]+(?:\.[\w-]+)+|[a-z][\w-]*(?:\.[\w-]+)*\.(?:in|bd|com|org|net|info|io|app|dev|tv|co|gov|edu|ai|kz|ru)\b(?:/\S*)?)",
                      re.IGNORECASE | re.ASCII)
#: sounds of English words, which eSpeak reads with its English voice: the nearest ones here
_NEAREST = {"əʊ": "oː", "oʊ": "oː", "eɪ": "eː", "ɔɪ": "ɔ j", "aɪ": "aː j", "aʊ": "aː ʋ", "w": "ʋ", "v": "ʋ", "ʋ": "v", "θ": "tʰ", "ð": "d", "z": "s", "ʒ": "ʃ", "æ": "ɛ", "ɛ": "eː",
            "ɑː": "aː", "ɑ": "aː", "ɔː": "oː", "ɔ": "oː", "ʌ": "ə", "ɐ": "ʌ", "ʊ": "u", "ɚ": "ə ɾ", "ɜː": "ə ɾ", "ɜ": "ə", "ɹ": "ɾ", "ʔ": "", "ᵻ": "ɪ", "ɪ": "i", "a": "aː",
            "iə": "i ə", "ɒ": "ɔ", "n̩": "ə n", "əl": "ə l", "aɪə": "aː j ə", "aɪɚ": "aː j ə ɾ", "ɑːɹ": "aː ɾ", "ɔːɹ": "oː ɾ", "oːɹ": "oː ɾ", "ɪɹ": "i ɾ", "ɛɹ": "eː ɾ",
            "ʊɹ": "u ɾ", "tʃ": "c", "dʒ": "ɟ", "t": "ʈ", "d": "ɖ", "f": "pʰ", "ʃ": "s", "g": "ɡ", "tʰ": "t", "iː": "i", "uː": "u", "eː": "e", "e": "eː", "oː": "o", "o": "oː",
            "ɾ": "r", "ʌ̃": "ʌ", "x": "kʰ", "kʰ": "k", "pʰ": "p", "u": "uː", "i": "iː", "ə": "ʌ", "h": "", "l̩": "l", "q": "k", "ɣ": "ɡ", "χ": "kʰ"}


class NothingToPronounce(ValueError):
    pass


def fingerprint(symbols):
    return hashlib.sha256(json.dumps(list(symbols), ensure_ascii=False).encode()).hexdigest()


def address(text, signs):
    """Web and e-mail addresses with the names of their signs."""
    def said(match):
        written = match.group(0)
        end = re.search(r"[.,;:!?)\"']*$", written).group(0)
        parts = re.findall(r"[^\W\d_]+|\d+|.", written[:len(written) - len(end)])
        return " " + " ".join(signs.get(p, p) for p in parts) + " " + end
    return _ADDRESS.sub(said, text)


def before(text, signs, minus):
    """What all of them need before the numbers are read: addresses, times, versions, a minus."""
    text = re.sub(r"\b[Cc]\+\+", f"C {signs['+']} {signs['+']}", address(text, signs))
    text = re.sub(r"(?<=\d):(?=\d)", " ", text)
    text = re.sub(r"\d+(?:\.\d+){2,}", lambda m: m.group(0).replace(".", f" {signs['.']} "), text)
    return re.sub(r"(?<![\w.,)-])[-−](?=\d)", f"{minus} ", text)


def plain_signs(text, signs):
    return "".join(f" {signs[c]} " if c in signs and c in "@&%#+=/_~<>*" else c for c in text)


_STRESS = {"ˈ": 1, "ˌ": 2}


class Reader:
    """`word`: a word -> its sounds, with a stress mark before the stressed ones where the voice knows stress, or None where it has none."""

    def __init__(self, symbols, word):
        self.symbols = tuple(symbols)
        self.ids = {s: i for i, s in enumerate(self.symbols)}
        self.word = functools.lru_cache(maxsize=4096)(word)

    def phonemize(self, text):
        ids, word, stress = [1], "", {}

        def said():
            sounds = [(self.ids[s.lstrip("ˈˌ")], _STRESS.get(s[:1])) for s in self.word(word) or () if s.lstrip("ˈˌ") in self.ids]
            if sounds and ids[-1] >= _FIRST_SOUND:
                ids.append(3)
            for sound, level in sounds:
                if level:
                    stress[len(ids)] = level
                ids.append(sound)

        text = unicodedata.normalize("NFC", re.sub("[\u200b\u200e\u200f\u2060\ufeff]", "", text)).replace("...", "…")
        for i, c in enumerate(text + " "):
            if c.isalnum() or unicodedata.category(c)[0] == "M" or c in "\u200c\u200d" or c in "'’" and word and text[i + 1:i + 2].isalpha():
                word += c
                continue
            if c in ".," and word[-1:].isdigit() and text[i + 1:i + 2].isdigit():
                word += c
                continue
            if word:
                said()
                word = ""
            mark = _MARKS.get(c, c)
            if mark in PUNCTUATION and not (c == "-" and text[i - 1:i].isalnum() and text[i + 1:i + 2].isalnum()) and ids[-1] != self.ids[mark]:
                ids.append(self.ids[mark])
        if not any(i >= _FIRST_SOUND for i in ids):
            raise NothingToPronounce(text)
        ids.append(2)
        return SimpleNamespace(ids=ids, stress=[stress.get(i, 0) for i in range(len(ids))])


def espeak_reader(language, symbols, change=lambda word, sounds: sounds, known=None, stressed=False):
    """`known`: the sounds the voice has learned, where the table has others too."""
    known = frozenset(known or symbols[_FIRST_SOUND:])

    def nearest(sound, depth=0):
        if sound in known:
            return [sound]
        if sound in _NEAREST and depth < 5:
            return [n for s in _NEAREST[sound].split() for n in nearest(s, depth + 1)]
        plain = re.sub("[ːʰʱʲ\u032a\u0329\u0303.]", "", unicodedata.normalize("NFD", sound))
        if plain and plain != sound and depth < 5:
            return nearest(plain, depth + 1)
        return [n for c in plain for n in nearest(c, depth + 1)] if len(plain) > 1 and depth < 5 else []

    def with_stress(sound):
        mark = next((c for c in sound if c in _STRESS), "")
        return [("" if i else mark) + n for i, n in enumerate(nearest(re.sub("[ˈˌ]", "", sound)))]

    def word(written):
        spoken = _LANGUAGE.sub("", espeakcli.ipa(written, language)).replace(" ", "_").split("_")
        if stressed:
            return [n for s in spoken for n in with_stress(re.sub("[\u200c\u200d]", "", unicodedata.normalize("NFC", s)))]
        sounds = [s for s in (unicodedata.normalize("NFC", s).strip("ˈˌ") for s in spoken) if s]
        sounds = change(written, sounds)
        return [n for s in sounds for n in nearest(s)]

    return Reader(symbols, word)
