"""Tiny Voca Fast for Android: Japanese text as the inputs of WariHima's Mean-Style Tiny-VOCA (written for this app).

The model was trained with the phonemes and accents of pyopenjtalk-plus, whose dictionaries are too big for a phone. Here
chibi-yomi reads the text, as for the chibi-tts voices (../ja_ch): its phonemes have the same names. What the model gets with each
of them is that of the project's src/tiny_voca/japanese.py: the place of the mora in its accent phrase (as in the /A: field of
an HTS label) and whether a phrase ends after it. One number holds them all, and the converted model takes it apart:
(a1 + 50) + 100 * a2 + 10000 * a3 + 1000000 * end; 0 for what is no phoneme."""
import hashlib
import json
from types import SimpleNamespace

from tvf import frontends

_chibi = frontends.load("ja_ch")
LETTERS, NothingToPronounce, prepare = _chibi.LETTERS, _chibi.NothingToPronounce, _chibi.prepare
SYMBOLS = ("<pad>", "<bos>", "<eos>", "<sp>", "<unk>", *"a i u e o A I U E O N cl p py b by m my t ty d dy n ny k ky kw g gy gw s sh z j ch ts f h hy v r ry w y".split())
_IDS = {symbol: i for i, symbol in enumerate(SYMBOLS)}
_ENDS_MORA = frozenset("a i u e o A I U E O N cl".split())
_MARKS = ("_", "?", "!")
_FALL = 3


def frontend_fingerprint():
    return hashlib.sha256(json.dumps(list(SYMBOLS), ensure_ascii=False).encode()).hexdigest()


def _limit(n):
    return max(1, min(49, n))


def _phrase(moras):
    """[([symbols], falls)] of an accent phrase -> [(symbol, a1, a2, a3)]."""
    count = len(moras)
    nucleus = next((i for i, (_, falls) in enumerate(moras, 1) if falls), count)  # without a fall: as if after the last one
    return [(s, max(-49, min(49, i - nucleus)), _limit(i), _limit(count + 1 - i)) for i, (sounds, _) in enumerate(moras, 1) for s in sounds]


def phonemize(sentence):
    if len(sentence) > _chibi._LONGEST:
        return SimpleNamespace(ids=[0] * 513, stress=[0] * 513)  # more than a voice takes: api.py cuts it
    try:
        symbols, pitch = _chibi.read(sentence)
        symbols = _chibi.published.devoice(symbols, pitch)
    except ValueError as error:
        raise NothingToPronounce(sentence) from error
    out, moras, sounds = [["<bos>", 0]], [], []

    def close():
        """Ends an accent phrase; its last mora says so."""
        if moras:
            out.extend([s, (a1 + 50) + 100 * a2 + 10000 * a3] for s, a1, a2, a3 in _phrase(moras))
            out[-1][1] += 1000000
            moras.clear()

    for symbol, level in zip(symbols[1:-1], pitch[1:-1]):
        if symbol == "<sp>" or symbol in _MARKS:
            close()
            if symbol != "<sp>" and out[-1][0] not in ("<bos>", "<sp>"):
                out.append(["<sp>", 0])
        else:
            sounds += ("f", "y") if symbol == "fy" else (symbol,)
            if symbol in _ENDS_MORA:
                moras.append((sounds, level == _FALL))
                sounds = []
    close()
    if out[-1][0] == "<sp>":  # the end of the sentence is a pause of its own
        out.pop()
    if len(out) < 2:
        raise NothingToPronounce(sentence)
    out.append(["<eos>", 0])
    return SimpleNamespace(ids=[_IDS[s] for s, _ in out], stress=[n for _, n in out], symbols=[s for s, _ in out])
