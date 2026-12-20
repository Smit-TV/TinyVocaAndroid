"""Turkish front end: text -> phoneme tokens with a stress feature.

Same interface as the Egyptian, Persian and Urdu front ends it replaces, so the model, annotation and training code are unchanged.

  text -> tr_normalize.normalize (numbers, ordinals, dates, abbreviations, suffix apostrophes) -> phrases (split at pause
       punctuation, kept as tokens) -> eSpeak NG's Turkish voice per phrase (IPA, one separator between phonemes, stress) -> tokens

* eSpeak NG comes from the espeakng-loader wheel (library + data), so the phonemes do not depend on a system install.
  Its version is part of the runtime identity recorded by annotation.
* A token is one phoneme. Inventory: the eight Turkish vowels a e i o u y ø ɯ and their long forms (eSpeak lengthens the vowel
  before soft g: dağ daː, öğretmen øːretmen, ışığı ɯʃɯː; eSpeak writes that one ɯɯ); eSpeak's open/closed allophones ɛ ɪ ɔ ʊ œ æ are written e i o u ø e (the model
  learns the allophony from context). Consonants p b t d k ɡ c ɟ (palatal k/g before front vowels and in kâr, gâvur) f v s z ʃ ʒ
  h m n l ɫ (clear / dark l) r j tʃ dʒ; eSpeak's tap ɾ and ɹ are r, foreign x is h, q is k, w is v, ʔ is dropped.
  A geminate (tː) is two identical tokens.
* Stress is eSpeak's primary stress, a parallel feature on the vowel that carries it (1 = primary).
* Punctuation, word boundaries and the utterance edges are tokens that may last zero frames.
"""

from dataclasses import dataclass, field
import ctypes
import hashlib
import json
import os
import re
import threading
import unicodedata

from .tr_normalize import normalize

FRONTEND_VERSION = "tr-2"
FRONTENDS = ("tr",)
FRONTEND_VARIABLE = "TINY_VOCA_FRONTEND"
_frontend = "tr"

PAD, BOS, EOS, SP, UNK = "<pad>", "<bos>", "<eos>", "<sp>", "<unk>"
SPECIALS = (PAD, BOS, EOS, SP, UNK)
PUNCTUATION = (",", ".", "?", "!", ";", ":", "…")
PAUSE_PUNCT = ",.?!:;…"
_PUNCT_MAP = {",": ",", ".": ".", "?": "?", "!": "!", ";": ";", ":": ":", "…": "…"}
CONSONANTS = ("p", "b", "t", "d", "k", "ɡ", "c", "ɟ", "f", "v", "s", "z", "ʃ", "ʒ", "h", "m", "n", "l", "ɫ", "r", "j", "tʃ", "dʒ")
VOWELS = ("a", "e", "i", "o", "u", "y", "ø", "ɯ", "aː", "eː", "iː", "oː", "uː", "yː", "øː", "ɯː")
_nfc = lambda x: unicodedata.normalize("NFC", x)
CONSONANTS, VOWELS = tuple(map(_nfc, CONSONANTS)), tuple(map(_nfc, VOWELS))
PHONES = CONSONANTS + VOWELS
# Append-only: changing the order or removing a symbol invalidates checkpoints.
SYMBOLS = SPECIALS + PUNCTUATION + PHONES
SYMBOL_TO_ID = {symbol: index for index, symbol in enumerate(SYMBOLS)}
PHONE_SET = frozenset(PHONES)
PHONE_IDS = frozenset(SYMBOL_TO_ID[p] for p in PHONES) | {SYMBOL_TO_ID[UNK]}
VOICELESS = frozenset(("p", "t", "k", "c", "f", "s", "ʃ", "h", "tʃ"))
VOWEL_SET = frozenset(VOWELS)

_MAP = {"ɛ": "e", "æ": "e", "ɪ": "i", "ɔ": "o", "ʊ": "u", "œ": "ø", "ø": "y", "ʏ": "y", "øː": "yː", "ɐ": "a", "ʌ": "a", "ə": "a", "ɑ": "a", "ɒ": "o",
        "ɛː": "eː", "æː": "eː", "ɪː": "iː", "ɔː": "oː", "ʊː": "uː", "œː": "øː", "ɑː": "aː", "ɜː": "eː", "əː": "eː",
        "ɯɯ": "ɯː", "ɾ": "r", "ɹ": "r", "x": "h", "ɣ": "ɡ", "q": "k", "w": "v", "θ": "s", "ð": "z", "ɲ": "n", "ŋ": "n", "ɟː": "ɟ"}
_MAP = {_nfc(k): _nfc(v) for k, v in _MAP.items()}
_SPLIT = {"aɪ": ("a", "j"), "aʊ": ("a", "v"), "eɪ": ("e", "j"), "oʊ": ("o",), "əʊ": ("o",), "ɔɪ": ("o", "j"), "ts": ("t", "s"),
          "dz": ("d", "z"), "ʔ": ()}
_TR_WORD = re.compile(r"[a-zA-ZçğıöşüâîûÇĞİÖŞÜÂÎÛ]")


class NothingToPronounce(ValueError):
    """The text has no Turkish word to say."""


@dataclass(frozen=True)
class Phonemized:
    symbols: tuple
    ids: tuple
    stress: tuple
    unknown: tuple
    optional: tuple = field(default=())
    diacritized: tuple = field(default=())  # here: eSpeak's IPA of each phrase, for inspection

    def __len__(self):
        return len(self.ids)


def frontend():
    return _frontend


def set_frontend(name):
    if name not in FRONTENDS:
        raise ValueError(f"front end must be one of {FRONTENDS}, not {name!r}")


def _espeak_version():
    try:
        import importlib.metadata as md
        return md.version("espeakng-loader")
    except Exception:
        return "unknown"


def frontend_identity():
    return {"frontend_version": FRONTEND_VERSION, "phonemizer": "eSpeak NG tr (IPA) via espeakng-loader + inventory map",
            "symbols": list(SYMBOLS)}


def frontend_runtime():
    h = hashlib.sha256()
    for name in ("text.py", "tr_normalize.py"):
        h.update(open(os.path.join(os.path.dirname(__file__), name), "rb").read())
    return {"phonemizer": h.hexdigest(), "espeakng_loader": _espeak_version()}


def frontend_fingerprint():
    return hashlib.sha256(json.dumps(frontend_identity(), sort_keys=True, ensure_ascii=False).encode()).hexdigest()


_lib = None
_lock = threading.Lock()
_mem = {}
_MODE = 0x02 | (ord("_") << 8)   # IPA, "_" between phonemes


def _espeak():
    global _lib
    if _lib is None:
        import espeakng_loader
        lib = ctypes.cdll.LoadLibrary(espeakng_loader.get_library_path())
        lib.espeak_Initialize.restype = ctypes.c_int
        if lib.espeak_Initialize(0x02, 0, espeakng_loader.get_data_path().encode(), 0) <= 0:
            raise RuntimeError("eSpeak NG failed to initialize")
        if lib.espeak_SetVoiceByName(b"tr") != 0:
            raise RuntimeError("eSpeak NG has no Turkish voice")
        lib.espeak_TextToPhonemes.restype = ctypes.c_char_p
        lib.espeak_TextToPhonemes.argtypes = [ctypes.POINTER(ctypes.c_char_p), ctypes.c_int, ctypes.c_int]
        _lib = lib
    return _lib


def _ipa(phrase):
    """eSpeak IPA of one phrase: words separated by spaces, phonemes by '_'."""
    if phrase in _mem:
        return _mem[phrase]
    with _lock:
        lib = _espeak()
        buf = ctypes.c_char_p(phrase.encode()); ptr = ctypes.pointer(buf); out = []
        while ptr.contents.value:
            r = lib.espeak_TextToPhonemes(ptr, 1, _MODE)
            if r:
                out.append(r.decode())
    res = " ".join(" ".join(out).split())
    _mem[phrase] = res
    return res


def prefetch(texts):
    """Interface parity (eSpeak is fast; nothing to batch)."""


def sentence_addressee(text):
    """Interface parity with the Egyptian front end."""
    return None


def passage_addressee(text):
    return None


def split_phrases(text):
    """[(phrase, punct)] split at pause punctuation; punct is the closing mark or '' at the end."""
    parts = re.split(f"([{re.escape(PAUSE_PUNCT)}]+)", text)
    out = []
    for i in range(0, len(parts), 2):
        ph = " ".join(parts[i].split()); pu = parts[i + 1][0] if i + 1 < len(parts) else ""
        if ph and _TR_WORD.search(ph):
            out.append((ph, pu))
        elif pu and out:
            out[-1] = (out[-1][0], out[-1][1] or pu)
    return out


def _word_tokens(word):
    """eSpeak word ('k_ɪ_t_ˈaː_b') -> (symbols, stress, unknown)."""
    symbols, stress, unknown = [], [], []
    word = re.sub(r"\([a-z]+\)", "", word)   # language-switch markers
    # tr-2: eSpeak reads ı-ğ-ı as ɯɯ + ɯ (three ı: yaptığı, krallığını); Turkish has one long ı, as eSpeak already does for u-ğ-u.
    word = re.sub(r"ɯɯ_([ˈˌ]?)ɯ(?![ɯː])", r"\1ɯɯ", word)
    for raw in word.split("_"):
        primary = "ˈ" in raw
        p = re.sub("ː+", "ː", _nfc(raw.replace("ˈ", "").replace("ˌ", "").replace("ʲ", "")))
        if not p:
            continue
        gem = p.endswith("ː") and p[:-1] in CONSONANTS
        if gem:
            p = p[:-1]
        seq = _SPLIT[p] if p in _SPLIT else (_MAP.get(p, p),)
        for k, s in enumerate(seq):
            if s not in PHONE_SET:
                symbols.append(UNK); stress.append(0); unknown.append(raw); continue
            symbols.append(s); stress.append(1 if primary and k == 0 and s in VOWEL_SET else 0)
        if gem and seq:
            symbols.append(symbols[-1]); stress.append(0)
    if sum(stress) > 1:   # one primary per word: keep the last
        last = max(i for i, v in enumerate(stress) if v)
        stress = [1 if i == last else 0 for i in range(len(stress))]
    return symbols, stress, unknown


def tokenize_ipa(ipa):
    symbols, stress, unknown = [], [], []
    for word in ipa.split():
        s, st, unk = _word_tokens(word)
        if not s:
            continue
        if symbols:
            symbols.append(SP); stress.append(0)
        symbols += s; stress += st; unknown += unk
    return symbols, stress, unknown


def phonemize(text, addressee=None):
    """``addressee`` is accepted for interface parity and ignored."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("text must not be empty")
    parts = split_phrases(normalize(text))
    if not parts:
        raise NothingToPronounce("the text has nothing to pronounce")
    symbols, stress, unknown, shown = [BOS], [0], [], []
    for phrase, pu in parts:
        r = _ipa(phrase)
        s, st, unk = tokenize_ipa(r)
        if not s:
            continue
        if symbols[-1] != BOS and symbols[-1] not in PUNCTUATION:
            symbols.append(SP); stress.append(0)
        symbols += s; stress += st; unknown += unk; shown.append(r)
        if pu:
            symbols.append(_PUNCT_MAP.get(pu, ",")); stress.append(0)
    symbols.append(EOS); stress.append(0)
    if not any(s in PHONE_SET for s in symbols):
        raise NothingToPronounce("the text has nothing to pronounce")
    return Phonemized(tuple(symbols), tuple(SYMBOL_TO_ID[s] for s in symbols), tuple(stress), tuple(unknown),
                      tuple(0 for _ in symbols), tuple(shown))


def drop(ph, remove):
    """Copy of ``ph`` without the token positions in ``remove`` (interface parity; no optional tokens here)."""
    remove = set(remove)
    keep = [i for i in range(len(ph.symbols)) if i not in remove]
    pick = lambda seq: tuple(seq[i] for i in keep) if seq else seq
    return Phonemized(pick(ph.symbols), pick(ph.ids), pick(ph.stress), ph.unknown, pick(ph.optional), ph.diacritized)


def is_phone(token_ids):
    return [int(i) in PHONE_IDS for i in token_ids]
