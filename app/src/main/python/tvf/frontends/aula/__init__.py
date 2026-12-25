"""Tiny Voca Fast for Android: the four voices of aula-voice (Lucas Avila, Apache-2.0). All take the token numbers of Kokoro, here SYMBOLS;
which sounds stand in them differs, so each has a front end: ../en_au, ../en_em, ../es_au, ../pt_au. Published files, next to this one:
spanish.py, portuguese.py and espeak.py (src/aula_voice/g2p/romance), kokoro_vocab.json, and symbols.py without its three lines about choice.py."""
import hashlib
import json
import re
from pathlib import Path
from types import SimpleNamespace

_VOCABULARY = json.loads((Path(__file__).parent / "kokoro_vocab.json").read_text(encoding="utf-8"))
SYMBOLS = tuple({i: s for s, i in _VOCABULARY.items()}.get(i, f"<{i}>") for i in range(max(_VOCABULARY.values()) + 1))
_MARK = {"–": "—", "(": ",", ")": ",", "[": ",", "]": ","}


class NothingToPronounce(ValueError):
    pass


def fingerprint(sounds):
    """`sounds`: the name of the sounds a voice learned from."""
    return hashlib.sha256((sounds + json.dumps(SYMBOLS, ensure_ascii=False)).encode()).hexdigest()


def tokens(parts):
    """[(is a mark, text)] as model input: words with a space between, a mark right after its word."""
    said = ""
    for mark, text in parts:
        if not mark:
            said += (" " if said else "") + text
            continue
        text = _MARK.get(text, text)
        if text not in ",.!?;:—…" or not said:
            continue
        if said[-1] in ",.!?;:—…":
            if text == said[-1] or text == ",":
                continue
            if said[-1] == ",":
                said = said[:-1]
        said += text
    if not re.search(r"[^\W_]", said):
        raise NothingToPronounce(said)
    ids = [0, *(_VOCABULARY[c] for c in said if c in _VOCABULARY), 0]
    return SimpleNamespace(ids=ids, stress=[0] * len(ids), said=said)
