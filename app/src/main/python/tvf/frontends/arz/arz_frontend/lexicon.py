"""What the espeak fork's paradigm lexicon knows about a spelling.

Tiny Voca Fast for Android: the published module (oddadmix/tiny-voca-neural-egyptian-code-switching, code/arz_frontend/lexicon.py) reads
the sources of the voice and runs their generator, which takes a minute and 300 MB. Here all of that is in one sorted file of the package
arz-g2p, made by scripts/convert_egyptian.py with build() below, and searched in the file. The rules that use it are unchanged.

A reading is written in espeak mnemonics. :func:`spread` applies the voice's
word-level emphasis spread (``ArzEmphasisSpread`` in translate.c), which
phoneme input ``[[...]]`` does not get, so ``espeak [[spread(r)]]`` gives the
same IPA as espeak reading the word itself.
"""

import gzip
import json
import mmap
import re
from functools import lru_cache

# ambiguous.tsv (since 7e23445f) lists the voice's own reading first, as the
# feature "voice:default" (alone when it is not a paradigm form: فكر fikr)
_VOICE = "voice:"
_PERF_ROW = re.compile(r":perf\.(?:1s|3fs|2fs|2ms)|:imp\.|:impf\.|#I|:ap\.|:pp\.")
_SHADDA = re.compile("[\u064B-\u0652]")
_TOK = re.compile(r"s\[|t\[|z\[|dH|gH|a\.|i\.|u\.|.")
_EMPH = frozenset(("s[", "t[", "z[", "dH"))
_SKIP = frozenset((":", "'", "|", ","))


def spread(mnem: str) -> str:
    """The voice's emphasis spread on one reading: a word with s[ dH t[ z[
    backs every a, and a short i/u next to the emphatic."""
    t = _TOK.findall(mnem)
    if not _EMPH.intersection(t):
        return mnem
    out = list(t)
    for k, x in enumerate(t):
        if x == "a":
            out[k] = "a."
        elif x in ("i", "u"):
            n = k + 1
            while n < len(t) and t[n] in _SKIP:
                n += 1
            p = k - 1
            while p >= 0 and t[p] in _SKIP:
                p -= 1
            if (n < len(t) and t[n] in _EMPH) or (p >= 0 and t[p] in _EMPH):
                out[k] = x + "."
    return "".join(out)


class Feature:
    """One parsed feature: ``كتب:perf.3fs+obj.3ms`` -> lemma كتب, tense perf,
    person 3fs, clitics (obj.3ms,), wa False."""
    __slots__ = ("lemma", "tense", "person", "clitics", "wa", "neg", "raw")

    def __init__(self, raw):
        self.raw = raw
        lemma, _, form = raw.partition(":")
        self.lemma = lemma
        parts = form.split("+")
        self.wa = parts[0] == "wa"
        if self.wa:
            parts = parts[1:]
        head = parts[0] if parts else ""
        self.clitics = tuple(p for p in parts[1:] if p != "neg")
        self.neg = "neg" in parts[1:]
        bits = head.split(".")
        self.tense = bits[0]
        self.person = bits[-1] if len(bits) > 1 else ""
        if self.tense in ("adj", "ap", "pp"):
            self.person = re.sub(r"\(.*\)$", "", self.person)    # f(ه) -> f

    def with_person(self, person=None, addressee=None):
        """The feature string with the subject person / the 2nd-person clitic changed."""
        lemma, _, form = self.raw.partition(":")
        parts = form.split("+")
        out = []
        for i, p in enumerate(parts):
            if person and p.startswith(("perf.",)) and p.endswith((".1s", ".3fs", ".2fs", ".2ms")):
                p = p.rsplit(".", 1)[0] + "." + person
            elif addressee and re.match(r"^(obj|dat|poss)\.2(ms|fs)$", p):
                p = p[:-2] + ("fs" if addressee == "f" else "ms")
            out.append(p)
        return lemma + ":" + "+".join(out)


# person / agreement tags of a spelling (a bitmask, true in EVERY reading)
P3FS, P2FS, P1S, P3MS, ADJF, ADJM, ADJP, K2FS, P23, PPL, NPOSS, NOUN, IMPMS = 1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096


class _Spellings:
    """The spellings of one kind, for `in`."""

    def __init__(self, lexicon, flag):
        self._flags, self._flag = lexicon._entry, flag

    def __contains__(self, spelling):
        return bool(self._flags(spelling)[1] & self._flag)


class Lexicon:
    """ambiguous readings + paradigm tags: lexicon.tsv ("spelling TAB tags TAB flags TAB readings", sorted by the bytes of the
    spelling; flags: 1 ambiguous, 2 all its readings are of spellings with a shadda) and words.json."""

    def __init__(self, folder):
        with open(folder / "lexicon.tsv", "rb") as file:
            self._data = mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ)
        self.words = json.loads((folder / "words.json").read_text(encoding="utf-8"))
        self.adjectives = frozenset(self.words["adjectives"])   # masculine adjective / participle lemmas
        self.verbs = frozenset(self.words["verbs"])             # verb lemmas (3ms perfect spellings, verbs.tsv)
        self.shadda_only = _Spellings(self, 2)

    @lru_cache(maxsize=8192)
    def _entry(self, spelling):
        """(tags, flags, readings) of a spelling."""
        data, wanted = self._data, spelling.encode("utf-8", "replace")
        low, high = 0, len(data)
        while low < high:  # to the first line whose spelling is not before the wanted one
            start = data.rfind(b"\n", low, (low + high) // 2) + 1 or low
            end = data.find(b"\n", start) + 1 or len(data)
            if data[start:end].partition(b"\t")[0] < wanted:
                low = end
            else:
                high = start
        line = data[low:data.find(b"\n", low) + 1 or len(data)].decode("utf-8").rstrip("\n").split("\t")
        if not wanted or line[0] != spelling:
            return 0, 0, ""
        return int(line[1]), int(line[2]), line[3].replace("\x1f", "\t").replace("\x1e", "\n") if len(line) > 3 else ""

    # ── queries ─────────────────────────────────────────────────────────────
    def tag(self, spelling):
        """Tag bitmask of a spelling (0 when unknown); a و/ف-prefixed spelling
        falls back to its host."""
        m = self._entry(spelling)[0]
        if not m and spelling[:1] in ("و", "ف") and len(spelling) > 3:
            m = self._entry(spelling[1:])[0]
        return m

    def rows(self, spelling):
        """[(mnemonic, "feat,feat"), ...] of an ambiguous spelling, the voice's first."""
        r = self._entry(spelling)[2]
        return [tuple(x.split("\t", 1)) for x in r.split("\n")] if r else []

    def is_ambiguous(self, spelling):
        return bool(self._entry(spelling)[1] & 1)

    def form_rows(self, spelling):
        """[(mnemonic, [Feature, ...])] of an ambiguous spelling."""
        return [(r, [Feature(x.strip()) for x in f.split(",") if ":" in x and not x.strip().startswith(_VOICE)])
                for r, f in self.rows(spelling)]

    def default_kind(self, spelling):
        """(tense, person) of the voice's first reading; ("voice", "") when that
        reading is no paradigm form (the voice says another word: فكر fikr);
        None when unknown."""
        rs = self.form_rows(spelling)
        if not rs:
            return None
        if not rs[0][1]:
            return ("voice", "") if "voice:default" in self.rows(spelling)[0][1] else None
        f = rs[0][1][0]
        return f.tense, f.person

    def voice_is_other(self, spelling):
        """True when the voice's own reading of an ambiguous spelling is not
        one of its paradigm forms (فكر: the noun fikr, beside the verb rows)."""
        return self.default_kind(spelling) == ("voice", "")

    def alternative_form(self, spelling, tense, persons, base=None):
        """The mnemonic of a reading with tense ``tense`` (imp / impf / perf)
        and a person in ``persons``, with the same clitics as the default (or
        ``base``) reading; None when there is none, or when the default
        already is one."""
        rs = self.form_rows(spelling)
        if not rs:
            return None
        row = next((r for r in rs if r[0] == base), rs[0]) if base else rs[0]
        if not row[1]:
            # the voice's own reading is no paradigm form (شد ʃad:, فكر fikr):
            # the clitics of the first paradigm row
            first = next((r for r in rs if r[1]), None)
            if first is None:
                return None
            d = first[1][0]
        else:
            d = row[1][0]
            if any(f.tense == tense and f.person in persons for f in row[1]):
                return None
        for r, fl in rs:
            for f in fl:
                if f.tense == tense and f.person in persons and _same_clitics(f, d) and r != row[0]:
                    return r
        return None

    def class_alternative(self, spelling, kind):
        """'formI': the reading of the Form I (#I) lemma with the tense and
        person of the voice's / the Form II reading; 'passive': the passive
        participle (a pp.* row)."""
        rs = self.form_rows(spelling)
        if not rs:
            return None
        if kind == "formI":
            ref = next((fl[0] for r, fl in rs if fl and not fl[0].lemma.endswith("#I")), None)
            for r, fl in rs:
                for f in fl:
                    if f.lemma.endswith("#I") and (ref is None or (f.tense, f.person) == (ref.tense, ref.person)
                                                   and _same_clitics(f, ref)):
                        return r
            return None
        # only an explicit pp row: of two ap rows (مسخن misaxxan | misaxxin) the
        # voice's first is the one the passive sense needs (الأكل مسخن misaxxan)
        pp = [r for r, fl in rs if any(f.tense == "pp" for f in fl)]
        return pp[0] if pp else None

    def class_base(self, spelling, cls):
        """The 1s/2ms perfect row of the lemma class ``cls`` ('#I')."""
        for r, fl in self.form_rows(spelling):
            if any(f.lemma.endswith(cls) and f.tense == "perf" and f.person in ("1s", "2ms") for f in fl):
                return r
        return None

    def bases(self, spelling):
        """The mnemonics of the readings espeak may have said for an ambiguous
        spelling (the 1s/2ms perfect rows), the voice's first one first."""
        out = []
        for r, feats in self.rows(spelling):
            for x in feats.split(","):
                f = Feature(x.strip())
                if f.tense == "perf" and f.person in ("1s", "2ms") and r not in out:
                    out.append(r)
        return out

    def alternative(self, spelling, person=None, addressee=None, base=None):
        """The mnemonic of the reading of ``spelling`` with the subject person
        ``person`` (3fs / 2fs, for a 1s/2ms perfect) and / or the 2nd-person
        clitic of ``addressee`` ('f'), of the same lemma and form as the
        reading ``base`` (default: the voice's first reading). None when the
        lexicon has no such reading."""
        rs = self.rows(spelling)
        if not rs:
            return None
        row = next((r for r in rs if r[0] == base), rs[0]) if base else rs[0]
        default = [Feature(x.strip()) for x in row[1].split(",") if ":" in x and not x.strip().startswith(_VOICE)]
        wants = [f.with_person(person, addressee) for f in default
                 if not person or (f.tense == "perf" and f.person in ("1s", "2ms"))]
        if not wants:
            return None
        # the same form: a reading built on the same stem (fihimt -> fihmit,
        # fahhimt -> fahhimit) comes first among same-lemma readings
        hits = []
        for want in wants:
            for r, feats in rs:
                if r != row[0] and want in (x.strip() for x in feats.split(",")):
                    hits.append(r)
        if hits:
            hits.sort(key=lambda r: -_common_prefix(r, row[0]))
            return hits[0]
        if person and addressee:
            return self.alternative(spelling, person=person, base=base)
        return None


def _same_clitics(f, g):
    return f.clitics == g.clitics and f.neg == g.neg


def _common_prefix(a, b):
    n = 0
    for x, y in zip(a, b):
        if x != y:
            break
        n += 1
    return n


def build(tools, dump):
    """For scripts/convert_egyptian.py: {spelling: (tags, ambiguous, shadda_only, readings)}, {"adjectives": ..., "verbs": ...},
    as the published module loads them from the sources of the voice (`tools`) and its own dump of their generator (`dump`)."""
    readings = {}
    with open(tools / "lexicon" / "ambiguous.tsv", encoding="utf-8") as f:
        for line in f:
            if line.startswith("#") or line.startswith("spelling\t"):
                continue
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 3 or not parts[1].split():
                continue
            row = parts[1].split()[0] + "\t" + parts[2]
            # the text pass strips harakat (shadda too): شدّ is looked up as شد
            for key in dict.fromkeys((parts[0], _SHADDA.sub("", parts[0]))):
                old = readings.get(key)
                if old is None:
                    readings[key] = row
                elif row not in old.split("\n"):
                    readings[key] = old + "\n" + row
    ambiguous = frozenset(readings)
    # the rows only where a perfect has another person (the readings the context pass asks for)
    readings = {k: v for k, v in readings.items() if _PERF_ROW.search(v)}
    tags, adjectives, shadda_rows, shadda_only = {}, [], {}, set()
    with gzip.open(dump, "rt", encoding="utf-8") as f:
        for line in f:
            if line.startswith("\x01"):
                spelling, reading, feature = line[1:].rstrip("\n").split("\t")
                shadda_rows.setdefault(spelling, []).append(reading + "\t" + feature)
                continue
            spelling, _, mask = line.rstrip("\n").partition("\t")
            if spelling == "\x00adj":
                adjectives = mask.split()
            elif mask:
                tags[spelling] = int(mask)
    for spelling, rows in shadda_rows.items():
        if spelling not in readings:
            readings[spelling] = "\n".join(dict.fromkeys(rows))
            shadda_only.add(spelling)
    with open(tools / "lexicon" / "verbs.tsv", encoding="utf-8") as f:
        verbs = sorted({line.split("\t", 1)[0].strip() for line in f if "\t" in line and not line.startswith("#")})
    return ({s: (tags.get(s, 0), s in ambiguous, s in shadda_only, readings.get(s, "")) for s in {*tags, *ambiguous, *readings}},
            {"adjectives": sorted(set(adjectives)), "verbs": verbs})


# ── words.tsv: the hand rows the gender pass must not touch ─────────────────
_PERSON_GLOSS = re.compile(r"\b(I|you|your\w*|she|he|it|we|they|so|and|prefixed|gold-backing|please|pronoun|"
                           r"thank|bless|congrat|stem vowel|fa-|one word|by yourself)\b|^لو", re.I)
_DEF_KEY = re.compile(r"^(ال|وال|بال|لل|فال|كال)")
_VERB_GLOSS = re.compile(r"^(I|you|she|so I|and I|I/)|stem vowel", re.I)


def word_sets(words_tsv):
    """(K_STEM, T_NOUN, T_VERB) from a words.tsv: ك-final rows whose ك is the
    stem (شباك, مايك), ت-final rows that are not perfect verbs (تحت, دلوقت),
    and ت-final rows glossed as perfect verbs. The gloss decides: a row
    glossed with a person (I, you, she ...) is left to the shape rules."""
    rows = []
    with open(words_tsv, encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 3 and parts[0] and not parts[0].startswith("#"):
                rows.append((parts[0], parts[2]))
    k = sorted({w for w, g in rows if w.endswith("ك") and not _PERSON_GLOSS.search(g) and not _DEF_KEY.match(w)})
    t = sorted({w for w, g in rows if w.endswith("ت") and not _PERSON_GLOSS.search(g) and not _DEF_KEY.match(w)})
    tv = sorted({w for w, g in rows if w.endswith("ت") and _VERB_GLOSS.search(g)})
    return k, t, tv
