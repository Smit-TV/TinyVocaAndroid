"""Vowelled Arabic text -> the model's tokens.

A token is a phoneme, a punctuation mark, a word space or an utterance edge.
Punctuation and spaces may last zero frames; they carry pauses when the speech
has them. Stress is a parallel input; Arabic uses 0 throughout.
"""

from dataclasses import dataclass
import hashlib
import json
import re
import unicodedata

from . import arabic

PAD, BOS, EOS, SP, UNK = "<pad>", "<bos>", "<eos>", "<sp>", "<unk>"
SPECIALS = (PAD, BOS, EOS, SP, UNK)
PUNCTUATION = (",", ".", "?", "!", ";", ":", '"', "'", "(", ")", "—", "…")
PHONES = arabic.CONSONANTS + arabic.GEMINATES + arabic.VOWELS
# The model was trained with this exact order: never change it.
SYMBOLS = SPECIALS + PUNCTUATION + PHONES
SYMBOL_TO_ID = {symbol: index for index, symbol in enumerate(SYMBOLS)}
PHONE_SET = frozenset(PHONES)

_QUOTES = str.maketrans({"‘": "'", "’": "'", "‚": "'", "‛": "'", "`": "'", "´": "'",
                         "“": '"', "”": '"', "„": '"', "‟": '"', "«": '"', "»": '"',
                         "–": "—", "―": "—", "[": "(", "{": "(", "]": ")", "}": ")"})


@dataclass(frozen=True)
class Phonemized:
    symbols: tuple
    ids: tuple
    stress: tuple


def frontend_fingerprint():
    """Identifies this token inventory; the model file records the one it was trained with."""
    identity = {"frontend_version": 2, "phonemizer": "arabic-vocalized", "symbols": list(SYMBOLS)}
    return hashlib.sha256(json.dumps(identity, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def _pieces(text):
    """Split into ``(is_mark, piece)``: every punctuation mark is its own piece."""
    text = unicodedata.normalize("NFKC", arabic.normalize_punctuation(text)).translate(_QUOTES)
    text = re.sub(r"\.{3,}", "…", text)
    text = re.sub(r"\s+", " ", re.sub(r"-{2,}|\s-\s", "—", text)).strip()
    start = 0
    for i, char in enumerate(text):
        if char in PUNCTUATION:
            if text[start:i].strip():
                yield False, text[start:i].strip()
            yield True, char
            start = i + 1
    if text[start:].strip():
        yield False, text[start:].strip()


def phonemize(text):
    """Vowelled Arabic text -> tokens (repeated marks such as "!!" count once)."""
    symbols = [BOS]
    for is_mark, piece in _pieces(text):
        if is_mark:
            if symbols[-1] != piece:
                symbols.append(piece)
            continue
        for word in arabic.words(piece):
            if symbols[-1] in PHONE_SET:
                symbols.append(SP)
            symbols.extend(phone for phone, _ in word)
    symbols.append(EOS)
    if not any(s in PHONE_SET for s in symbols):
        raise ValueError("the text has nothing to pronounce")
    return Phonemized(tuple(symbols), tuple(SYMBOL_TO_ID[s] for s in symbols), (0,) * len(symbols))
