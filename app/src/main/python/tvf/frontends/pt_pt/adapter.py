"""Tiny Voca Fast for Android: what api.py needs of this front end (names of the letters). The published files are next to this one."""
from .text import NothingToPronounce, SYMBOLS, phonemize
from . import text

#: the fingerprints of tiny-voca-pt-pt 2.1: published with pronuncia-pt 0.4.5, and 2.1.1, the same weights with 0.4.6
ACCEPTED = ("493e1e8786f64d5b4db48ff5a5e08c919efc62bfcf54fe28a01b5a55134c0cd1",)


def frontend_fingerprint():
    return text.frontend_fingerprint()


LETTERS = dict(a="á", b="bê", c="cê", d="dê", e="é", f="éfe", g="guê", h="agá", i="i", j="jota", k="capa", l="éle", m="éme",
               n="éne", o="ó", p="pê", q="quê", r="érre", s="ésse", t="tê", u="u", v="vê", w="dâblio", x="xis", y="ípsilon", z="zê")
