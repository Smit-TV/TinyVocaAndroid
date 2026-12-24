"""Sanskrit front end: text -> phoneme tokens with a syllable-weight feature.

The same code runs during data preparation, training and inference, so tokens
can never drift between them.

* A token is one Sanskrit phoneme in SLP1 notation (``k``, ``A``, ``w``, ``z``,
  ...), so every retroflex and every long vowel is a single token.
* Syllable weight is a parallel feature carried by each syllable's vowel
  (0 none, 1 laghu, 2 guru), not a token, so it never has to be given audio
  frames. It takes the place of lexical stress in an English front end.
* Utterance edges, word boundaries and punctuation are explicit tokens that may
  last zero frames. They carry pauses when the recording has them.

Devanagari is read directly: a consonant letter carries the inherent ``a``
unless a vowel sign or a virama follows, and that vowel is never dropped (no
Hindi-style schwa deletion). Other Brahmic scripts are first converted to
Devanagari with the optional ``indic-transliteration`` package.

Pronunciation rules applied here:

* Anusvara inside a word becomes the nasal of the following stop's class
  (``aMga`` and ``aNga`` give the same tokens); before a pause it is ``m``.
  Elsewhere it stays ``M`` and the model learns its sound from the recordings,
  as it does for visarga ``H``.
* An aspirated stop is written as the plain stop followed by ``h``: ``K`` is
  ``k h``, ``D`` is ``d h``. The breath gets its own duration, and a model that
  starts from English weights aspirates at once. For syllable weight the pair
  still counts as one consonant.
* The rare vowels are written with frequent ones so they are never untrained:
  long vocalic ``F`` is ``f`` with guru weight, vocalic ``x`` is ``l f``.
  Retroflex ``L`` is ``l``. Candrabindu is read as anusvara.
* A colon typed after a letter that ends in a vowel is a visarga; ``(...)``
  and verse numbers between dandas are not recited and are removed.

Letters outside Sanskrit (nukta consonants, candra vowels, digits, Latin) are
reported in ``Phonemized.unknown`` so that data preparation can leave such
recordings out. A nukta consonant is read as its base consonant; anything else
becomes ``<unk>``.

The token layout follows tiny-voca's English front end (Muhammed Nazeem); the
pronunciation and scansion rules follow Vagdhenu's Sanskrit front end
(Prathosh A P). Both are Apache-2.0; this file is a separate implementation.
"""

from dataclasses import dataclass
import hashlib
import json
import re
import unicodedata

FRONTEND_VERSION = 2      # 2: aspirated stops are written as stop + h

PAD, BOS, EOS, SP, UNK = "<pad>", "<bos>", "<eos>", "<sp>", "<unk>"
SPECIALS = (PAD, BOS, EOS, SP, UNK)
DANDA, DOUBLE_DANDA, YATI = "|", "||", "<yati>"
PUNCTUATION = (",", "?", "!", DANDA, DOUBLE_DANDA, YATI)
VOWELS = ("a", "A", "i", "I", "u", "U", "f", "e", "E", "o", "O")
CONSONANTS = ("k", "g", "N", "c", "j", "Y", "w", "q", "R", "t", "d", "n", "p", "b", "m", "y", "r", "l", "v", "S", "z", "s", "h")
MARKS = ("M", "H")
PHONES = VOWELS + CONSONANTS + MARKS
# Append-only: changing the order or removing a symbol invalidates checkpoints.
SYMBOLS = SPECIALS + PUNCTUATION + PHONES
SYMBOL_TO_ID = {symbol: index for index, symbol in enumerate(SYMBOLS)}
PHONE_SET = frozenset(PHONES)
PHONE_IDS = frozenset(SYMBOL_TO_ID[p] for p in PHONES) | {SYMBOL_TO_ID[UNK]}
VOWEL_SET = frozenset(VOWELS)
VOICELESS = frozenset("kcwtpSzsH")
WEIGHT_NONE, LAGHU, GURU = 0, 1, 2

_INDEPENDENT = dict(zip("अआइईउऊऋॠऌॡएऐओऔ", "aAiIuUfFxXeEoO"))
_SIGNS = dict(zip("ािीुूृॄॢॣेैोौ", "AiIuUfFxXeEoO"))
_CONSONANTS = dict(zip("कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसहळ", "kKgGNcCjJYwWqQRtTdDnpPbBmyrlvSzshl"))
_VIRAMA, _NUKTA, _AVAGRAHA, _OM = "्", "़", "ऽ", "ॐ"
_NASALISED = frozenset("ंँ")                       # anusvara, candrabindu
_VISARGAS = frozenset(("ः", chr(0x1CF5), chr(0x1CF6)))      # visarga, jihvamuliya, upadhmaniya
# Vedic accent marks (udatta, anudatta) and the zero-width space, non-joiner and joiner.
_UNSPOKEN = frozenset(map(chr, (0x0951, 0x0952, 0x200B, 0x200C, 0x200D)))
_READABLE = (frozenset(_INDEPENDENT) | frozenset(_SIGNS) | frozenset(_CONSONANTS) | _NASALISED | _VISARGAS
             | {_VIRAMA, _NUKTA, _AVAGRAHA, _OM, " "})
# Letters that end in a vowel: a colon typed after one of them stands for visarga.
_VOWEL_FINAL = "".join((*_INDEPENDENT, *_SIGNS, *_CONSONANTS))
# Vowels as parsed, before the rare ones are rewritten.
_RAW_VOWELS = frozenset("aAiIuUfFxXeEoO")
_LONG = frozenset("AIUFXeEoO")
# Phonemes as parsed that are written with other tokens: the rare vowels, and each aspirated stop.
_WRITTEN_AS = {"F": ("f",), "x": ("l", "f"), "X": ("l", "f"),
               **{aspirated: (plain, "h") for aspirated, plain in zip("KGCJWQTDPB", "kgcjwqtdpb")}}
_CLASS_NASAL = {**dict.fromkeys("kKgGN", "N"), **dict.fromkeys("cCjJY", "Y"), **dict.fromkeys("wWqQR", "R"),
                **dict.fromkeys("tTdDn", "n"), **dict.fromkeys("pPbBm", "m")}

_MARKS_TO_TOKEN = {"।": DANDA, "|": DANDA, ".": DANDA, "॥": DOUBLE_DANDA, ",": ",", ";": ",", "…": ",",
                   "–": ",", "—": ",", "?": "?", "!": "!"}
_QUOTES = dict.fromkeys(map(ord, "'\"`´‘’‚‛“”„‟«»‹›"))
_DIGITS = "0-9०-९"
_VERSE_NUMBER = re.compile(rf"([।॥])\s*[{_DIGITS}]+(?:\s*[/.\-]\s*[{_DIGITS}]+)*\s*(?=[।॥]|$)")
_PIECE = re.compile(r"\s+|([" + re.escape("".join(_MARKS_TO_TOKEN)) + r"])")
# Scripts that are converted to Devanagari before reading: code-point block and scheme name.
_SCRIPTS = ((0x0980, 0x09FF, "BENGALI"), (0x0A00, 0x0A7F, "GURMUKHI"), (0x0A80, 0x0AFF, "GUJARATI"),
            (0x0B00, 0x0B7F, "ORIYA"), (0x0B80, 0x0BFF, "TAMIL"), (0x0C00, 0x0C7F, "TELUGU"),
            (0x0C80, 0x0CFF, "KANNADA"), (0x0D00, 0x0D7F, "MALAYALAM"), (0x11300, 0x1137F, "GRANTHA"))


@dataclass(frozen=True)
class Phonemized:
    symbols: tuple
    ids: tuple
    weight: tuple
    unknown: tuple  # characters outside the Sanskrit inventory, approximated or replaced by <unk>

    def __len__(self):
        return len(self.ids)


def frontend_identity():
    """What decides the tokens: the rules version and the symbol inventory."""
    return {"frontend": "alpa", "frontend_version": FRONTEND_VERSION, "symbols": list(SYMBOLS)}


def frontend_fingerprint():
    return hashlib.sha256(json.dumps(frontend_identity(), sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def to_devanagari(text):
    """Convert text in another Brahmic script to Devanagari. The first letter
    from a supported script decides; Devanagari and unrecognised text pass through."""
    for char in text:
        code = ord(char)
        for low, high, scheme in _SCRIPTS:
            if low <= code <= high:
                try:
                    from indic_transliteration import sanscript
                except ImportError as error:
                    raise RuntimeError("reading scripts other than Devanagari needs the indic-transliteration "
                                       "package: pip install indic-transliteration") from error
                return sanscript.transliterate(text, getattr(sanscript, scheme), sanscript.DEVANAGARI)
    return text


def normalize_text(text):
    """Canonical text before tokenisation: only spoken letters and the
    punctuation marks that become tokens remain."""
    text = unicodedata.normalize("NFC", to_devanagari(text))
    text = re.sub(rf"(?<=[{_VOWEL_FINAL}]):-?", "ः", text)      # colon typed for visarga
    text = text.replace("।।", "॥").replace("||", "॥")
    text = re.sub(r"\([^)]*\)", " ", text)                      # editorial insertions are not recited
    text = _VERSE_NUMBER.sub(r"\1", text)
    text = re.sub(r"\s-+\s", " , ", text).replace("-", "")      # a spaced hyphen pauses, a plain one joins
    text = re.sub(r"[:()]", " , ", text)
    return re.sub(r"\s+", " ", text.translate(_QUOTES)).strip()


def word_phones(word):
    """One written word -> phonemes as written (SLP1, before any pronunciation
    rule) and the characters that are not Sanskrit letters."""
    phones, unknown = [], []
    open_consonant = False      # the last consonant still owes its inherent a
    stray = ""                  # run of characters with no reading, given one <unk>
    for char in word + " ":
        if char in _UNSPOKEN:
            continue
        if char not in _READABLE:
            if open_consonant:
                phones.append("a")
                open_consonant = False
            if not stray:
                phones.append(UNK)
            stray += char
            continue
        if stray:
            unknown.append(stray)
            stray = ""
        if char == _VIRAMA:
            open_consonant = False
        elif char == _NUKTA:
            unknown.append(char)
        elif char in _SIGNS:
            phones.append(_SIGNS[char])
            open_consonant = False
        else:
            if open_consonant:
                phones.append("a")
            open_consonant = char in _CONSONANTS
            if open_consonant:
                phones.append(_CONSONANTS[char])
            elif char in _INDEPENDENT:
                phones.append(_INDEPENDENT[char])
            elif char in _NASALISED:
                phones.append("M")
            elif char in _VISARGAS:
                phones.append("H")
            elif char == _OM:
                phones.extend(("o", "m"))
    return phones, unknown


def _pronounce(pieces):
    """Anusvara rule over words in order. ``pieces`` holds a phoneme list per
    word and a punctuation token (str) per mark; lists are changed in place."""
    for index, phones in enumerate(pieces):
        if isinstance(phones, str):
            continue
        for i, phone in enumerate(phones):
            if phone != "M":
                continue
            if i + 1 < len(phones):
                phones[i] = _CLASS_NASAL.get(phones[i + 1], "M")
            elif index + 1 == len(pieces) or isinstance(pieces[index + 1], str):
                phones[i] = "m"


def _weigh(phones):
    """Weights for one stretch of speech between pauses. A syllable is guru
    when its vowel is long, or is followed by anusvara or visarga, or by two or
    more consonants before the next vowel (counted across word boundaries)."""
    weights = [WEIGHT_NONE] * len(phones)
    vowels = [i for i, phone in enumerate(phones) if phone in _RAW_VOWELS]
    for n, i in enumerate(vowels):
        between = phones[i + 1:vowels[n + 1] if n + 1 < len(vowels) else len(phones)]
        heavy = phones[i] in _LONG or len(between) >= 2 or "M" in between or "H" in between
        weights[i] = GURU if heavy else LAGHU
    return weights


def tokenize(pieces):
    """Build the token sequence from pieces in order: a list of written
    phonemes for a word, a punctuation token (str) for a mark. Pure function."""
    pieces = [list(piece) if not isinstance(piece, str) else piece for piece in pieces]
    _pronounce(pieces)
    symbols, weight = [BOS], [WEIGHT_NONE]
    start = 0
    while start < len(pieces):
        if isinstance(pieces[start], str):
            if symbols[-1] != pieces[start]:    # collapse repeats such as "!!"
                symbols.append(pieces[start])
                weight.append(WEIGHT_NONE)
            start += 1
            continue
        end = start
        while end < len(pieces) and not isinstance(pieces[end], str):
            end += 1
        weights = iter(_weigh([phone for word in pieces[start:end] for phone in word]))
        for word in pieces[start:end]:
            if symbols[-1] in PHONE_SET or symbols[-1] == UNK:
                symbols.append(SP)
                weight.append(WEIGHT_NONE)
            for phone in word:
                level = next(weights)
                mapped = _WRITTEN_AS.get(phone, (phone,))
                for item in mapped:
                    symbols.append(item)
                    weight.append(level if item in VOWEL_SET else WEIGHT_NONE)
        start = end
    symbols.append(EOS)
    weight.append(WEIGHT_NONE)
    if not any(s in PHONE_SET or s == UNK for s in symbols):
        raise ValueError("the text has nothing to pronounce")
    return symbols, weight


def phonemize(text):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("text must not be empty")
    pieces, unknown = [], []
    for piece in _PIECE.split(normalize_text(text)):
        if not piece:
            continue
        if piece in _MARKS_TO_TOKEN:
            pieces.append(_MARKS_TO_TOKEN[piece])
            continue
        phones, odd = word_phones(piece)
        unknown.extend(odd)
        if phones:
            pieces.append(phones)
    symbols, weight = tokenize(pieces)
    return Phonemized(tuple(symbols), tuple(SYMBOL_TO_ID[s] for s in symbols), tuple(weight), tuple(unknown))
