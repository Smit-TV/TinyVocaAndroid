"""Spanish (Rioplatense) front end: text -> phoneme tokens with a stress feature.

Replaces Alpa's Sanskrit front end; same interface (``phonemize``, ``SYMBOLS``, ``Phonemized``).

* One token per phoneme. Rioplatense: seseo (c/z -> s), yeismo with ll/y -> ``S`` (sh/zh),
  j/g(e,i) -> ``x``, ch -> ``C``, rr and initial r -> trill ``R``, other r -> tap ``r``, h silent, v -> b.
* Stress is a parallel feature on each vowel (0 none, 1 unstressed, 2 stressed), taken from the
  written accent or the default rule (vowel/n/s final -> penultimate, else last). Unaccented
  monosyllabic function words are unstressed.
* Unaccented i/u next to another vowel become the glides ``j``/``w`` (diphthongs).
* Word boundaries and punctuation are tokens that may last zero frames.

Characters outside Spanish (digits, other letters) are reported in ``Phonemized.unknown``.
"""

from dataclasses import dataclass
import hashlib
import json
import re
import unicodedata

FRONTEND_VERSION = 1

PAD, BOS, EOS, SP, UNK = "<pad>", "<bos>", "<eos>", "<sp>", "<unk>"
SPECIALS = (PAD, BOS, EOS, SP, UNK)
PUNCTUATION = (",", "?", "!", ".")
VOWELS = ("a", "e", "i", "o", "u")
CONSONANTS = ("p", "b", "t", "d", "k", "g", "f", "s", "x", "S", "C", "m", "n", "N", "l", "r", "R", "j", "w")
PHONES = VOWELS + CONSONANTS
SYMBOLS = SPECIALS + PUNCTUATION + PHONES
SYMBOL_TO_ID = {symbol: index for index, symbol in enumerate(SYMBOLS)}
PHONE_SET = frozenset(PHONES)
PHONE_IDS = frozenset(SYMBOL_TO_ID[p] for p in PHONES) | {SYMBOL_TO_ID[UNK]}
VOWEL_SET = frozenset(VOWELS)
VOICELESS = frozenset("ptkfsxSC")
# Sound groups for model.Polish: vowels/nasals/liquids/glides, stops, hiss, breath.
OPEN = VOWELS + tuple("mnNlrRjw")
STOPS = tuple("pbtdkg")
HISS = tuple("fsSC")
BREATH = ("x",)
WEIGHT_NONE, UNSTRESSED, STRESSED = 0, 1, 2

_ACCENTED = dict(zip("áéíóú", "aeiou"))
_LETTERS = frozenset("abcdefghijklmnñopqrstuvwxyzáéíóúü")
_STRONG = frozenset("aeo")
_UNSTRESSED_WORDS = frozenset("""a al de del el la las lo los un una unos unas y e o u ni que en con por
    sin se me te le les nos os mi mis tu tus su sus si como cuando donde mas pero para""".split())
_MARKS_TO_TOKEN = {",": ",", ";": ",", ":": ",", "…": ",", "–": ",", "—": ",", "(": ",", ")": ",",
                   ".": ".", "?": "?", "!": "!"}
_DROP = dict.fromkeys(map(ord, "¿¡'\"`´‘’“”«»-"))
_PIECE = re.compile(r"\s+|([" + re.escape("".join(_MARKS_TO_TOKEN)) + r"])")


@dataclass(frozen=True)
class Phonemized:
    symbols: tuple
    ids: tuple
    weight: tuple
    unknown: tuple

    def __len__(self):
        return len(self.ids)


def frontend_identity():
    return {"frontend": "alpa-es", "frontend_version": FRONTEND_VERSION, "symbols": list(SYMBOLS)}


def frontend_fingerprint():
    return hashlib.sha256(json.dumps(frontend_identity(), sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def normalize_text(text):
    text = unicodedata.normalize("NFC", text).lower().translate(_DROP)
    return re.sub(r"\s+", " ", text).strip()


def _letters_to_phones(word):
    """Word -> list of (phone, accented) before glides and stress. Vowels carry accented=True/False."""
    out, i, n = [], 0, len(word)
    nxt = lambda k: word[k] if k < n else ""
    while i < n:
        ch, c2 = word[i], nxt(i + 1)
        if ch in "aeiou":
            out.append((ch, False))
        elif ch in _ACCENTED:
            out.append((_ACCENTED[ch], True))
        elif ch == "ü":
            out.append(("w", None))
        elif ch == "c":
            if c2 == "h":
                out.append(("C", None)); i += 1
            else:
                out.append(("s" if c2 in "eéií" else "k", None))
        elif ch == "q":
            out.append(("k", None))
            if c2 == "u":
                i += 1
        elif ch == "g":
            if c2 == "u" and nxt(i + 2) in ("e", "é", "i", "í"):
                out.append(("g", None)); i += 1
            else:
                out.append(("x" if c2 in "eéií" else "g", None))
        elif ch == "l" and c2 == "l":
            out.append(("S", None)); i += 1
        elif ch == "r":
            if c2 == "r":
                out.append(("R", None)); i += 1
            elif i == 0 or word[i - 1] in "nls":
                out.append(("R", None))
            else:
                out.append(("r", None))
        elif ch == "y":
            out.append(("i", False) if i == n - 1 else ("S", None))
        elif ch == "h":
            pass
        elif ch == "x":
            out.extend((("k", None), ("s", None)))
        else:
            out.append(({"j": "x", "v": "b", "z": "s", "ñ": "N", "w": "w"}.get(ch, ch), None))
        i += 1
    return out


def _word(word):
    """Word -> (phones, weights)."""
    raw = _letters_to_phones(word)
    phones = [p for p, _ in raw]
    accented = [a for _, a in raw]
    vowel_at = [k for k, p in enumerate(phones) if p in VOWEL_SET]
    # Glides: unaccented i/u adjacent to a vowel joins its syllable; in i+u / u+i the second is the nucleus.
    for k in vowel_at:
        if phones[k] not in "iu" or accented[k]:
            continue
        prev_v = k > 0 and phones[k - 1] in VOWEL_SET
        next_v = k + 1 < len(phones) and phones[k + 1] in VOWEL_SET
        if (next_v and (phones[k + 1] in _STRONG or accented[k + 1] or phones[k + 1] in "iu" and phones[k + 1] != phones[k])) \
                or (prev_v and phones[k - 1] in _STRONG):
            phones[k] = "j" if phones[k] == "i" else "w"
    nuclei = [k for k, p in enumerate(phones) if p in VOWEL_SET]
    weights = [WEIGHT_NONE] * len(phones)
    if not nuclei:
        return phones, weights
    stressed = next((k for k in nuclei if accented[k]), None)
    if stressed is None and not (len(nuclei) == 1 and word in _UNSTRESSED_WORDS):
        plain = word[-1] in "aeiouns"
        stressed = nuclei[-2] if plain and len(nuclei) > 1 else nuclei[-1]
    for k in nuclei:
        weights[k] = STRESSED if k == stressed else UNSTRESSED
    return phones, weights


def phonemize(text):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("text must not be empty")
    symbols, weight, unknown = [BOS], [WEIGHT_NONE], []
    for piece in _PIECE.split(normalize_text(text)):
        if not piece:
            continue
        if piece in _MARKS_TO_TOKEN:
            token = _MARKS_TO_TOKEN[piece]
            if symbols[-1] != token:
                symbols.append(token)
                weight.append(WEIGHT_NONE)
            continue
        odd = "".join(ch for ch in piece if ch not in _LETTERS)
        if odd:
            unknown.append(odd)
            piece = "".join(ch for ch in piece if ch in _LETTERS)
        phones, weights = _word(piece) if piece else ([UNK], [WEIGHT_NONE])
        if not phones:
            continue
        if symbols[-1] in PHONE_SET or symbols[-1] == UNK:
            symbols.append(SP)
            weight.append(WEIGHT_NONE)
        symbols.extend(phones)
        weight.extend(weights)
    symbols.append(EOS)
    weight.append(WEIGHT_NONE)
    if not any(s in PHONE_SET or s == UNK for s in symbols):
        raise ValueError("the text has nothing to pronounce")
    return Phonemized(tuple(symbols), tuple(SYMBOL_TO_ID[s] for s in symbols), tuple(weight), tuple(unknown))
