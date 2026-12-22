"""Tiny Voca Fast for Android: what api.py needs of this front end (the phonemizer class the others have, names of the letters). The published files are next to this one."""
from types import SimpleNamespace

from . import g2p_it

SYMBOLS = g2p_it.SYMBOLS
frontend_fingerprint = g2p_it.impronta
# vocina.json carries the fingerprint of the word data the model was trained with; the project itself speaks with these
# newer data (its published site does), and the symbols and rules are the same.
ACCEPTED = ("60b58eaafeffe34b40284485cfac143ed3df1d8ec718b67b4f58bc46cd002a6b",)


class NothingToPronounce(ValueError):
    pass


def phonemize(text):
    # frasi() writes numbers and abbreviations out, and leaves out what has no letter
    sentences = g2p_it.frasi(text)
    if not sentences:
        raise NothingToPronounce(text)
    out = g2p_it.fonemi(" ".join(sentences))
    return SimpleNamespace(ids=out["ids"], stress=out["stress"])


LETTERS = dict(a="a", b="bi", c="ci", d="di", e="e", f="effe", g="gi", h="acca", i="i", j="i lunga", k="cappa", l="elle",
               m="emme", n="enne", o="o", p="pi", q="cu", r="erre", s="esse", t="ti", u="u", v="vu", w="doppia vu", x="ics",
               y="ipsilon", z="zeta")
