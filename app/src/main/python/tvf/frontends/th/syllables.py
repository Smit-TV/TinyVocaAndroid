"""Tiny Voca Fast for Android: the Thai reader of Xajja TTS (Eggchad; Apache-2.0), whose source is Rust (code/tinyfront/src), in Python: one
syllable, words of the list, and words that are in no list (syllable.rs, words.rs, g2p.rs). A syllable is (onset, glide, vowel, coda, second coda, tone)."""
import functools
import gzip
import math
import re

SYMBOLS = ("<pad> <bos> <eos> <sp> , . ? ! ; : — <phr> p pʰ b t tʰ d k kʰ tɕ tɕʰ ʔ f s h m n ŋ r l w j i iː e eː ɛ ɛː ɯ ɯː ɤ ɤː a aː u uː o oː ɔ ɔː ia ɯa ua").split()
_CONSONANTS, _VOWELS = SYMBOLS[12:33], SYMBOLS[33:]
_LONG = {*_VOWELS[1:18:2], "ia", "ɯa", "ua"}
_NOTATION = re.compile("({c})([rlw]?)({v})({c})?({c})?([1-5])".format(
    c="|".join(sorted(_CONSONANTS, key=len, reverse=True)), v="|".join(sorted(_VOWELS, key=len, reverse=True))))
_HIGH, _MIDDLE = "ขฃฉฐถผฝศษสห", "กจฎฏดตบปอ"
_ONSET = dict(zip(map(chr, range(0xE01, 0xE2F)), ("k kʰ kʰ kʰ kʰ kʰ ŋ tɕ tɕʰ tɕʰ s tɕʰ j d t tʰ tʰ tʰ n d t tʰ tʰ tʰ n b p pʰ f pʰ f pʰ m j r r l l w "
                                                "s s s h l ʔ h").split()))
_CODA = {c: sound for letters, sound in (("กขคฆ", "k"), ("จชซฌฎฏฐฑฒดตถทธศษส", "t"), ("บปพฟภ", "p"), ("ม", "m"), ("นณญรลฬ", "n"), ("ง", "ŋ"), ("ย", "j"), ("ว", "w"))
         for c in letters}
_MARKS, _LEADS = "่้๊๋", "เแโใไ"

# (leading vowel, what follows the onset, vowel, final sound or "?"). T = tone mark or nothing, F = the written final consonant.
_PATTERNS = [(lead, re.compile(p.replace("T", "(?P<t>[่-๋]?)").replace("F", "(?P<f>[ก-ฮ])")), v, end) for lead, p, v, end in (
    ("", "Tะ", "a", ""), ("", "ัTวะ", "ua", ""), ("", "ัTว", "ua", ""), ("", "ัTF", "a", "?"), ("", "Tำ", "a", "m"),
    ("", "TาF?", "aː", "?"), ("", "ิTF?", "i", "?"), ("", "ีTF?", "iː", "?"), ("", "ึTF?", "ɯ", "?"), ("", "ืTอ", "ɯː", ""),
    ("", "ืTF", "ɯː", "?"), ("", "ุTF?", "u", "?"), ("", "ูTF?", "uː", "?"), ("", "TวF", "ua", "?"), ("", "TอF?", "ɔː", "?"),
    ("", "็อF", "ɔ", "?"), ("", "TF", "o", "?"), ("", "รรT", "a", "n"), ("", "รรTF", "a", "?"),
    ("เ", "Tะ", "e", ""), ("เ", "Tาะ", "ɔ", ""), ("เ", "Tา", "a", "w"), ("เ", "Tอะ", "ɤ", ""), ("เ", "TอF?", "ɤː", "?"),
    ("เ", "ิTF", "ɤː", "?"), ("เ", "ีTยF?", "ia", "?"), ("เ", "ีTยะ", "ia", ""), ("เ", "ืTอF?", "ɯa", "?"), ("เ", "ืTอะ", "ɯa", ""),
    ("เ", "็F", "e", "?"), ("เ", "Tย", "ɤː", "j"), ("เ", "TF?", "eː", "?"),
    ("แ", "Tะ", "ɛ", ""), ("แ", "็F", "ɛ", "?"), ("แ", "TF?", "ɛː", "?"), ("โ", "Tะ", "o", ""), ("โ", "TF?", "oː", "?"),
    ("ไ", "Tย?", "a", "j"), ("ใ", "T", "a", "j"))]
_NO_J, _NO_W = {"i", "iː", "e", "eː", "ɛ", "ɛː", "ɯ", "ɯː", "ia"}, {"u", "uː", "ua", "o", "ɔ", "ɔː", "ɯ", "ɯː", "ɯa"}
_PAIRS = set("กร กล กว ขร ขล ขว คร คล คว ตร ปร ปล ผล พร พล ดร บร บล ฟร ฟล".split())


def is_consonant(c):
    return "ก" <= c <= "ฮ"


@functools.lru_cache(maxsize=4096)
def parse(written):
    """"kʰaːw3" as a syllable"""
    found = _NOTATION.fullmatch(written)
    return found and (*(x or "" for x in found.groups()[:5]), int(found[6]))


def _tone(kind, mark, dead, long):
    low = kind == "l"
    if mark:
        return {"่": 3 if low else 2, "้": 4 if low else 3, "๊": 4, "๋": 5}[mark]
    if dead:
        return 2 if not low else 3 if long else 4
    return 5 if kind == "h" else 1


def _regular(word):
    """All readings of `word` as one regular syllable."""
    out = []
    lead = word[0] if word and word[0] in _LEADS else ""
    s = word[len(lead):]
    if not s or len(s) > 8 or not is_consonant(s[0]) or "ฤ" in word or "ฦ" in word:
        return out
    own = "m" if s[0] in _MIDDLE else "h" if s[0] in _HIGH else "l"
    onsets = [(_ONSET[s[0]], "", own, 1, False)]  # (sound, glide, class, letters used, ends in a written ว)
    if len(s) > 1:
        two, w = s[:2], s[1] == "ว"
        if s[0] == "ห" and s[1] in "งญนมยรลว":
            onsets.append((_ONSET[s[1]], "", "h", 2, w))
        elif word in ("อยู่", "อย่า", "อย่าง", "อยาก"):
            onsets.append(("j", "", "m", 2, False))
        elif two in _PAIRS:
            onsets.append((_ONSET[s[0]], _ONSET[s[1]], own, 2, w))
        elif two in ("จร", "ซร", "ศร", "สร"):
            onsets.append((_ONSET[s[0]], "", own, 2, False))
        elif two == "ทร":
            onsets += [("s", "", "l", 2, False), ("tʰ", "r", "l", 2, False)]
    for onset, glide, kind, used, written_w in onsets:
        tail = s[used:]
        ends_a = tail.endswith("ะ")
        for p_lead, pattern, vowel, fixed in _PATTERNS:
            if p_lead != lead:
                continue
            fit = pattern.fullmatch(tail)
            if not fit:
                continue
            groups = fit.groupdict()
            mark, final = groups.get("t") or "", groups.get("f") or ""
            coda = fixed if fixed != "?" else _CODA.get(final, "")
            if fixed == "?" and final and not coda:
                continue  # ห อ ฮ ผ ฝ ฉ never close a syllable
            if vowel == "o" and not lead and final:
                if final in "ยวอ" or written_w:
                    continue  # ควง is ค+ua+ง
                if final == "ร":
                    vowel = "ɔː"
            if vowel == "a" and tail.startswith("ั") and final == "ว" or vowel == "o" and not lead and used == 1 and s[1:3] == "รร":
                continue
            if coda == "j" and vowel in _NO_J or coda == "w" and vowel in _NO_W:
                continue
            long = vowel in _LONG
            short_diphthong = vowel in ("ia", "ɯa", "ua") and ends_a and len(tail) > 1 and tail[-2] in "ยวอ"
            dead = coda in ("p", "t", "k") or not coda and not long or short_diphthong
            syllable = (onset, glide, vowel, coda, "", _tone(kind, mark, dead, long and not ends_a))
            if syllable not in out:
                out.append(syllable)
    return out


_SHORTENED = {"eː": "ktpmnŋw", "ɛː": "nŋ", "ɔː": "jŋ"}


@functools.lru_cache(maxsize=4096)
def by_rule(word):
    """The one reading of a word in no list, or None where the spelling rule should not decide."""
    s = word[1:] if word[:1] and word[0] in "เแโไ" else word
    if len(s) > 1 and s[0] in "จซศส" and s[1] == "ร" or len(word) <= 2 and all(map(is_consonant, word)):
        return None  # สรุป จรวด are two syllables; กค may be letters
    marked = any(c in _MARKS for c in word)
    if not marked and len(word) > 2:
        a, b, c = word[:3]
        if (a in "ผพข" and b == "ล" and (is_consonant(c) or c in "ัิึุ") or word.startswith("กว") and c in "ิีุู"
                or word.startswith("บร") and is_consonant(c) and len(word) == 3):
            return None  # ผลิต พลัง กวี บรม: usually a hidden อะ
    hits = _regular(word)
    if not hits:
        return None
    y = hits[0] if word[0] == "โ" or word[:2] in ("เห", "แห") else hits[-1]  # the first has a final consonant, the last a cluster
    # the spelling does not show the length of the vowel after a tone mark; the commoner one: เก่ง แข่ง ต้อง short, น้อง ร้อย long
    if marked and y[5] in (2, 3) and y[3] and y[3] in _SHORTENED.get(y[2], ""):
        y = (*y[:2], y[2][:-1], *y[3:])
    return y


def letter_name(c):
    vowel, tone = ("ɯ", 4) if c in "ฤฦ" else ("ɔː", 5 if c in _HIGH else 1)
    return (_ONSET[c], "", vowel, "", "", tone)


def _short_a(c):
    """a consonant with the unwritten short a: ส in สเบิร์ก"""
    return letter_name(c) if c in "ฤฦ" else (_ONSET[c], "", "a", "", "", 2 if c in _HIGH or c in _MIDDLE else 4)


_SILENT = re.compile("[ตทดส]ร์|[ก-ฮ]์|[ก-ฮ][ิุ]์")


def _heard(word, i, j):
    """word[i:j] as one regular syllable without its silent letters; กรณ์ is กอน, รร is a short a, at the end an."""
    w = word[i:j]
    if word[j:j + 1] == "์" or i > 0 and is_consonant(word[i - 1]) and w.startswith("รณ์"):
        return None
    if len(w) == 4 and is_consonant(w[0]) and w.endswith("รณ์"):
        return by_rule(w[0] + "อน")
    said = _SILENT.sub("", w)
    double = next((k for k in range(1, len(said) - 1) if is_consonant(said[k - 1]) and said[k:k + 2] == "รร"), None)
    if double is not None:
        k = double
        if len(said) <= k + 2:
            said = said[:k] + "ัน" + said[k + 2:]
        elif is_consonant(said[k + 2]):
            said = said[:k] + "ั" + said[k + 2:]
    return by_rule(said) if said else None


# The groups of signs that are never cut, by the rules of pythainlp/tokenize/tcc.py (Apache-2.0; Theeramunkong et al.), the first that fits
_CLUSTER = re.compile("|".join("".join(
    {"c": "[ก-ฮ]", "t": "[่-๋]?", "T": "(?:[่-๋][ก-ฮ])?", ">": "(?=[เ-ไก-ฮ]|$)", "2": "[ิีุู]", "3": "[ึื]", "4": "[ะ-ู]", "5": "[ิุ]", "6": "[ะาำ]?",
     "7": "[เ-ไ]", "k": "(?:[ก-ฮ][ก-ฮ]?[ุูิ]?์)?"}.get(c, c) for c in rule) for rule in (
    "cัT", "เc็ck", "เcctาะk", "เccีtยะk", "เccีtย>k", "เc2tย>k", "เcc็ck", "เcิc์ck", "เcิtck", "เcีtยะ?k", "เcืtอะk", "เcื",
    "เctา?ะ?k", "c3tck", "c4tk", "c5์", "cรรc์", "c็", "ct6k", "แc็ck", "แcc์k", "แctะk", "แcc็ck", "แccc์k", "โctะk", "7ctk")) + "|.", re.S)
_LONGEST = 30
_REPEATED_WHOLE = set("จริงจัง ธรรมดา พอดี ปกติ ทันที บางที บางครั้ง บางคน ทุกวัน ทุกคน วันนี้ แบบนี้ อย่างนี้ อย่างนั้น แบบนั้น คนนี้ คนนั้น ที่นี่ ที่นั่น".split())
_LETTERS_ONLY = set("ลอ ฮอ ผอ ดอ ฝอ ลึ ถอ ฉอ ชอ".split())  # listed for the letter names, not as words


class Words:
    """The list of words, written by scripts/convert_xajja.py: a word, twice its count in the corpus, its syllables."""

    def __init__(self, path):
        lines = gzip.decompress(path.read_bytes()).decode("utf-8").split("\n")
        self.total, common = float(lines[0]), lines[1].split(" ")
        self.often, self.common = set(common), {w.lstrip("*") for w in common}
        self.latin = dict(pair.split("=") for pair in lines[2].split(" "))
        self.words = dict(line.split("\t", 1) for line in lines[3:] if line)

    def reading(self, word):
        """Its syllables; None where the list has the word without a reading"""
        written = self.words[word].partition("\t")[2]
        return [parse(s) for s in written.split(" ")] if written else None

    def common_word(self, letters, count):
        """Is it among the words that stand at least 100, or 1000, times in the corpus?"""
        return letters in self.common if count <= 100 else "*" + letters in self.often

    def segment(self, s):
        """The split with the highest product of word frequencies."""
        n, p = len(s), 0
        end = [False] * (n + 1)
        while p < n:
            p = _CLUSTER.match(s, p).end()
            end[p] = True
        best = [(math.inf, 0)] * (n + 1)  # (cost, start of the last word); of equal costs the earliest start
        best[0] = (0.0, 0)
        opened = []  # where the unknown word that ends here can start
        for i in range(n + 1):
            if end[i]:
                for k in opened:
                    cost = best[k][0] + (25.0 + 3.0 * (i - k) + (10.0 if i - k == 1 else 0.0))
                    if cost < best[i][0] or cost == best[i][0] and k < best[i][1]:
                        best[i] = (cost, k)
            start = best[i][0]
            if start == math.inf:
                continue
            for j in range(i + 1, min(n, i + _LONGEST) + 1):
                if end[j]:
                    entry = self.words.get(s[i:j])
                    if entry is not None:
                        cost = start + (self.total - math.log(int(entry.partition("\t")[0]) / 2))
                        if cost < best[j][0]:
                            best[j] = (cost, i)
            keys = [best[k][0] - 3.0 * k for k in opened]
            most = min(keys, default=math.inf) + 1e-6
            opened = [k for k, key in zip(opened, keys) if key <= most]
            if start - 3.0 * i <= most:
                opened.append(i)
        out, j = [], n
        while j > 0:
            out.append(s[best[j][1]:j])
            j = best[j][1]
        return out[::-1]

    def look_up(self, w):
        """The reading of a word: listed, letter names, the spelling rule, then the reader for unknown words."""
        if w in self.words:
            return self.reading(w)
        if len(w) <= 6 and all(map(is_consonant, w)) and not re.search("ฤ.|รร|.อ", w):
            return [letter_name(c) for c in w]  # ปชป
        y = by_rule(w)
        return [y] if y else self._guess(w)

    def _guess(self, w):
        """Fewest listed words or regular syllables; a letter left over is said with a short a, at the end by its name."""
        n = len(w)
        best = [(math.inf, 0, None)] * n + [(0, 0, None)]
        for i in range(n - 1, -1, -1):
            for j in range(min(n, i + _LONGEST), i, -1):
                part = w[i:j]
                if j - i > 1 and part in self.words and (listed := self.reading(part)):
                    cost, said = 10, listed
                elif y := _heard(w, i, j):
                    cost, said = 11, [y]
                elif j - i > 1:
                    continue
                elif is_consonant(part):
                    cost, said = 30, [_short_a(part) if j < n else letter_name(part)]
                else:
                    cost, said = 40, []  # a sign that fits nowhere
                if cost + best[j][0] < best[i][0]:
                    best[i] = (cost + best[j][0], j, said)
        out, i = [], 0
        while i < n:
            out += best[i][2]
            i = best[i][1]
        return out or None

    def last_part(self, w, whole):
        """The part that ๆ repeats: เก่า for ของเก่า, the word itself for ธรรมดา."""
        if len(whole) < 2 or w in _REPEATED_WHOLE:
            return w

        def alike(a, b):
            return (*a[:2], a[2].rstrip("ː"), *a[3:]) == (*b[:2], b[2].rstrip("ː"), *b[3:])

        for i in range(len(w) - 2, 1, -1):
            a, b = w[:i], w[i:]
            if all(p in self.words and p not in _LETTERS_ONLY for p in (a, b)):
                a, b = self.reading(a), self.reading(b)
                if a and b and len(a + b) == len(whole) and all(map(alike, a + b, whole)):
                    return w[i:]
        return w
