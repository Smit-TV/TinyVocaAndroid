"""Lossless segment names for the NST Danish SAMPA convention.

``nst:`` deliberately names the source alphabet, not an asserted IPA identity
with eSpeak. NST ``?`` is a property of the preceding stød-bearing segment,
not a separately timed glottal-stop token. Source: DA_SAMPA_transkonv, sections
1, 4.6, 5.1 and 7, supplied with National Library of Norway resource 26.

The v2/recognizer projections below ONLY initialize weights / timing proxies.
They never rewrite the NST target sequence. They are broad phone equivalents,
not a claim that Copenhagen NST categories equal eSpeak's Danish allophones.
"""

from types import MappingProxyType

CONVERTER_VERSION = "nst-da-sampa-v1"
SELECTION_POLICY = "exact-case-then-casefold;dan-then-untagged;refdic-then-primary-field-then-source-row-v1"
LEXICON_SCHEMA = 1

SAMPA_CONSONANTS = ("p", "b", "t", "d", "k", "g", "f", "v", "s", "h", "s'",
                    "m", "n", "N", "R", "l", "j", "D", "w")
SAMPA_VOWELS = ("i", "i:", "y", "y:", "e", "e:", "2", "2:", "9", "9:", "E", "E:",
               "u", "u:", "o", "o:", "O", "O:", "Q", "Q:", "6", "A", "A:", "a", "a:", "@")
STOD_CONSONANTS = ("m", "n", "N", "l", "j", "D", "w")
STOD_VOWELS = tuple(v for v in SAMPA_VOWELS if v.endswith(":")) + ("6",)
STOD_CARRIERS = frozenset(STOD_CONSONANTS + STOD_VOWELS)


def token(phone, stod=False):
    return "nst:" + phone.replace(":", "ː") + ("ˀ" if stod else "")


CONSONANTS = tuple(token(c) for c in SAMPA_CONSONANTS) + tuple(token(c, True) for c in STOD_CONSONANTS)
VOWELS = tuple(token(v) for v in SAMPA_VOWELS) + tuple(token(v, True) for v in STOD_VOWELS)
PHONES = CONSONANTS + VOWELS
VOICELESS = frozenset(token(c) for c in ("p", "t", "k", "f", "s", "h", "s'"))
FRICATIVES = frozenset(token(c) for c in ("f", "s", "s'"))

# NST's Danish stops are distinguished by aspiration; these are initialization
# proxies only. In particular v is an approximant, and source r is an explicitly
# documented alternate spelling of R (PhonTable v1.3), not an English /r/.
SAMPA_TO_V2 = MappingProxyType({
    "p": "p", "b": "b", "t": "t", "d": "d", "k": "k", "g": "ɡ",
    "f": "f", "v": "ʋ", "s": "s", "h": "h", "s'": "ʃ", "m": "m", "n": "n",
    "N": "ŋ", "R": "ʁ", "l": "l", "j": "j", "D": "ð", "w": "w",
    "i": "i", "i:": "iː", "y": "y", "y:": "yː", "e": "e", "e:": "eː",
    "2": "ø", "2:": "øː", "9": "œ", "9:": "œː", "E": "ɛ", "E:": "ɛː",
    "u": "u", "u:": "uː", "o": "o", "o:": "oː", "O": "ɔ", "O:": "ɔː",
    "Q": "ɒ", "Q:": "ɒː", "6": "ɐ", "A": "ɑ", "A:": "ɑː",
    "a": "a", "a:": "aː", "@": "ə",
})
INITIALIZATION_PROXIES = MappingProxyType({
    **{token(p): (SAMPA_TO_V2[p],) for p in SAMPA_CONSONANTS + SAMPA_VOWELS},
    **{token(p, True): (SAMPA_TO_V2[p],) for p in STOD_CONSONANTS + STOD_VOWELS},
})
# The pinned original CTC vocabulary has no long open-back rounded label.
# Keep length in the target; the initial recognizer row is only an approximation.
ALIGNER_LABELS = MappingProxyType({
    name: ("ɒ" if source[0] == "ɒː" else source[0])
    for name, source in INITIALIZATION_PROXIES.items()
})


class SampaError(ValueError):
    pass


def parse_sampa(transcription):
    """Return word lists of (NST segment, stress), rejecting malformed input.

    Stress attaches to the first vowel of the source syllable, as a parallel
    0/1/2 feature. Syllable boundaries themselves are not duration tokens. The
    source's sentence-prominence mark ¤ has no independent model channel; it is
    explicitly ignored, while primary/secondary lexical stress are preserved.
    No guessed phonemes, unstated schwa deletion, or stød relocation is applied.
    """
    if not isinstance(transcription, str) or not transcription:
        raise SampaError("empty NST transcription")
    words, word, syllable = [], [], []
    stress, pos = 0, 0

    def finish_syllable():
        nonlocal stress, syllable
        if not syllable:
            if stress:
                raise SampaError("stress marker without a syllable")
            return
        carrier = next((i for i, (p, _) in enumerate(syllable) if p in SAMPA_VOWELS), 0)
        word.extend((token(p, stod), stress if i == carrier else 0)
                    for i, (p, stod) in enumerate(syllable))
        syllable, stress = [], 0

    while pos < len(transcription):
        c = transcription[pos]
        if c == "¤":
            pos += 1
            continue
        if c in ('"', '%'):
            if stress:
                raise SampaError("multiple stress markers within one NST syllable")
            stress = 1 if c == '"' else 2
            pos += 1
            continue
        if c in "$_":
            finish_syllable()
            if c == "_":
                if not word:
                    raise SampaError("empty NST word")
                words.append(word)
                word = []
            pos += 1
            continue
        if c == "?":
            if not syllable or syllable[-1][1] or syllable[-1][0] not in STOD_CARRIERS:
                raise SampaError(f"stød has no documented carrier before position {pos}: {transcription!r}")
            syllable[-1] = (syllable[-1][0], True)
            pos += 1
            continue
        if transcription.startswith("s'", pos):
            phone, pos = "s'", pos + 2
        else:
            phone, pos = c, pos + 1
            if pos < len(transcription) and transcription[pos] == ":":
                phone, pos = phone + ":", pos + 1
        if phone == "r":
            phone = "R"  # documented r (R), PhonTable v1.3
        if phone not in SAMPA_CONSONANTS and phone not in SAMPA_VOWELS:
            raise SampaError(f"unsupported NST SAMPA segment {phone!r} in {transcription!r}")
        syllable.append((phone, False))
    finish_syllable()
    if word:
        words.append(word)
    if not words:
        raise SampaError("NST transcription has no pronounceable segments")
    return words
