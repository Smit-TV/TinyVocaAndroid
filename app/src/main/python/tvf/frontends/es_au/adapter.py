"""Tiny Voca Fast for Android: Latin American Spanish for the voice Dora of aula-voice. The sounds of a word are those of its own rules
(../aula/spanish.py); numbers, signs, addresses and spelling are those of the Argentinian voice (../es_al)."""
import re

from tvf import frontends
from tvf.frontends import aula, espeakcli
from tvf.frontends.aula import NothingToPronounce, SYMBOLS, espeak, spanish  # noqa: F401

_spanish = frontends.load("es_al")
in_full = _spanish.in_full
#: with their stress written: "te" and "de" are weak words
LETTERS = {**_spanish.LETTERS, "b": "bé", "c": "cé", "d": "dé", "e": "é", "g": "gé", "k": "ká", "p": "pé", "q": "cú", "t": "té", "w": "doble vé", "y": "yé"}
_WORD = re.compile(r"[^\W\d_]+|[.,;:!?…—–]")


def frontend_fingerprint():
    return aula.fingerprint("aula-es")


def _spelled(match):
    word = match.group(0).lower()
    if any(c in "aeiouyáéíóúü" for c in word):
        return match.group(0)
    return " " + " ".join(LETTERS.get(c, c) for c in word) + " "


def word_sounds(word, last):
    """`last`: nothing is said after it without a pause."""
    word = word.lower()
    if last and word in spanish.STRONG:
        return spanish.STRONG[word]
    if not last and word in spanish.WEAK:
        return spanish.WEAK[word]
    sounds = spanish.read(word)
    if not sounds:  # not a Spanish spelling
        found = espeak.convert(re.sub(r"\([a-z-]+\)|_", "", espeakcli.ipa(word, "es-419")).replace("tʃ", "ʧ").replace("dʒ", "ʤ"), "es-419", None)
        return espeak.text(found) if found else ""
    return sounds[0].replace("ˈ", "ˌ") if not last and word in spanish.HALF else sounds[0]


def phonemize(sentence):
    try:
        said = _spanish.in_words(sentence, _spelled)
    except _spanish.NothingToPronounce as error:
        raise NothingToPronounce(sentence) from error
    found = _WORD.findall(said)
    parts = []
    for i, part in enumerate(found):
        if part[0].isalpha():
            letter = len(part) == 1 and part in "AEOYU" and i and found[i - 1][0].isalpha()  # "vitamina A"
            sounds = word_sounds("i" if part == "Y" else part, letter or i + 1 == len(found) or not found[i + 1][0].isalpha())
            if sounds:
                parts.append((False, sounds))
        else:
            parts.append((True, part))
    return aula.tokens(parts)
