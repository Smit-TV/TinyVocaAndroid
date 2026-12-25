"""Offline NST dictionary first, then explicit fallbacks, for Danish v4.

The compiled CC0 resource is shipped inside the Python package and verified
before use. Missing/modified data is an error, never a silent switch back to
v2. The resource stores a deterministic canonical variant, not contextual POS
disambiguation. ``words_with_trace`` exposes the selected source and ambiguity.

Version 4 changes only what happens to words NST lacks (v3 sent every unknown
span to eSpeak's Danish voice, which has no stød and reads English words as
Danish). In order:

1. ``enog…`` numerals are derived from NST's ``toog…`` entries (NST has every
   ``toog…`` form and no ``enog…`` one), ``"to:?`` -> ``"e:n``.
2. English: a text piece that lingua (Apache-2.0) finds English goes to eSpeak's
   English voice as a whole; so does an unknown span that is English on its own.
   The thresholds are part of the profile identity (``LANGUAGE_POLICY``).
3. Danish words: the NST-trained G2P (``danish_g2p``), which keeps NST tokens and
   stød. All-capital words of up to five letters are initialisms and stay with
   eSpeak, which spells them.
4. Anything else (digits, other symbols) goes to eSpeak's Danish voice as before.

``replace_symbols`` reads ``&``, ``§``, ``=`` and ``+`` as words before chunking.
"""

from functools import lru_cache
import gzip
import hashlib
from importlib import resources
import json
import re
import unicodedata

from .danish_nst_data import LEXICON_METADATA
from .danish_nst_inventory import CONVERTER_VERSION, LEXICON_SCHEMA, SELECTION_POLICY, parse_sampa

LINGUA_VERSION = "2.1.1"
LANGUAGE_POLICY = (f"lingua-language-detector=={LINGUA_VERSION}:da|en;piece>=3words@0.90;"
                   "text@0.95+(piece<=2words|piece@0.50);unknown-span-1word@0.93;unknown-span-2+words@0.85;"
                   "espeak-en:iə=i+ə,ʊə=ʊ+ə,r=ɹ-v1")
DERIVED_POLICY = 'enog-from-toog:"to:?->"e:n-v1'
SYMBOL_POLICY = "da-symbols-v1:&=og,§=paragraf,==lig med,+=plus"
ENGLISH_VOICE = "en"
# eSpeak's English voice uses three phones outside the Danish inventory. Only English pieces and
# spans are respelled with inventory phones (no new token IDs); Danish ``canonical`` stays strict.
ENGLISH_PHONES = {"iə": ("i", "ə"), "ʊə": ("ʊ", "ə"), "r": ("ɹ",)}
_SYMBOLS = {"&": " og ", "§": " paragraf ", "=": " lig med ", "+": " plus "}
_TOOG_PREFIX, _ENOG_PREFIX = '"to:?', '"e:n'


@lru_cache(maxsize=1)
def _lexicon():
    path = resources.files("tiny_voca").joinpath("resources", LEXICON_METADATA["resource"])
    try:
        raw = path.read_bytes()
    except FileNotFoundError as error:
        raise RuntimeError("Danish v3 requires the packaged NST dictionary; reinstall the complete package") from error
    if hashlib.sha256(raw).hexdigest() != LEXICON_METADATA["sha256"]:
        raise RuntimeError("Packaged NST dictionary SHA-256 differs from the Danish frontend identity")
    decoded = gzip.decompress(raw)
    if hashlib.sha256(decoded).hexdigest() != LEXICON_METADATA["content_sha256"]:
        raise RuntimeError("NST dictionary content SHA-256 differs")
    payload = json.loads(decoded)
    if (payload["schema_version"] != LEXICON_SCHEMA or payload["converter_version"] != CONVERTER_VERSION
            or payload["selection_policy"] != SELECTION_POLICY or payload["source"] != LEXICON_METADATA["source"]):
        raise RuntimeError("NST dictionary schema/source differs from the converter")
    entries = payload["entries"]
    if len(entries) != LEXICON_METADATA["entries"]:
        raise RuntimeError("NST dictionary entry count differs")
    folded, folded_variants = {}, {}
    # Preserve an exact case match. For a missing exact form, prefer an actual
    # lowercase spelling, then Unicode sort order. This is deterministic, not
    # a claim to infer a name/common-noun distinction at sentence boundaries.
    for key in sorted(entries, key=lambda k: (k != k.casefold(), k)):
        folded_key = key.casefold()
        if folded_key in folded:
            folded_variants.setdefault(folded_key, [folded[folded_key]]).append(key)
        else:
            folded[folded_key] = key
    return entries, folded, folded_variants, max(len(key.split()) for key in entries)


def _lookup_nst(key):
    entries, folded, folded_variants, _ = _lexicon()
    matched, mode = key, "exact"
    if matched not in entries:
        matched, mode = folded.get(key.casefold()), "casefold"
    if matched is None:
        return None
    sampa, record_id, variants, field, pos, source_set, language, alternatives = entries[matched]
    return {"orthography": matched, "sampa": sampa, "source_id": record_id,
            "variant_count": variants, "source_field": field, "pos": pos,
            "source_set": source_set, "source_language": language, "match": mode,
            "alternative_sampa": alternatives, "casefold_alternatives":
                folded_variants.get(key.casefold(), []) if mode == "casefold" else []}


def _derived(key):
    """``enog…`` numerals (21, 31, …, 91 and their ordinals) from NST's ``toog…``."""
    if " " in key or not key.casefold().startswith("enog"):
        return None
    base = _lookup_nst("toog" + key[4:])
    if base is None or not base["sampa"].startswith(_TOOG_PREFIX):
        return None
    return {**base, "orthography": key, "sampa": _ENOG_PREFIX + base["sampa"][len(_TOOG_PREFIX):],
            "source_id": "derived:" + base["source_id"], "variant_count": 1, "match": "derived",
            "derived_from": base["orthography"], "alternative_sampa": [], "casefold_alternatives": []}


def lookup(phrase):
    """Selected dictionary record (NST, or derived from NST) or None. Does not invoke eSpeak."""
    key = " ".join(unicodedata.normalize("NFKC", phrase).split())
    return _lookup_nst(key) or _derived(key)


@lru_cache(maxsize=32768)
def _parsed(sampa):
    return tuple(tuple(word) for word in parse_sampa(sampa))


def replace_symbols(text):
    for symbol, words in _SYMBOLS.items():
        text = text.replace(symbol, words)
    return re.sub(r"\s+", " ", text).strip()


@lru_cache(maxsize=1)
def _detector():
    from importlib.metadata import version
    if version("lingua-language-detector") != LINGUA_VERSION:
        raise RuntimeError(f"Danish v4 requires lingua-language-detector=={LINGUA_VERSION}")
    from lingua import Language, LanguageDetectorBuilder
    return LanguageDetectorBuilder.from_languages(Language.DANISH, Language.ENGLISH).build(), Language.ENGLISH


@lru_cache(maxsize=65536)
def english_confidence(text):
    detector, english = _detector()
    return detector.compute_language_confidence(text, english)


def english_pieces(text, pieces):
    """For each text piece (between punctuation marks): is it English as a whole?

    A piece of three or more words decides by itself. Inside a text that is English as a whole,
    a short piece ("…, man.") follows the text, because one or two words are too few to judge.
    """
    whole = english_confidence(text) if pieces else 0.0
    flags = []
    for piece in pieces:
        confidence, size = english_confidence(piece), len(piece.split())
        flags.append((size >= 3 and confidence >= 0.90) or (whole >= 0.95 and (size <= 2 or confidence >= 0.50)))
    return flags


def _english_span(phrase):
    return english_confidence(phrase) >= (0.93 if len(phrase.split()) == 1 else 0.85)


def _english(text, fallback):
    return [[(item, level if index == 0 else 0) for phone, level in word
             for index, item in enumerate(ENGLISH_PHONES.get(phone, (phone,)))] for word in fallback(text, ENGLISH_VOICE)]


def _initialism(word):
    letters = [c for c in word if c.isalpha()]
    return 0 < len(letters) <= 5 and all(c.isupper() for c in letters)


def _unknown_span(phrase, fallback):
    """Words NST lacks -> (words, trace rows), sources in the order of the module docstring."""
    if _english_span(phrase):
        return _english(phrase, fallback), [{"source": "espeak-en", "text": phrase, "word_count": len(phrase.split()),
                                                  "reason": "english-span", "stød_verified": False}]
    from .danish_g2p import predict
    words, trace, pending = [], [], []

    def flush():
        if pending:
            text = " ".join(pending)
            words.extend(fallback(text, "da"))
            trace.append({"source": "espeak-fallback", "text": text, "word_count": len(pending),
                          "reason": "not-in-compiled-nst", "stød_verified": False})
            pending.clear()

    for word in phrase.split():
        units = None if _initialism(word) else predict(word)
        if units is None:
            pending.append(word)
            continue
        flush()
        words.append(units)
        trace.append({"source": "g2p", "text": word, "word_count": 1, "reason": "not-in-compiled-nst"})
    flush()
    return words, trace


def _espeak(text, voice):
    from .text import espeak_words
    return espeak_words(text, voice)


def words_with_trace(piece, fallback=None, english=None):
    """Return parsed word units plus a source trace for each matched span.

    Multiword NST entries use longest matching spans. Unknown contiguous spans
    are resolved by ``_unknown_span``. ``english`` is the piece-level language
    decision (``english_pieces``); None decides from the piece alone.
    ``fallback(text, voice)`` replaces eSpeak in offline audits.
    """
    fallback = fallback or _espeak
    if english is None:
        english = english_pieces(piece, [piece])[0]
    parts = piece.split()
    if english:
        return _english(piece, fallback), [{"source": "espeak-en", "text": piece, "word_count": len(parts),
                                                 "reason": "english-piece", "stød_verified": False}]
    _, _, _, maximum = _lexicon()

    def match_at(start):
        for end in range(min(len(parts), start + maximum), start, -1):
            phrase = " ".join(parts[start:end])
            match = lookup(phrase)
            if match is not None:
                return end, phrase, match
        return None

    words, trace, index = [], [], 0
    while index < len(parts):
        match = match_at(index)
        if match is not None:
            end, phrase, record = match
            words.extend(_parsed(record["sampa"]))
            trace.append({"source": "nst" if record["match"] != "derived" else "nst-derived",
                          "text": phrase, "word_count": end - index, **record})
            index = end
        else:
            end = index + 1
            while end < len(parts) and match_at(end) is None:
                end += 1
            converted, rows = _unknown_span(" ".join(parts[index:end]), fallback)
            words.extend(converted)
            trace.extend(rows)
            index = end
    return words, trace


def words(piece):
    return words_with_trace(piece)[0]


def pieces_with_trace(normalized, fallback=None):
    """Normalized text -> (``(is_punctuation, value)`` pieces for ``text.tokenize``, trace)."""
    from .languages import DANISH
    from .text import chunks
    parts = list(chunks(normalized, DANISH))
    english = iter(english_pieces(normalized, [piece for punctuation, piece in parts if not punctuation]))
    pieces, trace = [], []
    for punctuation, piece in parts:
        if punctuation:
            pieces.append((True, piece))
        else:
            converted, sources = words_with_trace(piece, fallback, next(english))
            pieces.append((False, converted))
            trace.extend(sources)
    return pieces, trace


def explain(text, fallback=None):
    """Whole-text diagnostic using exactly the same normalizer/tokenizer.

    Returns the chosen NST IDs, alternatives, fallback spans and final model
    input. This is source provenance, not a judgement of the rendered audio.
    ``fallback`` is an optional ``(text, voice)`` eSpeak-compatible callable for offline audits.
    """
    from .languages import DANISH
    from .text import normalize_text, tokenize
    normalized = normalize_text(text, DANISH)
    pieces, trace = pieces_with_trace(normalized, fallback)
    phones = tokenize(pieces, DANISH)
    count = lambda *sources: sum(row["word_count"] for row in trace if row["source"] in sources)
    return {"text": text, "normalized_text": normalized, "profile_digest": DANISH.digest,
            "symbols": list(phones.symbols), "ids": list(phones.ids), "stress": list(phones.stress),
            "unknown": list(phones.unknown), "token_count": len(phones.ids), "sources": trace,
            "nst_words": count("nst", "nst-derived"), "derived_words": count("nst-derived"),
            "g2p_words": count("g2p"), "english_words": count("espeak-en"),
            "fallback_words": count("espeak-fallback"),
            "ambiguous_spans": sum(row.get("variant_count", 0) > 1 or bool(row.get("casefold_alternatives"))
                                   for row in trace)}
