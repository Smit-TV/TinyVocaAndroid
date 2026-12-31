"""Tiny Voca Fast for Android: Mili (kevinzhow/mili-tts), the Chinese voice made of the recordings of Tsukuyomi-chan. Its own reader is a program in
Rust; here the text is read as for the voice of chibi-cn-tts (../zh_yq: numbers, signs, words, tones), and the sounds and pauses are written
with this model's symbols (src/mili_tts/mili_tts_zh/text.py)."""
import hashlib
import json
import re
from types import SimpleNamespace

from tvf import frontends

_PAUSES = ("#1", "#2", ",", ".", "?", "!", "—", "…")
_INITIALS = "b p m f d t n l g k h j q x zh ch sh r z c s".split()
_FINALS = ("a o e i u ü ai ei ao ou ia ie iao iu ua uo uai ui üe an en ang eng ong ian in iang ing iong uan un uang ueng üan ün er ir iz").split()
SYMBOLS = ("<pad>", "<bos>", "<eos>", "<sp>", "<unk>", *_PAUSES, *_INITIALS, *_FINALS)
_ID = {s: i for i, s in enumerate(SYMBOLS)}
_FIRST_SOUND = _ID["b"]
_SAME = {"ii": "iz", "iii": "ir", "iou": "iu", "uei": "ui", "uen": "un", "eh": "e", "io": "o", "v": "ü", "ve": "üe", "van": "üan", "vn": "ün", "rr": "er", "<sp>": "#1"}  # chibi-cn-tts: Mili
_MARKS = {**dict.fromkeys("，,；;", ","), **dict.fromkeys("。.", "."), **dict.fromkeys("？?", "?"), **dict.fromkeys("！!", "!"), "—": "—", "…": "…", **dict.fromkeys("、：:", "#2")}
_CLAUSES = re.compile("([" + re.escape("".join(_MARKS)) + "\n]+)")
_ANIMALS = re.compile("(?<=[一二三四五六七八九十百千万两几少])只(?![能是有要会好得可不怕])")  # the word for counting, not "only": read as 支
NothingToPronounce = frontends.load("zh_yq").NothingToPronounce


def frontend_fingerprint():
    return hashlib.sha256(json.dumps(list(SYMBOLS), ensure_ascii=False).encode()).hexdigest()


def phonemize(sentence):
    other = frontends.load("zh_yq")
    ids, tones = [_ID["<bos>"]], [0]
    for i, clause in enumerate(_CLAUSES.split(_ANIMALS.sub("支", other.in_characters(sentence)))):
        if i % 2:
            mark = next((_MARKS[c] for c in clause if c in _MARKS), ".")
            if ids[-1] >= _FIRST_SOUND:
                ids.append(_ID[mark])
                tones.append(0)
            continue
        try:
            read = other.read(clause)
        except NothingToPronounce:
            continue
        for symbol, tone in read:
            if symbol == "rr":  # the r-coloured ending is a light syllable of its own
                tone = 5
            symbol = _SAME.get(symbol, symbol)
            if symbol in ("<bos>", "<eos>", "_") or symbol == "#1" and ids[-1] < _FIRST_SOUND:
                continue
            ids.append(_ID[symbol])
            tones.append(tone if symbol in _FINALS else 0)
    while ids[-1] in (_ID["#1"], _ID["#2"]):
        ids.pop()
        tones.pop()
    if ids[-1] == _ID["<bos>"]:
        raise NothingToPronounce(sentence)
    return SimpleNamespace(ids=[*ids, _ID["<eos>"]], stress=[*tones, 0])
