"""Austrian sound rules for Erdapfel-TinyVoca: Standard German phones -> Austrian Standard German phones.

Only substitutions (one phone for one phone), so a token sequence keeps its length and aligned durations stay valid:
the same rules rewrite the Common Voice training transcripts and the text at synthesis time.

    z  -> s      Austria has no voiced s:            Sonne, Suppe, lesen
    ɛː -> eː     long ä is closed:                   spät, Käse, Mädchen
    ç  -> k      word-initial before a front vowel:  Chemie, China, Chirurg
    t/p/k -> d/b/ɡ  lenis between a vowel (or l, n, m, ʁ) and an unstressed vowel in the same word:
                 Vater, bitte, Butter, Zucker, Mathematik, Suppe
"""
FRONT = {"e", "eː", "i", "iː", "ɛ", "ɛː", "ɪ", "y", "yː", "ʏ", "ø", "øː", "œ"}
VOWELS = {"a", "ɛ", "ɪ", "ɔ", "ʊ", "ʏ", "œ", "aː", "eː", "ɛː", "iː", "oː", "uː", "yː", "øː", "e", "i", "o", "u", "y",
          "ø", "ə", "ɐ", "aɪ", "aʊ", "ɔɪ", "ɑ̃", "ɛ̃", "ɔ̃", "œ̃"}
SONORANT = {"l", "n", "m", "ʁ"}
SIMPLE = {"z": "s", "ɛː": "eː"}
LENIS = {"t": "d", "p": "b", "k": "ɡ"}


def _is_boundary(sym, phones):
    return sym not in phones


def austrianize(symbols, stress, phones):
    """symbols/stress: sequences of the model's token symbols; phones: set of phone symbols. Returns a new list."""
    out = list(symbols)
    n = len(out)
    for i, s in enumerate(symbols):
        if s in SIMPLE:
            out[i] = SIMPLE[s]
        elif s == "ç":
            start = i == 0 or _is_boundary(symbols[i - 1], phones)
            if start and i + 1 < n and symbols[i + 1] in FRONT:
                out[i] = "k"
        elif s in LENIS and 0 < i < n - 1:
            before, after = symbols[i - 1], symbols[i + 1]
            if (before in VOWELS or before in SONORANT) and after in VOWELS and stress[i + 1] == 0:
                if before in SONORANT and not (i > 1 and symbols[i - 2] in VOWELS):
                    continue
                out[i] = LENIS[s]
    return out


def austrianize_ids(ids, stress, id_to_symbol, symbol_to_id, phones):
    symbols = [id_to_symbol[i] for i in ids]
    return [symbol_to_id[s] for s in austrianize(symbols, stress, phones)]
