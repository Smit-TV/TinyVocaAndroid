"""Tiny Voca Fast for Android: what api.py needs of this front end (numbers and Cyrillic through its normalizer, names of the letters). The published files are next to this one."""
from . import uz_text, uzbek_normalize
from .uz_text import NothingToPronounce, SYMBOLS

# frontend_identity() hashes uz_text.py itself (unchanged, SHA-256 below); in the APK only its compiled form is there
_CODE = "a20939a91b8851ca993bc30c8e9acd25f1a7e1cb545e51117eddeea854fda26e"


def frontend_fingerprint():
    import hashlib
    import json
    identity = {"frontend_version": uz_text.FRONTEND_VERSION, "language": "uz", "symbols": list(SYMBOLS), "map": uz_text.MAP,
                "stress": "last vowel; baseline", "code_sha256": _CODE}
    return hashlib.sha256(json.dumps(identity, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def phonemize(text):
    return uz_text.phonemize(uzbek_normalize.normalize(text, mode="infer"))


LETTERS = dict(b="be", c="se", d="de", f="ef", g="ge", h="ha", j="je", k="ka", l="el", m="em", n="en", p="pe", q="qa", r="er",
               s="es", t="te", v="ve", w="dubl ve", x="xa", y="ye", z="ze")
