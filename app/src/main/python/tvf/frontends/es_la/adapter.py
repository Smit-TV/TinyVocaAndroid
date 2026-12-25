"""Tiny Voca Fast for Android: what api.py needs of tiny-voca-es-419, whose published file (es/frontend_es.py there, text.py here) is next to
this one. It refuses numbers, so they and all that is not a word are written out as for the Argentinian voice (../es_al)."""
from types import SimpleNamespace

from tvf import frontends

from . import text
from .text import SYMBOLS

LETTERS = frontends.load("es_al").LETTERS
in_full = frontends.load("es_al").in_full


class NothingToPronounce(ValueError):
    pass


def frontend_fingerprint():
    return text.fingerprint()


def phonemize(sentence):
    spanish = frontends.load("es_al")
    try:
        phones = text.phonemize(spanish.in_words(sentence))
    except (spanish.NothingToPronounce, ValueError) as error:
        raise NothingToPronounce(sentence) from error
    keep = [i for i, s in enumerate(phones.symbols) if s != text.UNK]  # a sound it has not learned
    return SimpleNamespace(ids=[phones.ids[i] for i in keep], stress=[phones.stress[i] for i in keep])
