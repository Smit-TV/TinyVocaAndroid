"""Latin-script words with English sounds: the part of the published g2p_en.py that the voice was trained with.
Tiny Voca Fast for Android: eSpeak NG is the library in the app, not a program."""
import functools

from tvf.frontends import espeakcli

_EN_MAP = {"r": "ɹ", "ɬ": "l", "ç": "h", "ʍ": "w", "ɣ": "ɡ", "g": "ɡ", "͡": "", "͜": ""}


@functools.lru_cache(maxsize=512)
def _espeak(chunk):
    """bgmtts2.1: English words keep English sounds (espeak-ng en-us IPA on the voice's symbols)."""
    from .symbols import SYMBOLS
    known = set("".join(SYMBOLS))
    raw = espeakcli.ipa(chunk, "en-us").replace("_", "")
    out = [_EN_MAP.get(ch, ch) for ch in " ".join(raw.split())]
    ipa = "".join(ch for ch in out if ch == " " or ch in known).strip()
    return ipa.replace("tʃ", "ʧ").replace("dʒ", "ʤ")      # one symbol per affricate, as in Bulgarian


def g2p_en_batch(texts, njobs=1):
    return [_espeak(t) for t in texts]
