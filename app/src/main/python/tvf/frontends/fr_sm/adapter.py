"""Tiny Voca Fast for Android: French for the voices of small_tts: read as for the voices of ../fr_ym, with the sounds of its model."""
from types import SimpleNamespace

from tvf import frontends
from tvf.frontends.small import SYMBOLS, frontend_fingerprint, renamed  # noqa: F401

_french = frontends.load("fr_ym")
NothingToPronounce = _french.NothingToPronounce
_PLACE = {s: i for i, s in enumerate(_french.SYMBOLS)}
_VOWELS = {_PLACE[s] for s in "i e ø o ə ɛ œ ɔ a ɛ̃ œ̃ ɔ̃ ɑ̃".split()}
_OPENS = {_PLACE[s] for s in "p b t d k ɡ f v".split()}, {_PLACE[s] for s in "ʁ l".split()}


def phonemize(text):
    phones = _french.phonemize(text)
    symbols, ids = [*_french.SYMBOLS, "ɥ"], list(phones.ids)
    for i in range(1, len(ids) - 1):
        # "huit", "nuage" have a glide; "cruel" has not
        if ids[i] == _PLACE["y"] and ids[i + 1] in _VOWELS and (ids[i + 1] == _PLACE["i"] or not (ids[i - 1] in _OPENS[1] and ids[i - 2] in _OPENS[0])):
            ids[i] = len(symbols) - 1
    phones = renamed(SimpleNamespace(ids=ids, stress=phones.stress), symbols, {})
    if phones is None:
        raise NothingToPronounce(text)
    if len(phones.ids) <= 4:  # one sound, as the letter "a", is hardly heard at the very beginning
        phones.ids.insert(1, SYMBOLS.index(","))
        phones.stress.insert(1, 0)
    return phones
