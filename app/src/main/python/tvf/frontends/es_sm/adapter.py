"""Tiny Voca Fast for Android: Castilian for the voices of small_tts: read as for tiny-voca-es (../es), with the sounds of its model."""
from types import SimpleNamespace

from tvf import frontends
from tvf.frontends.small import SYMBOLS, frontend_fingerprint, renamed  # noqa: F401

_spanish = frontends.load("es")
NothingToPronounce = _spanish.NothingToPronounce
_NAMES = {"¿": (), "¡": (), "β": ("b",), "ð": ("d",), "ɣ": ("ɡ",), "ʝ": ("j",), "h": ("x",), "ɛ": ("e",), "aɪ": ("a", "j"), "aʊ": ("a", "w"),
          "eɪ": ("e", "j"), "eʊ": ("e", "w"), "oɪ": ("o", "j"), "pː": ("p",)}


LETTERS = {"y": "i griega"}  # alone, it would be the word "and"
_PLACE = {s: i for i, s in enumerate(_spanish.SYMBOLS)}
_VOWELS = {_PLACE[s] for s in "aeioɛ"}


def phonemize(text):
    said = _spanish.phonemize(text)
    ids = list(said.ids)
    for i in range(1, len(ids) - 1):  # "vergüenza": a glide, as in "agua"
        if ids[i] == _PLACE["u"] and said.stress[i] != 1 and ids[i - 1] in (_PLACE["ɡ"], _PLACE["ɣ"]) and ids[i + 1] in _VOWELS:
            ids[i] = _PLACE["w"]
    phones = renamed(SimpleNamespace(ids=ids, stress=said.stress), _spanish.SYMBOLS, _NAMES, stressed=True)
    if phones is None:
        raise NothingToPronounce(text)
    return phones
