"""Tiny Voca Fast for Android: what api.py needs of the reader of the Sakhiya voices (github.com/NikitHamal/Sakhiya, nvda/addon/synthDrivers/sakhiya/text,
GPL-2.0-or-later, Nikit Hamal), which is in the other files of this folder; reader.py is its __init__.py. For the voices that know Nepali sounds only:
English words are read with the nearest of them. ../ne_bi is for the voice that knows both.

The voices swallow a word or a letter that stands alone, so the reader says more with it that is not to be heard. That is written into the stress
marks: 4 more for a sound that is made and cut away, 8 more for one of a letter, which is held longer (scripts/make_sakhiya_sound.py)."""
import json
import re
from pathlib import Path
from types import SimpleNamespace

from tvf.frontends import hansda

from . import english, reader

SYMBOLS = tuple(json.loads((Path(__file__).parent / "symbols.json").read_text(encoding="utf-8")))
HIDDEN, LETTER = 4, 8
_EDGES = ("<s>", "</s>")
_IN_ADDRESS = {**reader._SYMBOLS_NE, ",": ","}


class NothingToPronounce(ValueError):
    pass


def frontend_fingerprint():
    return "sakhiya-ne"  # the project writes none into its models: the symbols decide


def prepare(voices):
    """The list of English words comes with the voices."""
    words = voices / "ne-words" / "english.lex"
    if words.exists():
        english.WORDS = str(words)


def sentences(text):
    """The voices learned from clauses, so that is what they are given; each is read with its mark at the end."""
    text, out, cut = hansda.address(text, _IN_ADDRESS), [], 0
    for start, end, _, _ in reader._clauses(text)[:-1]:
        mark = re.compile(r"[^\w\u0900-\u097f]*").match(text, end).end()
        out.append(text[cut:mark].strip())
        cut = mark
    out.append(text[cut:].strip())
    return [part for part in out if part]


class Reader:
    def __init__(self, symbols, both):
        self.symbols, self.both = tuple(symbols), both
        self.ids = {s: i for i, s in enumerate(self.symbols)}

    def inputs(self, pieces):
        ids, stress = [self.ids[_EDGES[0]]], [0]

        def add(sounds, more=0):
            for sound, level in sounds:
                if sound in self.ids:
                    ids.append(self.ids[sound])
                    stress.append(level + more)

        for i, piece in enumerate(pieces):
            if i and self.symbols[ids[-1]] not in ",.?!;":
                add(((",", 0),))
            alone = len(pieces) == 1  # what is cut away can only be at the ends
            add(piece.before if alone else (), HIDDEN)
            add(zip(piece.phones, piece.stress), LETTER if piece.letter else 0)
            add(piece.after if alone else (), HIDDEN)
        if len(ids) == 1:
            raise NothingToPronounce
        return SimpleNamespace(ids=[*ids, self.ids[_EDGES[1]]], stress=[*stress, 0])

    def phonemize(self, text):
        return self.inputs(reader.pieces([hansda.address(text, _IN_ADDRESS)], self.both, "ne", self.both, "bi81")[0])

    def spell(self, character):
        """A letter alone. The names of signs are the app's own."""
        if not character.isalpha() and not "\u0900" <= character <= "\u097f":
            return None
        pieces = reader.characters(character, self.both, "ne", self.both, "bi81")
        return self.inputs(pieces) if pieces else None


_reader = Reader(SYMBOLS, False)
phonemize, spell = _reader.phonemize, _reader.spell
