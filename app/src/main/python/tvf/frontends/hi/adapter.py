"""Tiny Voca Fast for Android: what api.py needs of this front end (numbers, dates and English words through its normalizer, names of the vowel signs). The published files are next to this one."""
import re

from . import hi_text
from .hi_text import NothingToPronounce, SYMBOLS, frontend_fingerprint
from .hindi_text import normalize_hi


def phonemize(text):
    if not re.search("[ऀ-ॿ0-9A-Za-z]", text):
        raise NothingToPronounce(text)
    return hi_text.phonemize(normalize_hi(text).replace("।", "."))


LETTERS = {"ा": "आ की मात्रा", "ि": "छोटी इ की मात्रा", "ी": "बड़ी ई की मात्रा", "ु": "छोटे उ की मात्रा", "ू": "बड़े ऊ की मात्रा",
           "ृ": "ऋ की मात्रा", "े": "ए की मात्रा", "ै": "ऐ की मात्रा", "ो": "ओ की मात्रा", "ौ": "औ की मात्रा", "ॉ": "ऑ की मात्रा",
           "ॅ": "चंद्र", "ं": "अनुस्वार", "ँ": "चंद्रबिंदु", "ः": "विसर्ग", "़": "नुक़्ता", "्": "हलंत", "।": "पूर्ण विराम"}
