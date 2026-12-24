"""Tiny Voca Fast for Android: what api.py needs of this front end (names of the letters and vowel signs). The published files are next to this one."""
from . import text
from .text import NothingToPronounce, SYMBOLS, frontend_fingerprint, phonemize  # noqa: F401

# The model's config.json carries this one, though the front end published with it gives another; its symbols are the same, in the same order.
ACCEPTED = ("54cece4f400be1fbb56c30bbeedbcdcf5d432702e6d8c6389f44fbb79dc4c94b",)

LETTERS = {"া": "আ কার", "ি": "হ্রস্ব ই কার", "ী": "দীর্ঘ ঈ কার", "ু": "হ্রস্ব উ কার", "ূ": "দীর্ঘ ঊ কার", "ৃ": "ঋ কার", "ে": "এ কার",
           "ৈ": "ঐ কার", "ো": "ও কার", "ৌ": "ঔ কার", "্": "হসন্ত", "ং": "অনুস্বার", "ঃ": "বিসর্গ", "ঁ": "চন্দ্রবিন্দু", "়": "নুকতা",
           "ৎ": "খণ্ড ত", "।": "দাঁড়ি", "ই": "হ্রস্ব ই", "ঈ": "দীর্ঘ ঈ", "উ": "হ্রস্ব উ", "ঊ": "দীর্ঘ ঊ", "জ": "বর্গীয় জ",
           "য": "অন্তঃস্থ য", "ণ": "মূর্ধন্য ণ", "ন": "দন্ত্য ন", "শ": "তালব্য শ", "ষ": "মূর্ধন্য ষ", "স": "দন্ত্য স"}
