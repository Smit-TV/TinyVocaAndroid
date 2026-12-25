"""Tiny Voca Fast for Android: Latin American Spanish by the model tiny-voca-es, written after the rules of tiny-voca-latam: "c" and "z" as
"s", "ll" as "y", and the names of Mexico and Guatemala whose "x" is read in another way. All else is ../es."""
import re
from types import SimpleNamespace

from tvf import frontends

_spanish = frontends.load("es")
SYMBOLS, NothingToPronounce, frontend_fingerprint = _spanish.SYMBOLS, _spanish.NothingToPronounce, _spanish.frontend_fingerprint
_AS = {SYMBOLS.index("θ"): SYMBOLS.index("s"), SYMBOLS.index("ʎ"): SYMBOLS.index("ʝ")}
_NAMES = {"oaxaca": "uajaca", "oaxaqueño": "uajaqueño", "oaxaqueña": "uajaqueña", "texas": "tejas", "texano": "tejano", "texana": "tejana", "xalapa": "jalapa",
          "xela": "shela", "mixco": "mishco", "xocomil": "shocomil", "ximena": "jimena"}
_NAME = re.compile(r"(?<!\w)(" + "|".join(_NAMES) + r")(?!\w)", re.IGNORECASE)


def phonemize(sentence):
    phones = _spanish.phonemize(_NAME.sub(lambda m: _NAMES[m.group(1).lower()], sentence))
    return SimpleNamespace(ids=[_AS.get(i, i) for i in phones.ids], stress=list(phones.stress))
