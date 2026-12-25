"""Tiny Voca Fast for Android: what api.py needs of tiny-broca's text.py, next to this one (changes in it are marked "Tiny Voca Fast")."""
import re

from . import text as _text
from .text import SYMBOLS, frontend_fingerprint  # noqa: F401


class NothingToPronounce(ValueError):
    pass


_SLANG, _ACRONYMS, _ABBREVIATIONS = dict(_text._SLANG), dict(_text.ACRONYMS), _text._ABBREVIATIONS
_TITLES = ("senhora", "senhor", "senhorita", "doutora", "doutor", "professora", "professor", "dom", "número ", "santo", "santa")
_IN_FULL = {"EUA", "UE"}  # the acronyms that are read as the words they stand for
_slang = _text._slang


def expand(on):
    """Settings > Reading text > Abbreviations: in full, or as written."""
    _text._slang = _slang if on else (lambda m: m.group(0))
    _text.ACRONYMS.clear()
    _text.ACRONYMS.update({k: v for k, v in _ACRONYMS.items() if on or k not in _IN_FULL})
    _text._ABBREVIATIONS = _ABBREVIATIONS if on else tuple(
        (pattern, said) for pattern, said in _ABBREVIATIONS if callable(said) and "pág" not in pattern or said in _TITLES)


_CAPITALS = str.maketrans("ŁĐØÆŒÐÞþð", "LDOEEDTtd")  # text.py knows the small ones only


def phonemize(text):
    try:
        text = text.translate(_CAPITALS)
        phones = _text.phonemize(text)
        if phones.symbols[-2] in _text.PHONE_SET:  # the stop of "Dr." went with the abbreviation
            phones = _text.phonemize(text + " .")
    except ValueError as error:
        raise NothingToPronounce(str(error)) from error
    if not any(_text.is_phone(phones.ids)):
        raise NothingToPronounce(text)
    return phones


LETTERS = {**_text._LETTER_NAMES, "ç": "cê cedilha", "á": "á agudo", "é": "é agudo", "í": "í agudo", "ó": "ó agudo", "ú": "ú agudo",
           "â": "á circunflexo", "ê": "é circunflexo", "ô": "ó circunflexo", "ã": "á til", "õ": "ó til", "à": "á crase", "ü": "u trema"}
