"""Tiny Voca Fast for Android: Uzbek for the voice Gapiring Nano (islomov), whose symbols are the letters themselves. Numbers, signs, addresses,
Cyrillic and words without vowels are written out as for the other Uzbek voices (../uz_na)."""
import hashlib
import json
import re
from types import SimpleNamespace

from tvf import frontends

_uzbek = frontends.load("uz_na")
LETTERS, NothingToPronounce, expand = _uzbek.LETTERS, _uzbek.NothingToPronounce, _uzbek.expand
_MARKS = (",", ".", "?", "!", ";", ":", '"', "(", ")", "—", "…")
_SOUNDS = tuple("b d f g h j k l m n p q r s t v x y z g' sh ch ng ' a e i o u o'".split())
SYMBOLS = ("<pad>", "<bos>", "<eos>", "<sp>", "<unk>", *_MARKS, *_SOUNDS)
_ID = {s: i for i, s in enumerate(SYMBOLS)}
_FIRST = 5 + len(_MARKS)
_PIECE = re.compile("[a-z']+|[" + re.escape("".join(_MARKS)) + "]")


def frontend_fingerprint():
    return hashlib.sha256(json.dumps(list(SYMBOLS), ensure_ascii=False).encode()).hexdigest()


def phonemize(text):
    said = _uzbek._words(text).lower().translate(str.maketrans("“”«»„", '"""""'))
    said = re.sub(r"\s[-–]\s|–|--+", " — ", re.sub(r"\.{3,}", "…", said))
    said = re.sub("c(?!h)", "k", re.sub("c(?=[eiy])", "s", said.replace("w", "v")))
    ids = [1]
    for piece in _PIECE.findall(said):
        if piece in _MARKS:
            if ids[-1] != _ID[piece]:
                ids.append(_ID[piece])
            continue
        letters = re.findall("o'|g'|sh|ch|ng|[a-z']", piece.strip("'") + ("'" if piece in ("o'", "g'") else ""))
        if letters and ids[-1] >= _FIRST:
            ids.append(3)
        ids += [_ID[letter] for letter in letters]
    if not any(i >= _FIRST for i in ids):
        raise NothingToPronounce(text)
    return SimpleNamespace(ids=ids + [2], stress=[0] * (len(ids) + 1))
