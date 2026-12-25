"""Tiny Voca Fast for Android: Kurmanji for atenax/kurmanci-tts-piper (MIT), a Piper model: eSpeak NG's sounds, with a blank after each.
Its published phoneme_id_map is symbols.json. See ../kurdish."""
import json
import re
import unicodedata
from pathlib import Path
from types import SimpleNamespace

from tvf.frontends import espeakcli, kurdish
from tvf.frontends.kurdish import NothingToPronounce

KEEP = "çêîşû"
LETTERS = {c: c + "ê" for c in "bcçdfghjklmnpqrsştvwxyz"}
_MAP = json.loads((Path(__file__).parent / "symbols.json").read_text(encoding="utf-8"))
SYMBOLS = tuple(_MAP)
_BLANK, _START, _END = _MAP["_"], _MAP["^"], _MAP["$"]
_MARKS = {"،": ",", "؛": ";", "؟": "?", "…": ".", "—": ",", "–": ","}
_SWITCH = re.compile(r"\((?:_?[a-z]_?){2,3}(?:-(?:_?[a-z0-9]_?)+)*\)")
words = kurdish.Words(kurdish.KURMANJI, lambda c: c.isalpha() and (c.isascii() or c.lower() in KEEP))


def frontend_fingerprint():
    return "kurmanci-tts-piper"


def expand(on):
    """Settings > Reading text > Abbreviations: in full, or as written."""
    words.full = on


def _spelled(match):
    """A word without a vowel is read by the names of its letters."""
    word = match.group().lower()
    return match.group() if len(word) < 2 or re.search("[aeêiîouûy]", word) else " ".join(LETTERS[c] for c in word)


def latin_words(text):
    text = words("".join(kurdish.plain_latin(c, KEEP) for c in unicodedata.normalize("NFC", text)))
    return re.sub("[a-zçêîşû]+", _spelled, text, flags=re.IGNORECASE)


def phonemize(text):
    said = []
    for part in re.findall(r"[,.;:!?،؛؟…—–]+|[^,.;:!?،؛؟…—–]+", latin_words(text)):
        mark = _MARKS.get(part[0], part[0])
        if mark in ",.;:!?":
            if said and said[-1] not in ",.;:!?":
                said.append(mark)
            continue
        part = "".join(c if words._own(c) or c == "'" else " " for c in part)
        if part.strip():
            sounds = " ".join(_SWITCH.sub(" ", espeakcli.ipa(part.strip(), "ku")).split()).replace("_", "")
            said += ([" "] if said else []) + [c for c in unicodedata.normalize("NFD", sounds) if c in _MAP]
    if not any(c.isalpha() for c in said):
        raise NothingToPronounce(text)
    ids = [_START, _BLANK]
    for c in said:
        ids += [_MAP[c], _BLANK]
    ids.append(_END)
    return SimpleNamespace(ids=ids, stress=[0] * len(ids))
