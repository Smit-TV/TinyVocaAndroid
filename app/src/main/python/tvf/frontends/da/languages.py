"""Language profiles: everything that gives a token id its meaning.

A profile fixes the ordered symbol inventory, the phonetic classes the model
and the annotation layer derive masks from, and the rules that turn eSpeak NG
output into inventory phones. Consumers receive a profile explicitly (normally
``Config.profile``); nothing here is mutable process state, so English and
Italian models can be loaded in one process in either order without sharing
masks or token meanings.

English (``en``) is the legacy contract of format-4 artifacts. Its symbol order,
fallback table and front-end fingerprint are unchanged, and an artifact without
language metadata is English.

Italian (``it``, profile version 1) uses eSpeak NG's ``it`` voice. Its rules:

* No English fallback table. A phone outside the inventory becomes ``<unk>``
  and is reported; annotation rejects such clips instead of anglicising them.
* Consonant length is phonemic and is represented by ONE long token ``Cː``
  (``palla`` = p a lː a). eSpeak 1.51 writes a geminate in three ways — two
  separate phones (``l_l``), a doubled symbol (``ss``) or a length mark
  (``kː``, ``tsː``); all three become the same long token. The aligner
  labels a long consonant with its short label (``ALIGNER_LABELS``): the
  recogniser marks phone onsets, and the long token owns the frames up to the
  next onset, so the closure/hold lands inside it.
* Vowel length is not phonemic in Italian (eSpeak lengthens some stressed
  vowels) and is dropped; ``ɪ``/``ʊ`` (eSpeak's reduced final vowels) are
  written ``i``/``u``. Open/closed e and o (``ɛ``/``e``, ``ɔ``/``o``) stay
  distinct, as eSpeak chooses them.
* Lexical stress stays a parallel feature (0/1/2), never a token.
"""

from dataclasses import dataclass, field
from functools import cached_property
import hashlib
import json
from types import MappingProxyType

PAD, BOS, EOS, SP, UNK = "<pad>", "<bos>", "<eos>", "<sp>", "<unk>"
SPECIALS = (PAD, BOS, EOS, SP, UNK)
PUNCTUATION = (",", ".", "?", "!", ";", ":", '"', "'", "(", ")", "—", "…")
LENGTH = "ː"


@dataclass(frozen=True, eq=False)
class LanguageProfile:
    language: str
    locale: str
    version: int
    espeak_voice: str
    consonants: tuple
    vowels: tuple
    voiceless: frozenset
    fricatives: frozenset          # voiceless fricatives: used by the label-free timing probe
    abbreviations: frozenset
    fallback: MappingProxyType = field(default_factory=lambda: MappingProxyType({}))
    canonical_map: MappingProxyType = field(default_factory=lambda: MappingProxyType({}))
    expansions: MappingProxyType = field(default_factory=lambda: MappingProxyType({}))   # "abbreviation." -> words
    geminates: bool = False
    drop_vowel_length: bool = False
    aligner_labels: MappingProxyType = field(default_factory=lambda: MappingProxyType({}))
    default_asr_language: str = "en"
    closure_consonants: frozenset = frozenset()   # stops/affricates whose silent closure precedes the release
    normalizer: str | None = None
    ordered_phones: tuple = ()   # optional append-only order across phonetic classes
    pronunciation: MappingProxyType = field(default_factory=lambda: MappingProxyType({}))

    @cached_property
    def phones(self):
        return self.ordered_phones or (self.consonants + self.vowels)

    @cached_property
    def symbols(self):
        return SPECIALS + PUNCTUATION + self.phones

    @cached_property
    def symbol_to_id(self):
        return MappingProxyType({symbol: index for index, symbol in enumerate(self.symbols)})

    @cached_property
    def phone_set(self):
        return frozenset(self.phones)

    @cached_property
    def phone_ids(self):
        """Tokens that must be realised as audio (phones and ``<unk>``)."""
        return frozenset(self.symbol_to_id[p] for p in self.phones) | {self.symbol_to_id[UNK]}

    @cached_property
    def vowel_set(self):
        return frozenset(self.vowels)

    @cached_property
    def vowel_ids(self):
        return frozenset(self.symbol_to_id[v] for v in self.vowels)

    def aligner_label(self, symbol):
        """Recogniser label a token is aligned with (itself unless mapped)."""
        return self.aligner_labels.get(symbol, symbol)

    def identity(self):
        """Everything that decides token meanings. Not used for English, whose
        identity is the legacy front-end identity (see ``text.frontend_identity``)."""
        value = {"language": self.language, "locale": self.locale, "profile_version": self.version, "phonemizer": "espeak",
                "voice": self.espeak_voice, "separator": "_", "symbols": list(self.symbols),
                "geminates": "long-token" if self.geminates else None, "drop_vowel_length": self.drop_vowel_length,
                "canonical": {key: list(value) for key, value in sorted(self.canonical_map.items())},
                "fallback": {key: list(value) for key, value in sorted(self.fallback.items())},
                "aligner_labels": dict(sorted(self.aligner_labels.items())),
                "abbreviations": sorted(self.abbreviations), "expansions": dict(sorted(self.expansions.items()))}
        if self.normalizer is not None:
            value["normalizer"] = self.normalizer
        if self.pronunciation:
            value["phonemizer"] = self.pronunciation.get("phonemizer", "nst-lexicon+espeak-fallback")
            value["pronunciation"] = dict(self.pronunciation)
            value["phonetic_classes"] = {
                "vowels": sorted(self.vowel_set), "voiceless": sorted(self.voiceless),
                "fricatives": sorted(self.fricatives), "closure_consonants": sorted(self.closure_consonants),
            }
        return value

    @cached_property
    def digest(self):
        return hashlib.sha256(json.dumps(self.identity(), sort_keys=True, ensure_ascii=False).encode()).hexdigest()


# --- English: the legacy format-4 contract. Append-only; order is load-bearing. ---
_EN_CONSONANTS = ("p", "b", "t", "d", "k", "ɡ", "f", "v", "θ", "ð", "s", "z", "ʃ", "ʒ", "h",
                  "m", "n", "ŋ", "l", "ɹ", "j", "w", "tʃ", "dʒ", "ɾ", "ʔ")
_EN_VOWELS = ("ə", "ɐ", "ɚ", "ᵻ", "ɪ", "i", "iː", "ɛ", "æ", "ʌ", "ɑː", "ɔ", "ɔː", "ʊ", "uː", "ɜː",
              "eɪ", "aɪ", "ɔɪ", "oʊ", "aʊ", "iə", "oː",
              "ɑːɹ", "ɔːɹ", "oːɹ", "ɪɹ", "ɛɹ", "ʊɹ", "aɪɚ", "aɪə", "əl", "n̩")
_EN_FALLBACK = {
    "r": ("ɹ",), "ɻ": ("ɹ",), "ʁ": ("ɹ",), "x": ("k",), "ç": ("h",), "ɬ": ("l",), "ɫ": ("l",), "ɲ": ("n", "j"),
    "ts": ("t", "s"), "dz": ("d", "z"), "β": ("v",), "ɣ": ("ɡ",), "ʎ": ("l", "j"),
    "a": ("æ",), "aː": ("ɑː",), "ɑ": ("ɑː",), "ɒ": ("ɑː",), "ɑ̃": ("ɑː",), "ɔ̃": ("ɔː",), "ɛ̃": ("æ",),
    "e": ("eɪ",), "eː": ("eɪ",), "o": ("oʊ",), "u": ("uː",), "y": ("uː",), "yː": ("uː",),
    "ø": ("ɜː",), "øː": ("ɜː",), "œ": ("ɜː",), "ɜ": ("ɜː",), "ɛː": ("ɛ",), "ɪː": ("ɪ",),
    "əʊ": ("oʊ",), "eə": ("ɛɹ",), "ɪə": ("iə",), "ʊə": ("ʊɹ",), "aʊɚ": ("aʊ", "ɚ"), "l̩": ("əl",), "m̩": ("ə", "m"),
}

ENGLISH = LanguageProfile(
    language="en", locale="en-US", version=3, espeak_voice="en-us",
    consonants=_EN_CONSONANTS, vowels=_EN_VOWELS,
    voiceless=frozenset(("p", "t", "k", "f", "θ", "s", "ʃ", "h", "tʃ", "ʔ")),
    fricatives=frozenset(("f", "θ", "s", "ʃ")),
    abbreviations=frozenset({"mr", "mrs", "ms", "dr", "prof", "st", "jr", "sr", "vs", "etc"}),
    fallback=MappingProxyType(_EN_FALLBACK))


# --- Italian, profile version 1 (eSpeak NG 1.51 ``it``). ---
_IT_SHORT = ("p", "b", "t", "d", "k", "ɡ", "f", "v", "s", "z", "ʃ", "ts", "dz", "tʃ", "dʒ",
             "m", "n", "ɲ", "ŋ", "l", "ʎ", "r", "j", "w")
# Long consonants that occur in Italian spelling (doubling) or are inherently long between vowels (ɲ ʎ ʃ ts dz).
# eSpeak 1.51 writes intervocalic ʃ and ʎ short, so they have no long token.
_IT_LONG = tuple(c + LENGTH for c in ("p", "b", "t", "d", "k", "ɡ", "f", "v", "s", "ts", "dz", "tʃ", "dʒ",
                                      "m", "n", "ɲ", "l", "r"))
_IT_VOWELS = ("a", "e", "ɛ", "i", "o", "ɔ", "u")
# eSpeak symbols with a fixed Italian reading (not a fallback: these are the same sound).
# eSpeak writes Italian vowel+i / vowel+u sequences ("dei", "mai", "causa") with
# English-style diphthong symbols; in Italian they are two segments.
_IT_CANONICAL = {"ɪ": ("i",), "ʊ": ("u",), "ss": ("sː",), "ɾ": ("r",), "g": ("ɡ",), "ɑ": ("a",),
                 "eɪ": ("e", "i"), "ɛɪ": ("ɛ", "i"), "aɪ": ("a", "i"), "oɪ": ("o", "i"), "ɔɪ": ("ɔ", "i"), "uɪ": ("u", "i"),
                 "aʊ": ("a", "u"), "eʊ": ("e", "u"), "ɛʊ": ("ɛ", "u")}

# Token -> label of the annotation recogniser (facebook/wav2vec2-lv-60-espeak-cv-ft,
# revision ae45363b). The recogniser has no plain "dz"; it has "dzː". A long
# consonant is aligned with its short label (one onset; the token owns the hold).
_IT_ALIGNER_LABELS = {**{c: c[:-1] for c in _IT_LONG}, "dz": "dzː", "dzː": "dzː"}

ITALIAN = LanguageProfile(
    language="it", locale="it-IT", version=1, espeak_voice="it",
    consonants=_IT_SHORT + _IT_LONG, vowels=_IT_VOWELS,
    voiceless=frozenset(("p", "t", "k", "f", "s", "ʃ", "ts", "tʃ", "pː", "tː", "kː", "fː", "sː", "tsː", "tʃː")),
    fricatives=frozenset(("f", "s", "ʃ", "fː", "sː")),
    abbreviations=frozenset(("sig", "sigg", "dott", "dr", "prof", "ing", "avv", "geom", "arch", "ecc", "pag", "cap", "art",
                             "vol", "nr", "tel")),
    expansions=MappingProxyType({"sig": "signor", "sigg": "signori", "dott": "dottor", "dr": "dottor", "prof": "professor",
                                 "ing": "ingegner", "avv": "avvocato", "geom": "geometra", "arch": "architetto",
                                 "ecc": "eccetera", "pag": "pagina", "cap": "capitolo", "art": "articolo", "vol": "volume",
                                 "nr": "numero", "tel": "telefono"}),
    canonical_map=MappingProxyType(_IT_CANONICAL),
    geminates=True, drop_vowel_length=True,
    aligner_labels=MappingProxyType(_IT_ALIGNER_LABELS),
    default_asr_language="it",
    closure_consonants=frozenset(c for c in _IT_SHORT + _IT_LONG
                                 if c.rstrip(LENGTH) in ("p", "b", "t", "d", "k", "ɡ", "ts", "dz", "tʃ", "dʒ")))

# --- Danish baseline, profile version 2 (eSpeak NG 1.52.0 ``da``). ---
# Inventory observed from the Danish dictionary's 10,890 lexical entries and
# the supplied operational probes. Loan-word phones are explicit inventory
# entries, never an English fallback. New out-of-inventory phones are reported
# as unknown and must be rejected before annotation/inference.
# Version 2 adds exactly nine phone types observed in the complete 9,697-row
# CoRal ``mic`` transcript scan: j-, d-, ɟ, ɲ, β, n̩, ʔeː, aɪː and ɛ̃.
# They occur in Danish words and Latin-script loan words/names; the five rows
# requiring other phone types contain Arabic/Malayalam text and stay unknown.
# This is a token-coverage improvement, not a pronunciation-quality claim.
# Re-annotate/retrain for this profile; version-1 checkpoints must not be relabelled.
#
# CAUTION: eSpeak's ph_danish defines ?i, ?e, ?u, etc. as SHORT vowels, but
# --ipa emits them as ʔi, ʔe, ʔu, etc. They are retained as separate vowel
# tokens. They must NOT be advertised as reliable stød labels. Its ε is the
# short counterpart of ɛ. Some Danish stød pairs already collide in eSpeak
# (hun/hund, bønder/bønner); this baseline does not recover lost information.
# Raw doubled-vowel spellings aa/ɑɑ/ɒɒ are the eSpeak long-vowel output and
# are canonically spelled aː/ɑː/ɒː here, remaining distinct from short vowels.
_DA_CONSONANTS = ("p", "b", "t", "d", "k", "ɡ", "f", "v", "ʋ", "ð", "s", "z", "ʃ", "ʒ", "h",
                  "m", "n", "ŋ", "l", "ʁ", "ɐ̯", "ɾ", "ɹ", "j", "w", "tʃ", "dʒ", "ʔ", "s-", "t-", "p-", "x", "θ",
                  "j-", "d-", "ɟ", "ɲ", "β")
_DA_VOWELS = ("a", "aː", "?a", "ɑ", "ɑː", "?ɑ", "ɒ", "ɒː", "ə", "ɐ", "e", "eː", "ʔe",
              "ɛ", "ɛː", "ε", "i", "iː", "ʔi", "ɪ", "o", "oː", "ʔo", "ɔ", "ɔː", "u", "uː", "ʔu", "ʊ",
              "y", "yː", "ʔy", "ø", "øː", "œ", "œː", "ʔœ", "ʔœː", "ʌ", "ʌː", "ʔʌ", "ɜ", "ɜː",
              "aɪ", "eɪ", "ɔɪ", "aʊ", "əʊ", "eə", "aɪə", "əl", "ɑ̃", "ɔ̃", "n̩", "ʔeː", "aɪː", "ɛ̃")
_DA_CANONICAL = {"aa": ("aː",), "ɑɑ": ("ɑː",), "ɒɒ": ("ɒː",), "ɔɔ": ("ɔː",)}
# Annotation proxies only. These labels are present in the pinned wav2vec2
# recognizer, but its timing has not been calibrated on Danish. Keep the
# distinct TTS tokens even when two tokens share one recognizer label.
_DA_ALIGNER_LABELS = {"?a": "a", "?ɑ": "ɑ", "ε": "ɛ", "ɐ̯": "ɐ", "ɒː": "ɒ", "ʌː": "ʌ",
                      "s-": "s", "t-": "t", "p-": "p", "ʔœː": "œː",
                      "j-": "j", "d-": "d", "ʔeː": "eː", "aɪː": "aɪ",
                      **{"ʔ" + v: v for v in ("i", "e", "u", "o", "y", "œ", "ʌ")}}

# Version 3 appends the lossless NST SAMPA namespace. All 112 v2 symbol IDs stay
# in place; the new namespace is intentionally distinct from eSpeak categories.
# A stød-bearing segment is one timed token, never a synthetic pause/stop token.
from . import danish_nst_inventory as _nst
from .danish_nst_data import LEXICON_METADATA as _NST_METADATA
from .danish_numbers import NORMALIZER_VERSION as _DA_NORMALIZER
from .danish_g2p_data import G2P_METADATA as _G2P_METADATA
from .danish_lexicon import DERIVED_POLICY as _DERIVED, LANGUAGE_POLICY as _LANGUAGE, SYMBOL_POLICY as _SYMBOLS

# Version 4 (same 220 symbols and IDs as version 3): NST-trained G2P for unknown Danish words,
# English pieces/spans to eSpeak's English voice, derived enog… numerals, more abbreviations and
# symbol words (see ``danish_lexicon``). New annotations; v3 checkpoints are branched with
# ``--init-from --new-data``, never resumed.
_DA_EXPANSIONS = {"nr": "nummer", "kl": "klokken", "ca": "cirka", "dr": "doktor",
                  "prof": "professor", "min": "minutter", "sek": "sekunder",
                  "bl.a": "blandt andet", "f.eks": "for eksempel", "pga": "på grund af",
                  "osv": "og så videre", "m.v": "med videre", "mv": "med videre", "m.m": "med mere",
                  "mht": "med hensyn til", "evt": "eventuelt", "inkl": "inklusive", "ekskl": "eksklusive",
                  "jf": "jævnfør", "vha": "ved hjælp af", "ifm": "i forbindelse med", "iflg": "ifølge",
                  "dvs": "det vil sige", "hhv": "henholdsvis", "ift": "i forhold til", "vedr": "vedrørende",
                  "tlf": "telefon", "o.l": "og lignende", "kr": "kroner", "mio": "millioner", "mia": "milliarder"}

DANISH = LanguageProfile(
    language="da", locale="da-DK", version=4, espeak_voice="da",
    consonants=_DA_CONSONANTS + _nst.CONSONANTS, vowels=_DA_VOWELS + _nst.VOWELS,
    ordered_phones=_DA_CONSONANTS + _DA_VOWELS + _nst.PHONES,
    voiceless=frozenset(("p", "t", "k", "f", "s", "ʃ", "h", "tʃ", "ʔ", "s-", "t-", "p-", "x", "θ")) | _nst.VOICELESS,
    fricatives=frozenset(("f", "s", "ʃ", "s-", "x", "θ")) | _nst.FRICATIVES,
    abbreviations=frozenset(("nr", "kl", "ca", "dr", "prof", "min", "sek")),
    expansions=MappingProxyType(_DA_EXPANSIONS),
    canonical_map=MappingProxyType(_DA_CANONICAL),
    aligner_labels=MappingProxyType({**_DA_ALIGNER_LABELS, **_nst.ALIGNER_LABELS}),
    default_asr_language="da",
    normalizer=_DA_NORMALIZER,
    pronunciation=MappingProxyType({**_NST_METADATA,
        "stød": "previous-segment-composite-v1", "stress": "first-vowel-of-syllable-v1",
        "sentence_prominence": "ignored-no-model-channel",
        "fallback": "v4:derived-enog>english-espeak-ng-1.52.0-en>nst-g2p>espeak-ng-1.52.0-da-unknown-span",
        "lookup": "longest-multiword-exact-then-casefold-v1", "derived": _DERIVED, "language_detection": _LANGUAGE,
        "symbols": _SYMBOLS, "g2p": dict(_G2P_METADATA), "phonemizer": "nst-lexicon+nst-g2p+espeak-en+espeak-fallback"}))

PROFILES = MappingProxyType({"en": ENGLISH, "it": ITALIAN, "da": DANISH})


def profile_for(language):
    try:
        return PROFILES[language]
    except KeyError:
        raise ValueError(f"unknown language {language!r}; available: {sorted(PROFILES)}") from None
