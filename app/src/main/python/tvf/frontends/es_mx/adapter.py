"""Tiny Voca Fast for Android: Mexican Spanish for the voice MX1 of tiny-speech, written after its rules (lang/es/ipa.js and
engines/bilingual.js there): the sounds of a word, and the tokens of a sentence. Numbers, signs, addresses and spelling are those of the
Argentinian voice (../es_al)."""
import hashlib
import json
import re
import unicodedata
from types import SimpleNamespace

from tvf import frontends

_spanish = frontends.load("es_al")
LETTERS, in_full = {**_spanish.LETTERS, "y": "ye"}, _spanish.in_full
_MARKS = ("<pad>", "<bos>", "<eos>", "<sp>", "<unk>", ",", ".", "?", "!", ";", ":", '"', "'", "(", ")", "—", "…")
_ENGLISH = ("p", "b", "t", "d", "k", "ɡ", "f", "v", "θ", "ð", "s", "z", "ʃ", "ʒ", "h", "m", "n", "ŋ", "l", "ɹ", "j", "w", "tʃ", "dʒ", "ɾ", "ʔ",
            "ə", "ɐ", "ɚ", "ᵻ", "ɪ", "i", "iː", "ɛ", "æ", "ʌ", "ɑː", "ɔ", "ɔː", "ʊ", "uː", "ɜː", "eɪ", "aɪ", "ɔɪ", "oʊ", "aʊ", "iə", "oː",
            "ɑːɹ", "ɔːɹ", "oːɹ", "ɪɹ", "ɛɹ", "ʊɹ", "aɪɚ", "aɪə", "əl", "n̩")
SYMBOLS = _MARKS + _ENGLISH + ("a", "e", "o", "u", "β", "ɣ", "x", "ʝ", "ɲ", "r", "<es>")
_ID = {s: i for i, s in enumerate(SYMBOLS)}
_UNSTRESSED = frozenset("a al con de del el en la las lo los me mi mis nos o para por que se su sus te tu tus un una unos unas y e u ni sin".split())
_MEXICAN_X = re.compile("mexic|mexiq|oaxac|xalap|texas|xavier|ximena|xalisco")
_KNOWN = {"xochimilco": "s o tʃ i m ˈi l k o", "xochitl": "s ˈo tʃ i t l", "mixiote": "m i ʃ ˈo t e", "mixiotes": "m i ʃ ˈo t e s",
          "xola": "ʃ ˈo l a", "xcaret": "ʃ k a ɾ ˈe t", "xoconostle": "s o k o n ˈo s t l e", "ixtapa": "i s t ˈa p a",
          "cuauhtemoc": "k w a w t ˈe m o k", "tepoztlan": "t e p o s t l ˈa n", "xocolatl": "ʃ o k ˈo l a t l"}
_VOWELS, _ACCENTED = "aeiouáéíóúü", "áéíóú"
_LETTERS = {"q": "k", "j": "x", "z": "s", "s": "s", "v": "b", "b": "b", "ñ": "ɲ", **{c: c for c in "dfklmnptw"}}


class NothingToPronounce(ValueError):
    pass


def frontend_fingerprint():
    return hashlib.sha256(json.dumps(list(SYMBOLS), ensure_ascii=False).encode()).hexdigest()


def _fold(word):
    return "".join(c for c in unicodedata.normalize("NFD", word.lower()) if not "\u0300" <= c <= "\u036f")


def _units(w):
    """The letters as consonants (sound, "") and vowels ("", letter, accented)."""
    out, i, initial_x = [], 0, _MEXICAN_X.match(_fold(w))
    while i < len(w):
        c, after, then = w[i], w[i + 1:i + 2], w[i + 2:i + 3]
        soft = after != "" and after in "eéiíy"
        step, new = 1, []
        if c == "c" and after == "h":
            step, new = 2, ["tʃ"]
        elif c == "l" and after == "l":
            step, new = 2, ["ʝ"]
        elif c == "r" and after == "r":
            step, new = 2, ["r"]
        elif c == "q" and after == "u":
            step, new = 2, ["k"]
        elif c == "g" and after == "u" and then and then in "eéií":
            step, new = 2, ["ɡ"]
        elif c == "g" and after == "ü":
            step, new = 2, ["ɡ", "w"]
        elif c == "h":
            if after and after in "iu" and then and then in _VOWELS:
                step, new = 2, ["ʝ" if after == "i" else "w"]
        elif c in _VOWELS:
            new = [("", _fold(c), c in _ACCENTED)]
        elif c == "y":
            new = ["ʝ"] if after and after in _VOWELS else [("", "i", False)]
        elif c == "c":
            new = ["s" if soft else "k"]
        elif c == "g":
            new = ["x" if soft else "ɡ"]
        elif c == "x":
            new = ["x"] if initial_x or i == 0 else ["s"] if after and after not in _VOWELS else ["k", "s"]
        elif c == "r":
            new = ["r" if not out or out[-1][0] in ("l", "n", "s") else "ɾ"]
        elif c in _LETTERS:
            new = [_LETTERS[c]]
        out += [(n, "") if isinstance(n, str) else n for n in new]
        i += step
    return out


def word_sounds(word, alone=False):
    """[(sound, stressed)] of a Spanish word; a word said alone is stressed whatever it is."""
    w = re.sub("[^a-záéíóúüñ]", "", word.lower())
    plain = _fold(w)
    if plain in _KNOWN:
        return [(p.lstrip("ˈ"), p[0] == "ˈ") for p in _KNOWN[plain].split()]
    units, out, k = _units(w), [], 0  # out: [sound, is a vowel, accented]
    while k < len(units):
        if units[k][0]:
            out.append([units[k][0], False, False])
            k += 1
            continue
        run = []
        while k < len(units) and not units[k][0]:
            run.append(units[k][1:])
            k += 1
        j = 0
        while j < len(run):
            (a, accent), following = run[j], run[j + 1] if j + 1 < len(run) else None
            weak = a in "iu" and not accent
            if following and weak:  # ie, ua, ui: a glide, then the vowel
                out += [["w" if a == "u" else "j", False, False], [following[0], True, following[1]]]
                j += 2
            elif following and following[0] in "iu" and not following[1]:
                out += [[a, True, accent], ["w" if following[0] == "u" else "j", False, False]]
                j += 2
            else:
                out.append([a, True, accent])
                j += 1
    nuclei = [i for i, unit in enumerate(out) if unit[1]]
    stressed = next((i for i in nuclei if out[i][2]), None)
    if stressed is None and nuclei:
        stressed = nuclei[-2] if len(nuclei) > 1 and plain[-1] in "aeiouns" else nuclei[-1]
    if plain in _UNSTRESSED and not alone:
        stressed = None
    sounds = []
    for i, (sound, vowel, _) in enumerate(out):
        if not vowel:
            before, after = out[i - 1] if i else None, out[i + 1] if i + 1 < len(out) else None
            if before and (before[1] or before[0] in ("j", "w", "ɾ", "r", "s", "f", "x") or sound != "d" and before[0] == "l"):
                sound = {"b": "β", "d": "ð", "ɡ": "ɣ"}.get(sound, sound)
            if sound == "n" and after and after[0] in ("k", "ɡ", "x"):
                sound = "ŋ"
            if sounds and sounds[-1][0] == sound:
                continue  # a double consonant once
        sounds.append((sound, i == stressed))
    return sounds


def phonemize(sentence):
    try:
        said = _spanish.in_words(sentence)
    except _spanish.NothingToPronounce as error:
        raise NothingToPronounce(sentence) from error
    ids, stress = [_ID["<bos>"], _ID["<es>"]], [0, 0]
    parts = re.findall(r"[^\W\d_]+|[.,;:!?…—–]", said)
    alone = sum(part[0].isalpha() for part in parts) == 1
    for part in parts:
        part = "—" if part == "–" else part
        if part in _MARKS:
            if ids[-1] != _ID[part] and len(ids) > 2:
                ids.append(_ID[part])
                stress.append(0)
            continue
        sounds = word_sounds(part, alone)
        if sounds and len(_MARKS) <= ids[-1] < _ID["<es>"]:
            ids.append(_ID["<sp>"])
            stress.append(0)
        ids += [_ID[s] for s, _ in sounds]
        stress += [int(on) for _, on in sounds]
    if not any(len(_MARKS) <= i < _ID["<es>"] for i in ids):
        raise NothingToPronounce(sentence)
    if alone and sum(len(_MARKS) <= i < _ID["<es>"] for i in ids) <= 3 and not {_ID["?"], _ID["!"]} & set(ids):
        # Letters and words like "a", "sí" are nearly silent in this voice, which learned from sentences: as a part of one they are heard.
        sounds = [(i, on) for i, on in zip(ids, stress) if i >= len(_MARKS) and i != _ID["<es>"]]
        ids, stress = ids[:2] + [_ID[","], *(i for i, _ in sounds), _ID[","]], [0, 0, 0, *(on for _, on in sounds), 0]
    return SimpleNamespace(ids=ids + [_ID["<eos>"]], stress=stress + [0])
