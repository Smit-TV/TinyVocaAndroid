"""Compose Russian Dialogs v2 with the English front end from Tiny Voca."""

import base64
from dataclasses import replace
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
from threading import Lock

from .journal import file_hash
from .text import (BILINGUAL_PHONE_SET, BILINGUAL_SYMBOL_TO_ID, BOS, EOS, SP, UNK, NothingToPronounce, Phonemized,
                   _phonemize_v2, _v2_merge_accents, chunks, normalize_text)


# A full stop right after a Latin word stays with it, so dizione reads "vs.", "etc.", "Mr." and "e.g." as words and
# decides itself whether the stop ends a sentence (28.11: «Plants vs. Zombies» was read «ви эс» with a pause).
_LATIN_WORD = r"[A-Za-z]+[0-9]*(?:['/.-][A-Za-z0-9]+)*\.?"
_ENGLISH_RUN = re.compile(rf"(\^?{_LATIN_WORD}(?:\s+\^?{_LATIN_WORD})*)")
_CYRILLIC = re.compile(r"[а-яё]", re.I)
_RUSSIAN_TEXT = re.compile(r"[а-яё0-9]", re.I)
_SPOKEN = BILINGUAL_PHONE_SET | {UNK}
_LOCK = Lock()


# The wheel carries the g2p weights as base64 text (g2p.npz.b64) instead of a nested .npz archive, which the
# Hugging Face file scanner flagged (PAIT-TCHST-300/301, 29.11). The decoded bytes are the original g2p.npz, so
# the dizione fingerprint the models were trained with is unchanged.
G2P_PACKED = "g2p.npz.b64"


def _packed_g2p(directory, packed, parts):
    from dizione.g2p import Model
    data = base64.b64decode(packed.read_bytes())
    scratch = Path(tempfile.mkdtemp(prefix="tiny-vanya-g2p-"))
    try:
        shutil.copyfile(directory / "g2p.json", scratch / "g2p.json")
        (scratch / "g2p.npz").write_bytes(data)
        model = Model(scratch)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    # dizione.identity() over a directory that holds g2p.npz, recomputed with the decoded file
    parts = {key: value for key, value in parts.items() if key != "fingerprint"}
    parts["built"] = {**parts["built"], "g2p.npz": hashlib.sha256(data).hexdigest()}
    fingerprint = hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()
    return model, {**parts, "fingerprint": fingerprint}


def _portable_identity(parts):
    """dizione.identity() hashes its .py and table files byte for byte, so a checkout with CRLF line endings
    (git on Windows with core.autocrlf) gave another fingerprint and the models refused to load (01.12).
    Recomputed with LF line endings; on LF installs the result is the same as dizione's own."""
    import dizione
    from dizione.tables import DATA
    lf = lambda path: path.read_bytes().replace(b"\r\n", b"\n")
    tables, code = hashlib.sha256(), hashlib.sha256()
    for path in sorted(DATA.glob("*.txt")):
        tables.update(path.name.encode())
        tables.update(lf(path))
    for path in sorted(Path(dizione.__file__).parent.glob("*.py")):
        code.update(path.name.encode())
        code.update(lf(path))
    parts = {key: value for key, value in parts.items() if key != "fingerprint"}
    parts.update(tables=tables.hexdigest(), code=code.hexdigest())
    return {**parts, "fingerprint": hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()}


# Reading fixes from oddadmix/tiny-voca-english (v0.4.13, dizione_fixes/README.md): its engine, morphology and normalize
# in place of dizione's, over these originals (sha256 with LF line endings). The phoneme set is unchanged, so the
# fingerprint stays the installed dizione's, as the models were trained with.
DIZIONE_FIXES = Path(__file__).with_name("dizione_fixes")
_FIXED_OVER = {"engine": "19934b30b8a2ad4f9d0c74df2fb9b74ff3c295d9e41a8d429ada3d99fd9c2a97",
               "morphology": "20dd237575001b85e9740f16d4acd59dbd77cd28f784bf149a6836fc663a3dfb",
               "normalize": "e08cace2700af81ac6b06a5aa7b45b9072cf5b10d2cb4fbd071585e963612a30"}
_FIXED_PACKAGE = "tiny_vanya._dizione"


def _fixed_engine():
    """dizione.engine with the fixed files: a private package whose path puts dizione_fixes before the installed
    dizione, so dizione itself is left as it is for anyone else in the process."""
    import importlib
    import sys
    import types
    import dizione
    base = Path(dizione.__file__).parent
    for name, digest in _FIXED_OVER.items():
        if hashlib.sha256((base / f"{name}.py").read_bytes().replace(b"\r\n", b"\n")).hexdigest() != digest:
            raise RuntimeError(f"the reading fixes are made for dizione 8cd889e4; installed dizione/{name}.py differs")
    if _FIXED_PACKAGE not in sys.modules:
        package = types.ModuleType(_FIXED_PACKAGE)
        package.__path__ = [str(DIZIONE_FIXES), str(base)]
        package.__package__ = _FIXED_PACKAGE
        sys.modules[_FIXED_PACKAGE] = package
    return importlib.import_module(_FIXED_PACKAGE + ".engine")


@lru_cache(maxsize=1)
def _english_backend():
    try:
        import dizione
        Phonemizer = _fixed_engine().Phonemizer
    except ModuleNotFoundError as error:
        if error.name != "dizione":
            raise
        raise RuntimeError("install dizione to use the bilingual front end") from error
    # The built dizione data ships inside tiny_vanya (dizione_data/, tiny-voca revision 5fe06641); DIZIONE_DATA overrides.
    directory = os.environ.get("DIZIONE_DATA") or str(Path(__file__).with_name("dizione_data"))
    engine = Phonemizer(directory, join_phrases=False)
    parts = _portable_identity(dizione.identity(engine.directory))
    if engine.model is None and (packed := engine.directory / G2P_PACKED).exists():
        engine.model, parts = _packed_g2p(engine.directory, packed, parts)
    identity = {"dizione": parts["fingerprint"]}
    if overrides := os.environ.get("DIZIONE_OVERRIDES"):
        identity["overrides_sha256"] = file_hash(Path(overrides))
    return engine, identity


def english_identity():
    with _LOCK:
        return dict(_english_backend()[1])


def _english(text):
    before, marker, after = text.partition("^")
    with _LOCK:
        engine, _ = _english_backend()
        pieces = list(engine.pieces((before + after).replace("^", "")))
        focus = 0
        if marker and before.strip():
            focus = sum(len(words) for punct, words in engine.pieces(before) if not punct)
    symbols, stress, words, unknown = [BOS], [0], [], []
    for punct, piece in pieces:
        if punct:
            if symbols[-1] != piece:
                symbols.append(piece)
                stress.append(0)
            continue
        for word in piece:
            if symbols[-1] in _SPOKEN:
                symbols.append(SP)
                stress.append(0)
            start = len(symbols)
            for phone, level in word:
                if phone not in BILINGUAL_PHONE_SET:
                    unknown.append(phone)
                    phone, level = UNK, 0
                symbols.append(phone)
                stress.append(level)
            if start < len(symbols):
                words.append((start, len(symbols)))
    if not words:
        raise NothingToPronounce("фонемизатор не нашёл произносимых слов")
    return _result(symbols, stress, words, unknown, focus if marker and focus < len(words) else None)


def _result(symbols, stress, words, unknown, focus):
    symbols.append(EOS)
    stress.append(0)
    return Phonemized(tuple(symbols), tuple(BILINGUAL_SYMBOL_TO_ID[s] for s in symbols), tuple(stress),
                      tuple(unknown), tuple(words), focus)


# Latin letters as a Russian speaker names them inside a Russian sentence (user, 27.11: «эй пи ай», «си ай си ди»).
LETTER_NAMES = {"A": "эй", "B": "би", "C": "си", "D": "ди", "E": "и", "F": "эф", "G": "джи", "H": "эйч", "I": "ай",
                "J": "джей", "K": "кей", "L": "эл", "M": "эм", "N": "эн", "O": "оу", "P": "пи", "Q": "кью", "R": "ар",
                "S": "эс", "T": "ти", "U": "ю", "V": "ви", "W": "дабл-ю", "X": "экс", "Y": "уай", "Z": "зед"}
_ACRONYM = re.compile(r"(?<![A-Za-z0-9])[A-Z]{2,6}(?:/[A-Z]{2,6})*(?![A-Za-z0-9])")


_ROMAN = re.compile(r"^M{0,3}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})$")
_ROMAN_VALUE = {"M": 1000, "D": 500, "C": 100, "L": 50, "X": 10, "V": 5, "I": 1}


def _roman(token):
    if not token or not _ROMAN.match(token):
        return None
    total = 0
    for a, b in zip(token, token[1:] + " "):
        value = _ROMAN_VALUE[a]
        total += -value if b != " " and _ROMAN_VALUE[b] > value else value
    return total


_CAPS_WORDS = None


def _caps_words():
    """All-caps tokens of 4-6 letters read as English words at synthesis (ATLAS, UNIX): caps_words.json from
    artifacts/acronyms/build.py (single-stress words of the dizione lexicon)."""
    global _CAPS_WORDS
    if _CAPS_WORDS is None:
        _CAPS_WORDS = frozenset(json.loads(Path(__file__).with_name("caps_words.json").read_text(encoding="utf-8")))
    return _CAPS_WORDS


def russian_letter_names(text, words=False):
    """In a sentence with Cyrillic, a Roman numeral becomes digits (XIX → 19) and an all-caps Latin acronym (API,
    CI/CD, USB) becomes its Russian letter names (эй пи ай, си ай си ди, ю эс би); a sentence without Cyrillic is
    left alone, so English text keeps English letter names. The teacher prompt, the annotation and synthesis all read it this way.
    With ``words`` (synthesis, 29.11) a 4-6 letter token the English lexicon reads as a word stays a word (FCS ATLAS)."""
    if not _CYRILLIC.search(text):
        return text
    # A Roman numeral (XIX век, Пьер II) is a number in Russian; eSpeak then reads its digits as a word.
    # Only I, V, X, L: centuries and regnal numbers use them, while CD, CI, MD and the like are acronyms.
    text = re.sub(r"(?<![A-Za-z0-9/])[IVXL]+(?![A-Za-z0-9/])", lambda m: str(_roman(m[0])) if _roman(m[0]) else m[0], text)
    caps = _caps_words() if words else ()

    def spell(m):
        if len(m[0]) >= 4 and m[0].lower() in caps:
            return m[0].lower()
        return " ".join(LETTER_NAMES[ch] for ch in m[0] if ch != "/")
    return _ACRONYM.sub(spell, text)


# A one-letter preposition right before an English word ends its Russian piece, and eSpeak alone would read it as
# a letter name («в Windows» → «вэ»); it is the bare consonant of the following word.
_CLITICS = {"в": ("v",), "к": ("k",), "с": ("s",)}


def _clitic_before_english(part, result):
    words = re.findall(r"[а-яё]+", part.lower())
    if not words or words[-1] not in _CLITICS or not part.rstrip().lower().endswith(words[-1]) or not result.words:
        return result
    start, end = result.words[-1]
    symbols = result.symbols[:start] + _CLITICS[words[-1]] + result.symbols[end:]
    stress = result.stress[:start] + (0,) + result.stress[end:]
    spans = result.words[:-1] + ((start, start + 1),)
    return Phonemized(symbols, tuple(BILINGUAL_SYMBOL_TO_ID[x] for x in symbols), stress, result.unknown, spans, result.focus)


def phonemize_bilingual(text, accent_text, pronunciations):
    text = russian_letter_names(re.sub(r"\^\s+", "^", text), words=accent_text is None)
    if accent_text is not None:
        accent_text = russian_letter_names(accent_text)
    if not _ENGLISH_RUN.search(text):
        return _phonemize_v2(text, accent_text, pronunciations)
    marked = normalize_text(text)
    if accent_text is not None:
        marked = _v2_merge_accents(marked, normalize_text(accent_text)).replace("^", "")
    else:
        marked = re.sub(r"\^\s+", "^", marked)
    if not _CYRILLIC.search(marked):
        return _english(marked)

    symbols, stress, words, unknown, focus = [BOS], [0], [], [], None
    parts = _ENGLISH_RUN.split(marked)
    for index, part in enumerate(parts):
        if index % 2:
            result = _english(part)
            # "Apple Inc. и ...": an abbreviation's stop is no sentence end when the sentence goes on in small letters.
            if (part.endswith(".") and result.symbols[-2] == "." and index + 1 < len(parts)
                    and re.match(r"\s*[а-яёa-z0-9]", parts[index + 1])):
                result = replace(result, symbols=result.symbols[:-2] + result.symbols[-1:], stress=result.stress[:-2] + result.stress[-1:],
                                 ids=result.ids[:-2] + result.ids[-1:])
        elif _RUSSIAN_TEXT.search(part):
            result = _phonemize_v2(part, part if accent_text is not None else None, pronunciations)
            result = _clitic_before_english(part, result)
        else:
            for punct, symbol in chunks(part):
                if punct and symbols[-1] != symbol:
                    symbols.append(symbol)
                    stress.append(0)
            continue
        if symbols[-1] in _SPOKEN and result.symbols[1] in _SPOKEN:
            symbols.append(SP)
            stress.append(0)
        shift = len(symbols) - 1  # Each part carries its own BOS and EOS.
        symbols.extend(result.symbols[1:-1])
        stress.extend(result.stress[1:-1])
        unknown.extend(result.unknown)
        if focus is None and result.focus is not None:
            focus = len(words) + result.focus
        words.extend((start + shift, end + shift) for start, end in result.words)
    return _result(symbols, stress, words, unknown, focus)
