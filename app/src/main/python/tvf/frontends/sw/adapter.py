"""Tiny Voca Fast for Android: what api.py needs of this front end (a front end written for the model from its card: the project has not published its own). The published files are next to this one."""
import re
import unicodedata
from types import SimpleNamespace

CONSONANTS = ("p", "b", "t", "d", "k", "ɡ", "f", "v", "θ", "ð", "s", "z", "ʃ", "ʒ", "h",
              "m", "n", "ŋ", "l", "ɹ", "j", "w", "tʃ", "dʒ", "ɾ", "ʔ")
VOWELS = ("ə", "ɐ", "ɚ", "ᵻ", "ɪ", "i", "iː", "ɛ", "æ", "ʌ", "ɑː", "ɔ", "ɔː", "ʊ", "uː", "ɜː",
          "eɪ", "aɪ", "ɔɪ", "oʊ", "aʊ", "iə", "oː", "ɑːɹ", "ɔːɹ", "oːɹ", "ɪɹ", "ɛɹ", "ʊɹ", "aɪɚ", "aɪə", "əl", "n̩")
PUNCTUATION = (",", ".", "?", "!", ";", ":", '"', "'", "(", ")", "—", "…")
SYMBOLS = ("<pad>", "<bos>", "<eos>", "<sp>", "<unk>") + PUNCTUATION + CONSONANTS + VOWELS
ID = {s: i for i, s in enumerate(SYMBOLS)}
_VOWEL = {"a": "ɐ", "e": "ɛ", "i": "i", "o": "ɔ", "u": "uː"}
_LETTERS = [("ng'", ("ŋ",)), ("ch", ("tʃ",)), ("sh", ("ʃ",)), ("th", ("θ",)), ("dh", ("ð",)), ("gh", ("ɡ",)), ("kh", ("h",)),
            ("ny", ("n", "j")), ("ng", ("ŋ", "ɡ")), ("b", ("b",)), ("c", ("k",)), ("d", ("d",)), ("f", ("f",)), ("g", ("ɡ",)),
            ("h", ("h",)), ("j", ("dʒ",)), ("k", ("k",)), ("l", ("l",)), ("m", ("m",)), ("n", ("n",)), ("p", ("p",)),
            ("q", ("k",)), ("r", ("ɾ",)), ("s", ("s",)), ("t", ("t",)), ("v", ("v",)), ("w", ("w",)), ("x", ("k", "s")),
            ("y", ("j",)), ("z", ("z",))] + [(k, (v,)) for k, v in _VOWEL.items()]


class NothingToPronounce(ValueError):
    pass


# what the model's metadata.json names: the project's own front end, which is not published; the symbols are the same
ACCEPTED = ("d544985efcbde5d71ea0ce027f644b357497b4fcc79209b55cc624b9c67c99f3",)


def frontend_fingerprint():
    return "swahili-rule-tvf-1"


_ONES = ["sifuri", "moja", "mbili", "tatu", "nne", "tano", "sita", "saba", "nane", "tisa"]
_TENS = ["", "kumi", "ishirini", "thelathini", "arobaini", "hamsini", "sitini", "sabini", "themanini", "tisini"]


def number(n):
    if n < 10:
        return _ONES[n]
    if n < 100:
        return _TENS[n // 10] + (" na " + _ONES[n % 10] if n % 10 else "")
    for size, name in ((10 ** 9, "bilioni"), (10 ** 6, "milioni"), (1000, "elfu"), (100, "mia")):
        if n >= size:
            head, rest = divmod(n, size)
            said = f"{name} {number(head)}"
            if not rest:
                return said
            return said + (" na " if rest < 100 and (rest < 10 or rest % 10 == 0) else " ") + number(rest)


def _digits(s):
    return " ".join(_ONES[int(d)] for d in s)


def _number(match):
    whole, _, fraction = match[0].replace(",", "").partition(".")
    said = _digits(whole) if len(whole) > 12 or (len(whole) > 1 and whole[0] == "0") else number(int(whole))
    return f" {said} " + (f"nukta {_digits(fraction)} " if fraction else "")


_SHORT = {"n.k": "na kadhalika", "k.m": "kwa mfano", "bw": "bwana", "bi": "bibi", "dkt": "daktari", "mhe": "mheshimiwa"}


def normalize(text):
    text = unicodedata.normalize("NFKC", text).lower()
    text = text.translate(str.maketrans({"’": "'", "‘": "'", "ʼ": "'", "“": '"', "”": '"', "«": '"', "»": '"', "–": "—", "[": "(", "]": ")"}))
    text = re.sub(r"\b(n\.k|k\.m|bw|dkt|mhe)\.", lambda m: _SHORT[m[1]], text)
    text = re.sub(r"\b(?:ksh|kes)\.?\s?(\d[\d,.]*\d|\d)", r"shilingi \1", text)
    text = re.sub(r"\btsh\.?\s?(\d[\d,.]*\d|\d)", r"shilingi \1", text)
    text = re.sub(r"\$\s?(\d[\d,.]*\d|\d)", r"dola \1", text)
    text = re.sub(r"(\d[\d,.]*)\s?%", r"asilimia \1", text)
    text = re.sub(r"\b(\d{1,2}):(\d{2})\b", lambda m: m[1] if m[2] == "00" else f"{m[1]} na dakika {int(m[2])}", text)
    text = re.sub(r"\d+(?:,\d{3})*(?:\.\d+)?", _number, text)
    text = re.sub(r"\.{3,}", "…", text)
    text = re.sub(r"-{2,}|\s-\s", "—", text)
    return re.sub(r"\s+", " ", text).strip()


def word_phones(word):
    word = "".join(c for c in unicodedata.normalize("NFD", word) if not unicodedata.combining(c))
    phones, i = [], 0
    while i < len(word):
        for letters, out in _LETTERS:
            if word.startswith(letters, i):
                phones.extend(out)
                i += len(letters)
                break
        else:
            i += 1
    nuclei = [k for k, p in enumerate(phones) if p in _VOWEL.values()]
    stressed = nuclei[-2] if len(nuclei) > 1 else nuclei[0] if nuclei else -1  # on the last syllable but one
    return [(p, 1 if k == stressed else 0) for k, p in enumerate(phones)]


def phonemize(text):
    symbols, stress = ["<bos>"], [0]
    for piece in re.findall(r"[^\W\d_]+(?:'[^\W\d_]*)*|[%s]" % re.escape("".join(PUNCTUATION)), normalize(text)):
        if piece in PUNCTUATION:
            if symbols[-1] != piece:
                symbols.append(piece)
                stress.append(0)
            continue
        phones = word_phones(piece)
        if not phones:
            continue
        if symbols[-1] not in PUNCTUATION and symbols[-1] != "<bos>":
            symbols.append("<sp>")
            stress.append(0)
        symbols += [p for p, _ in phones]
        stress += [s for _, s in phones]
    if all(s in PUNCTUATION for s in symbols[1:]):
        raise NothingToPronounce(text)
    return SimpleNamespace(ids=[ID[s] for s in symbols + ["<eos>"]], stress=stress + [0])


LETTERS = {**{c: c + "e" for c in "bdfghjklmnprstvwyz"}, "c": "che", "q": "kiu", "x": "eksi"}
