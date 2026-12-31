"""Extra dictionaries that respell words (Settings > Pronunciation dictionaries), for the voices of any language.

Such a dictionary (a .tvd file, lexicon.py; "kind": "respell" in the list) gives for a word that the front end of its language reads
wrong, or not at all, a spelling it reads right: "browser" is "браузэр" for a Kazakh voice, "brauzer" for a Spanish one. The words
are replaced in the text before the front end sees it, so this works with every front end. scripts/make_respellings.py makes them.

Keys that begin with "#" are not words:
  #not    the front ends (folders of tvf/frontends) that read these words well by themselves, with spaces between them
  #first  the text has no spaces between words (Chinese, Japanese, Thai): the first characters of all words here; the longest word
          that begins at a character is looked for, and the keys are the first two characters: "word=spelling" with spaces between them"""
from __future__ import annotations

import re

# a letter and the marks that belong to it
_WORD = re.compile(r"(?:[^\W\d_](?:[\u0300-\u036f\u0591-\u05c7\u0610-\u061a\u064b-\u065f\u0670\u0711\u200c\u200d\u0e31-\u0e4e]"
                   r"|(?![\u0964\u0965\d])[\u0900-\u0dff])*)+")
_LATIN = re.compile(r"[A-Za-z]")


class Speller:
    """The dictionaries of one language, in their order: the first that has the word is used."""

    def __init__(self, dictionaries):
        self._all = [(d, frozenset((d.get("#not") or "").split()), frozenset(d.get("#first") or "")) for d in dictionaries]

    def spell(self, text: str, front: str) -> str:
        words = [d for d, but, first in self._all if front not in but and not first]
        joined = [(d, first) for d, but, first in self._all if front not in but and first]
        if words:
            shouted = text.upper() == text

            def word(match):
                written = match.group()
                if len(written) <= 4 and written.isupper() and not shouted and _LATIN.match(written):
                    return written  # letters rather than a word: "the WHO"
                key = written.lower()
                return next((found for found in (d.get(key) for d in words) if found), written)

            text = _WORD.sub(word, text)
        for dictionary, first in joined:
            text = _joined(text, dictionary, first)
        return text


def _joined(text: str, dictionary, first) -> str:
    out, i = [], 0
    while i < len(text):
        if text[i] in first and i + 1 < len(text):
            entry = dictionary.get(text[i:i + 2])
            found = entry and max((pair.split("=") for pair in entry.split(" ") if text.startswith(pair.split("=")[0], i)),
                                  key=lambda pair: len(pair[0]), default=None)
            if found:
                out.append(found[1])
                i += len(found[0])
                continue
        out.append(text[i])
        i += 1
    return "".join(out)
