"""Tiny Voca Fast for Android: the Persian front end of oddadmix/tiny-voca-persian (code/tiny_voca/text.py, Apache-2.0) without PyTorch.
Its reading model, persian-g2p-tiny, is the one of Tiny Ava (../fa/adapter.py), which runs it here. fa_normalize.py is as published."""
import hashlib
import json
import re
from types import SimpleNamespace

from tvf import frontends

from .fa_normalize import normalize

PAD, BOS, EOS, SP, UNK = "<pad>", "<bos>", "<eos>", "<sp>", "<unk>"
PUNCTUATION = (",", ".", "?", "!", ";", ":", "…")
_MARKS = {"،": ",", "؟": "?", "؛": ";", **{p: p for p in PUNCTUATION}}
VOWELS = ("a", "ɑː", "e", "o", "iː", "uː")
PHONES = ("b", "t", "d", "k", "ɡ", "q", "ʔ", "f", "v", "p", "s", "z", "ʃ", "ʒ", "x", "h", "tʃ", "dʒ", "m", "n", "l", "r", "j") + VOWELS
SYMBOLS = (PAD, BOS, EOS, SP, UNK) + PUNCTUATION + PHONES
_ID = {s: i for i, s in enumerate(SYMBOLS)}
_SOUNDS = {**{c: c for c in "aeoqbtdkfvpszxhmnlr"}, "A": "ɑː", "i": "iː", "u": "uː", "S": "ʃ", "Z": "ʒ", ";": "ʒ", "C": "tʃ", "j": "dʒ", "y": "j",
           "?": "ʔ", "g": "ɡ"}
# words that lean on the next one: no stress of their own
_UNSTRESSED = frozenset(("va", "be", "az", "?az", "dar", "tA", "ke", "bA", "rA", "yA", "bar", "na", "?o", "o"))
_WORD = re.compile("[\u0600-\u06ff\u200c]+")
_ava = None


class NothingToPronounce(ValueError):
    pass


def frontend_fingerprint():
    identity = {"frontend_version": "fa-1", "phonemizer": "mehdi-hf/persian-g2p-tiny (Repr. 1) + rule stress", "symbols": list(SYMBOLS)}
    return hashlib.sha256(json.dumps(identity, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def prepare(voices):
    global _ava
    _ava = frontends.load("fa")
    _ava.prepare(voices)


def _word(word, prefixed):
    """[[sound, stress], ...] of a word in the reading model's Latin letters; the ezafe after "-" joins it."""
    stem, _, ezafe = word.replace("zh", "Z").partition("-")
    phones = [[_SOUNDS[c], 0] for c in stem if c in _SOUNDS]
    vowels = [p for p in phones if p[0] in VOWELS]
    if vowels and stem not in _UNSTRESSED:
        first = prefixed if prefixed is not None else word.startswith(("mi", "nemi")) and len(vowels) >= 3
        vowels[0 if first else -1][1] = 1
    return phones + [[_SOUNDS[c], 0] for c in ezafe if c in _SOUNDS]


def _tokens(pieces):
    symbols, stress = [BOS], [0]
    for mark, words in pieces:
        if mark:
            if symbols[-1] != mark and symbols[-1] != BOS:
                symbols.append(mark)
                stress.append(0)
            continue
        for word in filter(None, words):
            if symbols[-1] in PHONES:
                symbols.append(SP)
                stress.append(0)
            symbols += [p for p, _ in word]
            stress += [s for _, s in word]
    if not any(s in PHONES for s in symbols):
        raise NothingToPronounce()
    return SimpleNamespace(symbols=symbols + [EOS], ids=[_ID[s] for s in symbols + [EOS]], stress=stress + [0])


def _digits(match):
    digits = match.group(0)
    return _ava._one_by_one(digits) if len(digits) > 12 or digits[0] == "0" and len(digits) > 1 else digits


def _written(text):
    """What fa_normalize.py has no rule for: English words of Tiny Ava's list, the time, numbers that are no amounts, other marks."""
    text = re.sub(r"\b[A-Za-z][A-Za-z0-9\-]*\b", lambda m: _ava._TABLES["english"].get(m[0].lower(), m[0]), text)
    text = text.translate(_ava._DIGITS)
    text = re.sub(r"\b(\d{1,2}):(\d{2})\b", _ava._clock, text)
    text = re.sub(r"(?<![\d.,٫٬/])\d+(?![.,٫٬/]?\d)", _digits, text)
    text = re.sub(r"(?<![\w.,-])[-−](?=\d)", "منفی ", text)
    text = re.sub(r"\s+-+\s+|-{2,}|[—–―]", "، ", text)
    return re.sub(r"\.{3,}", "…", re.sub(r"[A-Za-z]+|[«»\"'()\[\]{}“”]", " ", text))  # other Latin words: another voice's


def phonemize(text):
    pieces = []
    for piece in re.split("([" + re.escape("".join(_MARKS)) + "])", normalize(_written(text))):
        piece = " ".join(piece.split())
        if piece in _MARKS:
            pieces.append((_MARKS[piece], None))
        elif re.search("[\u0621-\u06d5]", piece):
            words, written = _ava._read(piece).split(), _WORD.findall(piece)
            prefixed = [w.startswith(("می\u200c", "نمی\u200c")) for w in written] if len(written) == len(words) else [None] * len(words)
            pieces.append((None, [_word(w, p) for w, p in zip(words, prefixed)]))
    if pieces and not pieces[-1][0]:
        pieces.append((".", None))
    return _tokens(pieces)


def spell(character):
    """The name of one letter or mark, or None."""
    said = _ava._TABLES["letters"].get(character) or _ava._TABLES["symbols"].get(character) or {"\u0654": "hamze", "\u0655": "hamze-ye pAyin"}.get(character)
    return _tokens([(None, [_word(w, None) for w in said.split()])]) if said else None
