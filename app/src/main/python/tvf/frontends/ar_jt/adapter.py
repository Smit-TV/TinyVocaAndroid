"""Tiny Voca Fast for Android: what api.py needs of Jata-Talk-Mini (Arabic of Saudi Arabia), whose published files (arabic.py, text.py and,
from its speak.py, numbers.py) are next to this one. The vowel marks that are not written are added by the model's own second part
(vowels.onnx, scripts/split_jata.py)."""
import json
import re
import unicodedata

from tvf import arabic as shared

from . import arabic, numbers
from . import text as rules
from .text import SYMBOLS, frontend_fingerprint  # noqa: F401

PACKAGE = "ar-jata"
_LETTERS = "ء-غف-يپٱ"
_AS = str.maketrans({"ک": "ك", "ی": "ي", "ھ": "ه", "ہ": "ه", "ە": "ه", "ڤ": "ف", "ڨ": "ق", "گ": "ق", "چ": "ش", "ژ": "ز", "ـ": None, "٪": "%", "٬": ",", "۔": "."})
_SIGNS = {"%": "بالمية", "+": "زائد", "=": "يساوي", "@": "آت", "/": "سلاش", "&": "و", "#": "هاشتاق", "$": "دولار", "€": "يورو", "£": "جنيه", "*": "نجمة",
          "°": "درجة", "×": "ضرب", "÷": "تقسيم"}
_TITLES = {"د": "الدكتور", "أ": "الأستاذ", "م": "المهندس"}
_KEPT = "،؛؟,.?!;:\"'()—…"
_session = _ids = _labels = None


class NothingToPronounce(ValueError):
    pass


def prepare(voices):
    global _session, _ids, _labels
    if _session is not None:
        return
    import onnxruntime as ort
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.log_severity_level = 3
    data = json.loads((voices / PACKAGE / "model.json").read_text(encoding="utf-8"))["vowels"]
    _ids, _labels = data["char_ids"], data["labels"]
    _session = ort.InferenceSession(str(voices / PACKAGE / "vowels.onnx"), options, providers=["CPUExecutionProvider"])


def in_full(text):
    """"د. أحمد" in words, so that the text is not split after the stop."""
    return re.sub(rf"(?<![{_LETTERS}\u064b-\u0652.])([دأم])\.\s*(?=[{_LETTERS}][\u064b-\u0652]*[{_LETTERS}])", lambda m: _TITLES[m.group(1)] + " ", text)


def _with_vowels(text):
    """The marks that are written stay, the others are guessed."""
    letters = []
    for c in text:
        if "\u064b" <= c <= "\u0652" or c == "\u0670":
            if letters and arabic.WORD.match(letters[-1][0]):
                letters[-1][1] += c
        else:
            letters.append([c, ""])
    if not any(arabic.WORD.match(c) for c, _ in letters):
        return text
    import numpy as np
    plain = "".join(c for c, _ in letters).translate(arabic.BOUNDARIES)
    best = _session.run(["vowel_logits"], {"chars": np.array([[_ids.get(c, 1) for c in plain]], np.int64)})[0][0].argmax(-1)
    return "".join(c + (marks or (_labels[int(b)] if arabic.WORD.match(c) else "")) for (c, marks), b in zip(letters, best))


def phonemize(text):
    text = unicodedata.normalize("NFKC", in_full(text)).translate(_AS)
    text = re.sub(r"(?<![\w.,:/-])[-−](?=\d)", " ناقص ", text)
    text = re.sub(r"(?<=[^\W\d_])\.(?=[^\W\d_])|(?<=\d)\.(?=\d+\.\d)|(?<=\d\.\d)\.(?=\d)", " نقطة ", text)
    text = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", text)
    text = numbers.spell_numbers(text)
    text = "".join(f" {_SIGNS[c]} " if c in _SIGNS else c if arabic.WORD.match(c) or c in _KEPT or "\u064b" <= c <= "\u0652" or c == "\u0670" else " " for c in text)
    try:
        return _read(_with_vowels(" ".join(text.split())))
    except ValueError as error:
        raise NothingToPronounce(str(error)) from error


def _read(text):
    # its rules want a mark in every part between two signs: "و،" may have none
    parts = re.split(f"([{re.escape(_KEPT)}])", text)
    return rules.phonemize("".join(p + "\u0652" if arabic.WORD.search(p) and not re.search("[\u064b-\u0652\u0670]", p) else p for p in parts))


def spell(character):
    name = shared.NAMES.get(character)
    return _read(name + ".") if name else None
