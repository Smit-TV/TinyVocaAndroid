"""Tiny Voca Fast for Android: what api.py needs of this front end (text it cannot read is left out instead of refused). The published files are next to this one."""
import os

os.environ.setdefault("PYPINYIN_NO_DICT_COPY", "1")  # half the memory

from . import text
from .text import NothingToPronounce, SYMBOLS, UncoveredText, frontend_fingerprint


def phonemize(sentence):
    for _ in range(4):
        try:
            return text.phonemize(sentence)
        except UncoveredText as error:
            left = sentence
            for span in error.spans:
                left = left.replace(span, " ")
            if left == sentence:  # the span was made by its normalizer: keep what is Chinese
                left = "".join(c if text._CJK.match(c) or c in text.PUNCTUATION else " " for c in sentence)
            if left == sentence or not left.strip():
                break
            sentence = left
    raise NothingToPronounce(sentence)
