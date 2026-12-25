"""German phonemizer: German text -> spoken words of German IPA phones with stress.

Order of authority for one word:
  1. User overrides
  2. Built-in exceptions (data/exceptions.txt)
  3. Function words (sentence-level weak forms)
  4. Built German dictionary (lexicon.tsv from German Wiktionary / WikiPron)
  5. German compound splitting (with Fugenlaute) and suffix morphology
  6. Trained German BiGRU-CTC unknown-word G2P model (g2p.npz)
"""

import mmap
from pathlib import Path

from . import morphology, normalize, sentence, tables
from .convert import from_text, settle_stress
from .g2p import Model
from .sentence import Unit
from .symbols import tokenize


class _Lexicon:
    """Tiny Voca Fast: the 700,000 lines of lexicon.tsv, sorted by their bytes, are searched in the file. As a dict they took 150 MB."""

    def __init__(self, path):
        with open(path, "rb") as file:
            self._bytes = mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ)

    def get(self, word):
        data, wanted = self._bytes, word.encode("utf-8")
        low, high = 0, len(data)
        while low < high:  # the first line whose word is not before the wanted one starts in low..high
            start = data.rfind(b"\n", low, (low + high) // 2) + 1 or low
            end = data.find(b"\n", start)
            end = len(data) if end < 0 else end
            key, _, phones = data[start:end].partition(b"\t")
            if key == wanted:
                return phones.decode("utf-8")
            if key < wanted:
                low = end + 1
            else:
                high = start
        return None

    def __contains__(self, word):
        return self.get(word) is not None


class Phonemizer:
    def __init__(self, directory=None, overrides=None, join_phrases=True):
        self.directory = Path(directory)
        lexicon = self.directory / "lexicon.tsv"
        if not lexicon.exists():
            raise FileNotFoundError(
                f"no German phonemizer data in {self.directory}"
            )
        self.lexicon = _Lexicon(lexicon)
        case_lex = tables.DATA / "case_lexicon.tsv"
        self.case_lexicon = (
            dict(line.split("\t", 1) for line in case_lex.read_text(encoding="utf-8").splitlines() if line)
            if case_lex.exists() else {}
        )
        self.model = Model(self.directory) if (self.directory / "g2p.npz").exists() else None
        self.functions = tables.function_words()
        self.exceptions = tables.pronunciations("exceptions.txt")
        self.names = tables.names("exceptions.txt")
        self.letters = {k: from_text(v) for k, v in tables.mapping("letters.txt").items()}
        self.overrides = {}
        if overrides:
            self.add_overrides(overrides)
        self.normalizer = normalize.Normalizer(self.is_word)
        self._cache = {}

    def add_overrides(self, source):
        self.overrides.update(tables.pronunciations(source))
        self.names.update(tables.names(source))
        self._cache = {}

    def is_word(self, word):
        w = word.lower()
        return w in self.overrides or w in self.exceptions or w in self.lexicon or w in self.functions

    def known(self, word):
        if word in self.overrides:
            return tuple(self.overrides[word][1])
        if word in self.exceptions:
            return tuple(self.exceptions[word][1])
        text = self.lexicon.get(word)
        return from_text(text) if text is not None else None

    def _compound_part(self, part):
        if len(part) < 3:
            return None
        return self.known(part)

    def spell(self, letters):
        out = []
        for ch in letters.lower():
            if ch in self.letters:
                out.extend(self.letters[ch])
        return settle_stress(out) if out else ()

    def word(self, token):
        w = token.lower()
        if w in self._cache:
            return self._cache[w]
        phones = self.known(w)
        if phones is None:
            phones = morphology.derive(w, self.known, self._compound_part)
        if phones is None and "'" in w:
            # German contractions like "geht's" -> geht + s, "gibt's" -> gibt + s
            if w.endswith("'s") and len(w) > 2:
                base = self.known(w[:-2]) or morphology.derive(w[:-2], self.known, self._compound_part)
                if base is not None:
                    phones = base + (("s", 0),)
        if phones is None and self.model is not None:
            phones = self.model.predict(w)
        if not phones:
            phones = self.spell(w)
        phones = settle_stress(phones)
        if len(self._cache) >= 4000:
            self._cache.clear()
        self._cache[w] = phones
        return phones

    def pieces(self, text):
        """Return [(is_punctuation, value), ...] suitable for symbols.tokenize()."""
        out = []
        for is_punct, value in self.normalizer.clauses(text):
            if is_punct:
                out.append((True, value))
                continue
            units = []
            for idx_tok, (kind, raw_tok) in enumerate(value):
                tok = raw_tok.lower()
                if kind == "spell" and tok not in self.overrides and tok not in self.exceptions:
                    phones = self.spell(tok)
                    if phones:
                        units.append(Unit((tok,), phones, keep_stress=True))
                else:
                    if idx_tok > 0 and raw_tok in self.case_lexicon and tok not in self.overrides:
                        units.append(Unit((tok,), settle_stress(from_text(self.case_lexicon[raw_tok]))))
                    elif tok in self.overrides or tok in self.exceptions:
                        units.append(Unit((tok,), self.word(tok), keep_stress=True))
                    elif tok in self.functions:
                        cls, form, final_form = self.functions[tok]
                        units.append(Unit((tok,), form, stress_class=cls, final_phones=final_form))
                    else:
                        phones = self.word(tok)
                        if phones:
                            units.append(Unit((tok,), phones))
            spoken = sentence.groups(sentence.apply(units))
            if spoken:
                out.append((False, spoken))
        return out

    def phonemize(self, text):
        return tokenize(self.pieces(text))
