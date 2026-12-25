"""Tiny Voca Fast for Android: what api.py needs of this front end (text it cannot read is left out instead of refused). The published files are next to this one."""
import os

os.environ.setdefault("PYPINYIN_NO_DICT_COPY", "1")  # half the memory

from . import text, words  # noqa: F401  (words: also for the other Chinese voices)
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


_READABLE = frozenset("，。？！；：、…—")
_AS = str.maketrans({"“": "", "”": "", "（": "，", "）": "，", "嗯": "恩", "呣": "姆", "噷": "哼", "哟": "呦", "唷": "呦", "诶": "唉", "欸": "唉"})


def in_characters(sentence):
    """The sentence in Chinese characters and a few marks, for the other Chinese voices: numbers, signs and Latin letters
    are written out here, and the syllables those voices have no sound for are replaced by the nearest ones."""
    said, _ = text._strip_decorative(sentence)
    said = text.normalize_text(text.text_normalize(said)).translate(_AS)
    said = "".join(c if text._CJK.match(c) or c in _READABLE else " " for c in said)
    if not any(map(text._CJK.match, said)):
        raise NothingToPronounce(sentence)
    return said.strip()
