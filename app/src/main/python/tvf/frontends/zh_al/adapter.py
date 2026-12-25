"""Tiny Voca Fast for Android: what api.py needs of tiny-voca-chinese, whose published files (frontend.py, symbols.py, polyphonic_chars.txt,
and of PaddleSpeech tone_sandhi.py and char_convert.py) are next to this one. Numbers, signs and Latin letters are written in characters
by the other Chinese voice (../zh)."""
import hashlib
import json
from types import SimpleNamespace

from tvf import frontends

from .char_convert import tranditional_to_simplified
from .frontend import Frontend
from .symbols import PHONES, SYMBOL_TO_ID, SYMBOLS

_frontend = Frontend(normalize=False)


class NothingToPronounce(ValueError):
    pass


def frontend_fingerprint():  # the project has none; scripts/convert_voca.py writes this one
    return hashlib.sha256(json.dumps(list(SYMBOLS), ensure_ascii=False).encode()).hexdigest()


def phonemize(sentence):
    said = frontends.load("zh").in_characters(sentence).replace(" ", "").replace("—", "，").replace("…", "，")
    read = _frontend(tranditional_to_simplified(said))
    if not any(s in PHONES for s in read["symbols"]):
        raise NothingToPronounce(sentence)
    return SimpleNamespace(ids=[SYMBOL_TO_ID[s] for s in ("<bos>", *read["symbols"], "<eos>")], stress=[0, *read["tones"], 0])
