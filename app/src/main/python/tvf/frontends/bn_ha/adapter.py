"""Tiny Voca Fast for Android: the very small Bengali voice of Tamal Hansda (see ../hansda). Its sounds are not those of eSpeak NG: its
word list (from Google's Bengali pronunciation lexicon, CC BY 4.0) and its small network for other words come with the voice."""
import json
import math
import re
from pathlib import Path

from tvf.frontends import espeakcli, hansda
from tvf.frontends.bn.adapter import LETTERS as _NAMES
from tvf.frontends.hansda import NothingToPronounce  # noqa: F401

PACKAGE = "bn-hansda"
SYMBOLS = hansda.SPECIALS + hansda.PUNCTUATION + tuple(json.loads((Path(hansda.__file__).parent / "sounds.json").read_text(encoding="utf-8"))["bn"])
LETTERS = {**_NAMES, **dict(zip("কখগঘঙচছঝঞটঠডঢতথদধপফবভমরলহ", "ক খ গ ঘ উঁয়ো চ ছ ঝ ইঁয়ো ট ঠ ড ঢ ত থ দ ধ প ফ ব ভ ম র ল হ".split()))}
_SIGNS = {".": "ডট", "/": "স্ল্যাশ", "@": "অ্যাট", "-": "হাইফেন", "_": "আন্ডারস্কোর", ":": "কোলন", "?": "প্রশ্নচিহ্ন", "=": "সমান", "&": "এবং", "%": "শতাংশ",
          "#": "হ্যাশ", "+": "প্লাস", "~": "টিল্ড", "<": "ছোট", ">": "বড়", "*": "স্টার"}
# number words of indic-numtowords (AI4Bharat, MIT), 88 corrected
_NUMBERS = ("শূন্য এক দুই তিন চার পাঁচ ছয় সাত আট নয় দশ এগারো বারো তেরো চৌদ্দ পনেরো ষোল সতেরো আঠারো ঊনিশ "
            "বিশ একুশ বাইশ তেইশ চব্বিশ পঁচিশ ছাব্বিশ সাতাশ আঠাশ ঊনত্রিশ ত্রিশ একত্রিশ বত্রিশ তেত্রিশ চৌত্রিশ পঁয়ত্রিশ ছত্রিশ সাঁইত্রিশ আটত্রিশ ঊনচল্লিশ "
            "চল্লিশ একচল্লিশ বিয়াল্লিশ তেতাল্লিশ চুয়াল্লিশ পঁয়তাল্লিশ ছেচল্লিশ সাতচল্লিশ আটচল্লিশ ঊনপঞ্চাশ পঞ্চাশ একান্ন বাহান্ন তিপ্পান্ন চুয়ান্ন পঞ্চান্ন ছাপ্পান্ন সাতান্ন আটান্ন ঊনষাট "
            "ষাট একষট্টি বাষট্টি তেষট্টি চৌষট্টি পঁয়ষট্টি ছেষট্টি সাতষট্টি আটষট্টি ঊনসত্তর সত্তর একাত্তর বাহাত্তর তিয়াত্তর চুয়াত্তর পঁচাত্তর ছিয়াত্তর সাতাত্তর আটাত্তর ঊনআশি "
            "আশি একাশি বিরাশি তিরাশি চুরাশি পঁচাশি ছিয়াশি সাতাশি অষ্টাশি ঊননব্বই নব্বই একানব্বই বিরানব্বই তিরানব্বই চুরানব্বই পঁচানব্বই ছিয়ানব্বই সাতানব্বই আটানব্বই নিরানব্বই").split()
_HUNDREDS = "একশো দুশো তিনশো চারশো পাঁচশো ছশো সাতশো আটশো নশো".split()
_UNITS = {"কিমি": "কিলোমিটার", "কি.মি.": "কিলোমিটার", "কেজি": "কেজি", "km": "কিলোমিটার", "kg": "কেজি", "cm": "সেন্টিমিটার", "mm": "মিলিমিটার", "৳": "টাকা", "$": "ডলার", "€": "ইউরো", "₹": "রুপি", "£": "পাউন্ড"}
#: the sounds of English words, in the letters of this voice
_ENGLISH = {**{s: s for s in "p b k f s h m n l i u".split()}, "t": "T", "d": "D", "ɾ": "T", "ɡ": "g", "v": "bh", "w": "o^", "θ": "th", "ð": "d", "z": "j", "ʃ": "sh", "ʒ": "jh",
            "ŋ": "N", "ɹ": "r", "j": "i^", "tʃ": "c", "dʒ": "j", "ʔ": "", "ə": "a", "ɐ": "a", "ɚ": "a r", "ᵻ": "i", "ɪ": "i", "iː": "i", "ɛ": "e", "æ": "E", "ʌ": "a", "ɑː": "a",
            "ɔ": "O", "ɔː": "O", "ʊ": "u", "uː": "u", "ɜː": "a r", "eɪ": "e i^", "aɪ": "a i^", "ɔɪ": "O i^", "oʊ": "o", "aʊ": "a u^", "iə": "i a", "oː": "o",
            "ɑːɹ": "a r", "ɔːɹ": "O r", "oːɹ": "o r", "ɪɹ": "i r", "ɛɹ": "e r", "ʊɹ": "u r", "aɪɚ": "a i^ a r", "aɪə": "a i^ a", "əl": "e l", "n̩": "o n"}
_words = _network = None


def frontend_fingerprint():
    return hansda.fingerprint(SYMBOLS)


def number(n):
    """In lakhs and crores."""
    said = []
    for size, name in ((10 ** 7, "কোটি"), (10 ** 5, "লাখ"), (1000, "হাজার")):
        head, n = divmod(n, size)
        if head:
            said.append(f"{number(head)} {name}")
    if n >= 100:
        said.append(_HUNDREDS[n // 100 - 1])
        n %= 100
    if n or not said:
        said.append(_NUMBERS[n])
    return " ".join(said)


def _amount(match):
    whole, _, part = match.group(0).replace(",", "").partition(".")
    digits = len(whole) > 12 or whole[0] == "0" and len(whole) > 1
    said = " ".join(_NUMBERS[int(d)] for d in whole) if digits else number(int(whole))
    after = match.string[match.end():match.end() + 1]
    return f" {said}" + (" দশমিক " + " ".join(_NUMBERS[int(d)] for d in part) if part else "") + ("" if "\u0980" <= after < "\u0a00" else " ")


class _Network:
    """GraphemeToPhone.predict of the project's g2p_model.py: two recurrent layers with attention, a word at a time."""

    def __init__(self, path):
        import numpy as np
        self.np = np
        with np.load(path) as data:
            self.letters = {row.split("\t")[0]: int(row.split("\t")[1]) for row in data["graphemes"]}
            self.phones = [str(p) for p in data["phones"]]
            self.w = {k: data[k].astype(np.float32) for k in data.files if k not in ("graphemes", "phones")}

    def _step(self, name, x, h):
        np, w = self.np, self.w
        a, b = w[f"{name[0]}.weight_ih_l0{name[1]}"] @ x + w[f"{name[0]}.bias_ih_l0{name[1]}"], w[f"{name[0]}.weight_hh_l0{name[1]}"] @ h + w[f"{name[0]}.bias_hh_l0{name[1]}"]
        size = len(h)
        reset, update = 1 / (1 + np.exp(-(a[:size] + b[:size]))), 1 / (1 + np.exp(-(a[size:2 * size] + b[size:2 * size])))
        return (1 - update) * np.tanh(a[2 * size:] + reset * b[2 * size:]) + update * h

    def _linear(self, name, x):
        return x @ self.w[name + ".weight"].T + self.w.get(name + ".bias", 0)

    def __call__(self, word):
        np, w = self.np, self.w
        xs = w["source_embedding.weight"][[1, *(self.letters.get(c, 3) for c in word), 2]]
        half = xs.shape[1] // 2
        rows = []
        for side, order in (("", xs), ("_reverse", xs[::-1])):
            h, out = np.zeros(half, np.float32), []
            for x in order:
                h = self._step(("encoder", side), x, h)
                out.append(h)
            rows.append((np.array(out if not side else out[::-1]), h))
        memory = np.concatenate((rows[0][0], rows[1][0]), 1)
        h = np.tanh(self._linear("initial", np.concatenate((rows[0][1], rows[1][1]))))
        keys, token, said = self._linear("key", memory), 1, []
        gelu = lambda x: x * 0.5 * (1 + np.vectorize(math.erf, otypes=[np.float32])(x / 2 ** 0.5))
        for _ in range(2 * len(xs) + 4):
            h = self._step(("decoder", ""), w["target_embedding.weight"][token], h)
            scores = keys @ self._linear("query", h) / len(h) ** 0.5
            weights = np.exp(scores - scores.max())
            f = gelu(self._linear("join", np.concatenate((h, weights / weights.sum() @ memory))))
            f = f + self._linear("projection_out", gelu(self._linear("projection_in", f)))
            f = (f - f.mean()) / np.sqrt(f.var() + 1e-5) * w["normalization.weight"] + w["normalization.bias"]
            logits = self._linear("output", f)
            logits[[0, 1, 3]] = -np.inf
            token = int(logits.argmax())
            if token == 2:
                break
            said.append(self.phones[token])
        return said


def prepare(voices):
    global _words, _network
    if _words is None:
        with open(voices / PACKAGE / "lexicon.tsv", encoding="utf-8") as file:
            _words = dict(line.rstrip("\n").split("\t") for line in file)
        _network = _Network(voices / PACKAGE / "g2p.npz")


def _word(word):
    word = re.sub("[\u200b-\u200d'’]", "", word)
    said = []
    for part in re.findall("[A-Za-z]+|[\u0980-\u09ff]+", word):
        if part.isascii():
            units = (u.strip("ˈˌ") for u in espeakcli.ipa(part, "en-us").replace(" ", "_").split("_"))
            said += " ".join(_ENGLISH.get(u, "") for u in units).split()
        elif part in _words:
            said += _words[part].split()
        else:
            said += _network(part)
    return said


_reader = hansda.Reader(SYMBOLS, _word)


def phonemize(text):
    text = text.translate({0x9e6 + i: str(i) for i in range(10)})
    text = hansda.before(text, _SIGNS, "মাইনাস")
    text = re.sub(r"([৳$€₹£])\s?(\d[\d,.]*\d|\d)", r"\2 \1", text)
    text = re.sub(r"(?<=\d)\s?(" + "|".join(map(re.escape, _UNITS)) + r")(?![\w])", lambda m: " " + _UNITS[m.group(1)], text)
    text = re.sub(r"\d+(?:,\d{2,3})*(?:\.\d+)?", _amount, text)
    return _reader.phonemize(hansda.plain_signs(text, _SIGNS))
