"""Tiny Voca Fast for Android: what api.py needs of this front end (the Greek inventory, as tiny_voca_gr/frontend.py installs it over tiny-voca's text.py). The published files are next to this one."""
import re
import unicodedata

from . import text
from .text import NothingToPronounce

CONSONANTS = tuple("p b t d k ɡ f v θ ð s z m n ŋ l r ɾ j x ɣ ç ʝ ɲ ʎ c ɟ".split())
VOWELS = ("a", "e", "i", "o", "u")
SYMBOLS = text.SPECIALS + text.PUNCTUATION + CONSONANTS + VOWELS


def normalize_text(value):
    value = unicodedata.normalize("NFC", value)
    value = value.translate(str.maketrans({";": "?", "\u037e": "?", "\u00b7": ":", "\u0387": ":",
        "«": '"', "»": '"', "“": '"', "”": '"', "’": "'", "–": "—"}))
    value = re.sub(r"\.{3,}", "…", value)
    return " ".join(value.split())


text.ESPEAK_VOICE = "el"
text.FRONTEND_VERSION = 1001
text.CONSONANTS, text.VOWELS = CONSONANTS, VOWELS
text.PHONES = CONSONANTS + VOWELS
text.SYMBOLS = SYMBOLS
text.SYMBOL_TO_ID = {s: i for i, s in enumerate(SYMBOLS)}
text.PHONE_SET = frozenset(text.PHONES)
text.PHONE_IDS = frozenset(text.SYMBOL_TO_ID[p] for p in text.PHONES) | {text.SYMBOL_TO_ID[text.UNK]}
text.VOWEL_SET = frozenset(VOWELS)
text.VOICELESS = frozenset("p t k f θ s x ç c".split())
text.FALLBACK = {"g": ("ɡ",), "ts": ("t", "s"), "dz": ("d", "z")}
text.ABBREVIATIONS = set()
text.normalize_text = normalize_text
phonemize = text.phonemize
# The project adds the eSpeak version of the machine to this; here it is always the one the app carries.
frontend_fingerprint = text.frontend_fingerprint
