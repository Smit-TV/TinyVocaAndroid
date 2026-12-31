"""Extra pronunciation dictionaries (Settings > Pronunciation dictionaries); those that respell words are read by respell.py.

The dictionaries are open-source word lists converted at build time by scripts/make_dictionaries.py
into one file each (.tvd), published in github.com/Smit-TV/TinyVocaResources and downloaded by the Kotlin side. They
are data only: words and pronunciations, never code.

A .tvd file is sorted "word<TAB>pronunciation" lines cut into blocks of a few hundred lines, each
block compressed with zlib, then an index of the first word and place of every block:

    b"TVD1" | u32 index offset | u32 index size | blocks ... | zlib("first word\\toffset\\tsize\\n" ...)

(written by scripts/make_dictionaries.py). A word is found by a binary search of the index and one block read and unpacked (kept in a small
cache), so even the 3-million-word Russian dictionary needs almost no memory.

English pronunciations are CMUdict notation (K AE1 T) or the inventory's phones with stress marks
(k ˈæ t); they go through dizione exactly as its own exception list does. Russian ones are the word
with "+" before the stressed vowel (and ё), several readings separated by spaces, as in tiny-voca-ru's
own stress dictionary; a reading that is the word with one "+" put in is written as the place of
the "+" (дорога: 3 for дор+ога)."""
from __future__ import annotations

import bisect
import struct
import threading
import zlib
from collections import OrderedDict
from pathlib import Path

MAGIC = b"TVD1"
_HEADER = struct.Struct("<4sII")


class Dictionary:
    """One .tvd file, read on demand."""

    CACHE = 48  # unpacked blocks kept

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self._file = open(self.path, "rb")
        magic, offset, size = _HEADER.unpack(self._file.read(_HEADER.size))
        if magic != MAGIC:
            raise ValueError(f"{self.path.name} is not a pronunciation dictionary")
        self._file.seek(offset)
        index = zlib.decompress(self._file.read(size)).decode("utf-8")
        self._keys, self._places = [], []
        for line in index.splitlines():
            key, start, length = line.split("\t")
            self._keys.append(key)
            self._places.append((int(start), int(length)))
        self._blocks: OrderedDict[int, dict[str, str]] = OrderedDict()
        self._lock = threading.Lock()

    def _block(self, number: int) -> dict[str, str]:
        block = self._blocks.get(number)
        if block is not None:
            self._blocks.move_to_end(number)
            return block
        start, length = self._places[number]
        self._file.seek(start)
        text = zlib.decompress(self._file.read(length)).decode("utf-8")
        block = dict(line.split("\t", 1) for line in text.splitlines())
        self._blocks[number] = block
        if len(self._blocks) > self.CACHE:
            self._blocks.popitem(last=False)
        return block

    def get(self, word: str) -> str | None:
        number = bisect.bisect_right(self._keys, word) - 1
        if number < 0:
            return None
        with self._lock:
            return self._block(number).get(word)

    def __contains__(self, word: str) -> bool:
        return self.get(word) is not None

    def close(self) -> None:
        self._file.close()


class Several:
    """Dictionaries as one: a word is that of the first that has it."""

    def __init__(self, dictionaries):
        self._all = list(dictionaries)

    def get(self, word: str) -> str | None:
        return next((found for found in (d.get(word) for d in self._all) if found is not None), None)

    def __contains__(self, word: str) -> bool:
        return self.get(word) is not None


# ---- English (dizione) ----------------------------------------------------------------------------

def english_phonemizer(directory: Path):
    """dizione's Phonemizer, with room for an extra dictionary ([use_english])."""
    from dizione import tables
    from dizione.engine import Phonemizer

    class WithDictionary(Phonemizer):
        dictionary: Dictionary | None = None
        prefer = False

        def _extra(self, word):
            if self.dictionary is None:
                return None
            text = self.dictionary.get(word)
            if text is None:
                return None
            try:
                return self._entry(word, tables._pronunciation(text))
            except (ValueError, KeyError, IndexError):
                return None  # a symbol the inventory lacks: the word is read as before

        def known(self, word):
            # The user's own words and the hand-written exceptions always win.
            if word in self.overrides or word in self.exceptions:
                return super().known(word)
            if self.prefer:
                found = self._extra(word)
                if found is not None:
                    return found
                return super().known(word)
            found = super().known(word)
            return found if found is not None else self._extra(word)

    return WithDictionary(directory)


def use_english(phonemizer, dictionary: Dictionary | None, prefer: bool) -> None:
    phonemizer.dictionary = dictionary
    phonemizer.prefer = prefer
    phonemizer._cache = {}


# ---- Russian (tiny-voca-ru) -----------------------------------------------------------------------

def russian_stress():
    """tiny-voca-ru's "lite" stress (its dictionary and accent model), with room for an extra
    dictionary ([use_russian]). Words the extra dictionary knows are stressed by it instead of the
    accent model (or, with prefer, instead of the built-in dictionary as well)."""
    from tiny_voca_ru.frontend.stress import CLITICS, LiteStress, fold

    class WithDictionary(LiteStress):
        dictionary: Dictionary | None = None
        prefer = False

        def _extra(self, word: str) -> list[str]:
            if self.dictionary is None:
                return []
            key = fold(word)
            text = self.dictionary.get(key)
            if not text:
                return []
            # a number is the place of the "+" in the word (the build script's short form)
            found = [key[:int(r)] + "+" + key[int(r):] if r.isdigit() else r for r in text.split(" ")]
            found = [r for r in found if fold(r) == key]
            if "ё" in word:  # a word written with ё keeps it
                found = [r for r in found if r.replace("+", "") == word]
            return found

        def readings(self, word: str) -> list[str]:
            lower = word.lower().replace("+", "")
            if lower in CLITICS:
                return []
            own = self.lexicon.get(fold(lower), ())
            # A homograph (з+амок / зам+ок) keeps the built-in readings: their order was chosen by hand.
            if self.prefer and len(own) < 2:
                return self._extra(lower) or super().readings(word)
            if own:
                return super().readings(word)
            return self._extra(lower) or super().readings(word)

    return WithDictionary()


def use_russian(stress, dictionary: Dictionary | None, prefer: bool) -> None:
    stress.dictionary = dictionary
    stress.prefer = prefer
