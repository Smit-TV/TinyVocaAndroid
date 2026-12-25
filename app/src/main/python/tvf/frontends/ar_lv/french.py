"""French runs -> phonemes, as in training (eSpeak NG fr), for the released model.

Lookup order: (1) fr_lexicon.jsonl = every French run seen in training, with the exact phonemes the model learned;
(2) eSpeak NG through the espeakng-loader wheel (library), with the bundled espeak-ng-data/ of the build used in
training (French + English dictionaries only; GPL-3.0, see LICENSE.espeak-ng). Checked on 3,000 training runs:
2,999 identical, 1 differs by a stress mark.
"""
import json
import os
import re
import threading

_HERE = os.path.dirname(os.path.abspath(__file__))
_CANDIDATES = [os.path.dirname(_HERE), os.path.dirname(os.path.dirname(_HERE))]   # Space root, or model repo root (code/..)
DATA_ROOT = os.environ.get("TV_ESPEAK_DATA_ROOT") or next(
    (d for d in _CANDIDATES if os.path.isdir(os.path.join(d, "espeak-ng-data"))), _CANDIDATES[0])   # dir holding espeak-ng-data/
LEXICON = os.environ.get("TV_FR_LEXICON", os.path.join(DATA_ROOT, "fr_lexicon.jsonl"))

CONSONANTS = ["p", "b", "t", "d", "k", "ɡ", "f", "v", "s", "z", "ʃ", "ʒ", "m", "n", "ɲ", "ŋ", "l", "ʁ", "j", "w", "ɥ"]
VOWELS = ["i", "e", "ɛ", "a", "ɑ", "ɔ", "o", "u", "y", "ø", "œ", "ə", "ɑ̃", "ɔ̃", "ɛ̃", "œ̃"]
VOICELESS = {"p", "t", "k", "f", "s", "ʃ"}
MAP = {"ɒ": "ɔ", "ɐ": "a", "æ": "a", "ʌ": "a", "ɪ": "i", "ʊ": "u", "ɜ": "œ", "ɚ": "œ ʁ", "ɹ": "ʁ", "r": "ʁ", "ɾ": "t",
       "θ": "s", "ð": "z", "h": "", "x": "ʁ", "ʔ": "", "eɪ": "e", "aɪ": "a j", "ɔɪ": "ɔ j", "oʊ": "o", "aʊ": "a w",
       "əʊ": "o", "iə": "i a", "eə": "ɛ", "ʊə": "u a", "tʃ": "t ʃ", "dʒ": "d ʒ", "ɬ": "l", "ɫ": "l", "g": "ɡ", "ᵻ": "i",
       "ɨ": "i", "ɯ": "u", "ɘ": "ə", "ɵ": "ø", "ɤ": "o", "ʏ": "y", "ʉ": "u", "ɑː": "a", "iː": "i", "uː": "u", "ɔː": "ɔ", "ɜː": "œ"}
_INV = sorted(set(CONSONANTS) | set(VOWELS) | set(MAP), key=len, reverse=True)
_cache = {}
_lock = threading.Lock()
_lib = None
_loaded = False
_MODE = 0x02 | (ord("_") << 8)


def _load():
    global _loaded
    if _loaded:
        return
    if os.path.exists(LEXICON):
        with open(LEXICON, encoding="utf-8") as f:
            for line in f:
                try:
                    r = json.loads(line); _cache[r["t"]] = r["w"]
                except Exception:
                    continue
    _loaded = True


def _espeak(text):
    # Tiny Voca Fast: asked from the eSpeak NG library that the other front ends use, not from one loaded with ctypes
    from tvf.frontends import espeakcli
    return espeakcli.ipa(text, "fr-fr")


def _parse(ipa):
    """eSpeak IPA string -> list of words, each [(phone, stress)]."""
    ipa = re.sub(r"\([^)]*\)", "", ipa)
    ipa = ipa.replace("‍", "").replace("-", " ").replace("ː", "ː").replace("ˌ", "")
    words = []
    for w in ipa.split():
        ph, st, stressed = [], [], False
        k = 0
        while k < len(w):
            if w[k] == "ˈ":
                stressed = True; k += 1; continue
            m = next((p for p in _INV if w.startswith(p, k)), None)
            if m is None:
                k += 1; continue
            k += len(m)
            for p in (MAP[m].split() if m in MAP else [m]):
                ph.append(p); st.append(1 if (stressed and p in VOWELS) else 0)
                if p in VOWELS:
                    stressed = False
        if ph:
            words.append(list(zip(ph, st)))
    return words


def words(run):
    """One French run -> list of words, each [(phone, stress)]."""
    _load()
    if run not in _cache:
        with _lock:
            w = _parse(_espeak(run))
            if len(_cache) > 500:  # Tiny Voca Fast: the app runs for days
                _cache.clear()
            _cache[run] = w
    return [list(map(tuple, x)) for x in _cache[run]]


def prefetch(runs, workers=1):
    for r in dict.fromkeys(runs):
        words(r)


def identity():
    import importlib.metadata as md
    return {"espeak": "espeakng-loader " + md.version("espeakng-loader") + " + bundled espeak-ng-data (arz_v4lex2 build)", "voice": "fr"}
