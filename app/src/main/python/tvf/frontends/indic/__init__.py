"""Text of seven Indian languages as the inputs of RL10x/tiny-voca-indic-30m, for the front ends in ta, kn, mr, pa, or, sd and mni.

From the project's tiny_voca/text_m22.py (CC BY 4.0, Copyright RL10x; tiny-voca Copyright Muhammed Nazeem, Apache-2.0), with only
what these languages need. Changes by Tiny Voca Fast for Android: eSpeak NG through espeakcli; Epitran's Marathi rules (MIT) written
out here instead of the library; words in the alphabets of other languages are left out; signs without a sound are left out instead
of read as <unk>; the language of each sound is in `stress`, as the exported model takes it (nasal + 2 * language).
Numbers: number words made once from indic-numtowords (AI4Bharat, MIT) with the corrections in the project's normalize_indic.py,
in <language>/data.json; addresses, times, dates, signs and units are our own."""
import functools
import json
import re
import unicodedata
from pathlib import Path
from types import SimpleNamespace

from tvf.frontends import espeakcli
from tvf.frontends.hi import hi_text as hindi

HERE = Path(__file__).parent
LANGUAGES = ("as", "bn", "brx", "doi", "gu", "hi", "kn", "ks", "kok", "mai", "ml", "mni", "mr", "ne", "or", "pa", "sa", "sat",
             "sd", "ta", "te", "ur", "en")
_ENGLISH = LANGUAGES.index("en")
_BLOCKS = {"ta": ((0xB80, 0xBFF),), "kn": ((0xC80, 0xCFF),), "mr": ((0x900, 0x97F),), "pa": ((0xA00, 0xA7F),), "or": ((0xB00, 0xB7F),),
           "sd": ((0x900, 0x97F),), "mni": ((0xABC0, 0xABFF), (0xAAE0, 0xAAFF))}
_inventory = json.loads((HERE / "symbols.json").read_text(encoding="utf-8"))
PHONES, PHONE_MAP = tuple(_inventory["phones"]), _inventory["map"]
PUNCTUATION = hindi.PUNCTUATION
SYMBOLS = hindi.SPECIALS + PUNCTUATION + PHONES
_IDS = {symbol: i for i, symbol in enumerate(SYMBOLS)}
_PHONES = frozenset(PHONES)
_BOS, _EOS, _SPACE = _IDS[hindi.BOS], _IDS[hindi.EOS], _IDS[hindi.SP]
_FIRST_PHONE = _IDS[PHONES[0]]
_PUNCT_MAP = {**hindi.PUNCT_MAP, "॰": ".", "|": ".", "꯫": ".", "‑": None, "_": None, "/": None, "*": None, "&": None, "+": None, "%": None}
_STRIP = str.maketrans("", "", "॒॑॓ʼ#`")
_TOKENS = re.compile(r"[^\s" + re.escape("".join(PUNCTUATION)) + r"]+|[" + re.escape("".join(PUNCTUATION)) + r"]")
# Sindhi's own letters, in the Hindi rules of this module alone (the Hindi voices have another copy of them)
hindi.CONSONANT_CHARS.update({"ॻ": "ɠ", "ॼ": "ʄ", "ॾ": "ɗ", "ॿ": "ɓ"})


class NothingToPronounce(ValueError):
    pass


# ---- eSpeak NG ----

_INDIC = {"c": "tʃ", "cʰ": "tʃʰ", "ɟ": "dʒ", "ɟʱ": "dʒʱ", "t": "t̪", "tʰ": "t̪ʰ", "d": "d̪", "dʱ": "d̪ʱ", "r.": "ɽ",
          "h": "ɦ", "ɡʰ": "ɡʱ", "dʰ": "d̪ʱ", "bʰ": "bʱ", "ɖʰ": "ɖʱ", "ɟʰ": "dʒʱ", "jʰ": "dʒʱ", "v": "ʋ", "w": "ʋ"}
_INDIC_SPLIT = {"aɪ": ("a", "ɪ"), "aʊ": ("a", "ʊ"), "ʌʊ": ("ʌ", "ʊ"), "ʌɪ": ("ʌ", "ɪ"), "ʰχ": ("ɦ",), "aːʰχ": ("aː", "ɦ"),
                "ʌʰχ": ("ʌ", "ɦ"), "ʊʰχ": ("ʊ", "ɦ"), "eːʰχ": ("eː", "ɦ"), "əʰχ": ("ə", "ɦ"), "eʰχ": ("e", "ɦ"),
                "ɪʰχ": ("ɪ", "ɦ"), "ɔʊ": ("ɔ", "ʊ"), "eɪ": ("eː",), "oʊ": ("oː",)}
_ENGLISH_SOUNDS = {"t": "ʈ", "d": "ɖ", "ɾ": "ʈ", "ɹ": "ɾ", "r": "ɾ", "θ": "t̪ʰ", "ð": "d̪", "w": "ʋ", "v": "ʋ", "h": "ɦ",
                   "ɑː": "aː", "ɑ": "aː", "ɒ": "ɔ", "ʌ": "ə", "ɜː": "ə", "ɛ": "eː", "eɪ": "eː", "oʊ": "oː", "əʊ": "oː",
                   "ɐ": "ə", "ᵻ": "ɪ", "ɫ": "l", "ʔ": None, "ɬ": "l", "ʍ": "ʋ"}
_ENGLISH_SPLIT = {"əl": ("ə", "l"), "n̩": ("ə", "n"), "aɪɚ": ("aː", "ɪ", "ə", "ɾ"), "ɜː": ("ə", "ɾ"), "ɝː": ("ə", "ɾ"), "ɜ": ("ə", "ɾ"), "aɪ": ("aː", "ɪ"), "aʊ": ("aː", "ʊ"), "ɔɪ": ("ɔ", "ɪ"), "ɚ": ("ə", "ɾ"),
                  "ɝ": ("ə", "ɾ"), "ɪə": ("ɪ", "ə"), "ʊə": ("ʊ", "ə"), "eə": ("eː", "ə"), "aɪə": ("aː", "ɪ", "ə"), "iə": ("iː", "ə"),
                  "oːɹ": ("oː", "ɾ"), "ɑːɹ": ("aː", "ɾ"), "ɔːɹ": ("ɔː", "ɾ"), "ɛɹ": ("eː", "ɾ"), "ɪɹ": ("ɪ", "ɾ"), "ʊɹ": ("ʊ", "ɾ")}
_SWITCH = re.compile(r"\((?:_?[a-z]_?){2,3}(?:-(?:_?[a-z0-9]_?)+)*\)")


def _canon(tokens, english=False):
    """eSpeak's sounds of one word as [(phone, nasal)]: no stress marks, a long consonant twice."""
    out = []
    for t in tokens:
        t = unicodedata.normalize("NFC", t)
        for mark in ("ˈ", "ˌ", "ʲ", "+", "ʼ"):
            t = t.replace(mark, "")
        if not t:
            continue
        half = len(t) // 2
        if len(t) > 1 and len(t) % 2 == 0 and t[:half] == t[half:]:
            out += _canon([t[:half], t[:half]], english)
            continue
        nasal = 0
        if "\u0303" in unicodedata.normalize("NFD", t):
            nasal = 1
            t = unicodedata.normalize("NFC", unicodedata.normalize("NFD", t).replace("\u0303", ""))
        extra = []
        if not english and t.endswith("ʰχ") and t not in _INDIC_SPLIT:
            t, extra = t[:-2], [("ɦ", 0)]
        if not english and t in _INDIC_SPLIT:
            out += [(x, nasal if k == 0 else 0) for k, x in enumerate(_INDIC_SPLIT[t])] + extra
            continue
        if english:
            if t in _ENGLISH_SPLIT:
                out += [(p, 0) for p in _ENGLISH_SPLIT[t]]
                continue
            t = _ENGLISH_SOUNDS.get(t, t)
            if t is None:
                continue
        else:
            t = _INDIC.get(t, t)
        if t.endswith("ː") and len(t) > 1 and t[:-1].rstrip("ʰʱ") not in "aeiouəɛɔɪʊæɐɨʉɯ":
            base = t[:-1] if english else _INDIC.get(t[:-1], t[:-1])
            out += [(base, 0), (base, 0)]
            continue
        out.append((t, nasal))
        out += extra
    return [(p, n) for p, n in ((PHONE_MAP.get(p, p), n) for p, n in out) if p is not None]


@functools.lru_cache(maxsize=4096)
def _espeak(word, voice):
    said = _SWITCH.sub(" ", espeakcli.ipa(word, voice))
    return tuple(_canon([t for t in said.replace("_", " ").split() if t], english=voice == "en-us"))


# ---- Marathi: Epitran's data/map/mar-Deva.csv and data/post/mar-Deva.txt, and what the project makes of the result ----

def _nfd(text):
    return unicodedata.normalize("NFD", text)


_MR = {_nfd(letter): _nfd(sounds) for letter, _, sounds in (pair.partition("=") for pair in (
    "ँ=\u0303 ्=् क=kə ख=kʰə ग=ɡə घ=ɡ\u0324ə ङ=ŋə ह=ɦə च=t\u0361ɕə छ=t\u0361ɕʰə ज=d\u0361ʑə झ=d\u0361ʑ\u0324ə ञ=ɲə य=jə श=ɕə ट=ʈə ठ=ʈʰə ड=ɖə ढ=ɖ\u0324ə ण=ɳə "
    "र=rə ळ=ɭə ष=ʂə त=tə थ=tʰə द=də ध=d\u0324ə न=nə ल=lə स=sə प=pə फ=pʰə ब=bə भ=b\u0324ə म=mə व=və क़=qə ख़=xə ग़=ɣə ज़=zə झ़=ʑə फ़=fə ड़=ɽə ढ़=ɽ\u0325ə "
    "क्ष=kɕə ज्ञ=ɡɲə अ=a आ=<aː ा=aː इ=<i ि=i ई=<iː ी=iː उ=<u ु=u ऊ=<uː ू=uː ऋ=<r\u0329 ृ=r\u0329 ॠ=<r\u0329ː ॄ=r\u0329ː ऌ=<l\u0329 ॢ=l\u0329 ॡ=<l\u0329ː ॣ=l\u0329ː "
    "ए=<e े=e ऐ=<æː ै=æː ओ=<o ो=o औ=<ɔː ौ=ɔː अं=<N ं=N अः=<əh ः=əh").split())}
_MR_LETTERS = re.compile("|".join(sorted(_MR, key=len, reverse=True)) + "|.", re.DOTALL)
_V = "(?:ə|a|aː|i|iː|u|uː|e|æː|o|ɔː|r\u0329)"
_C = _nfd("(?:k|kʰ|ɡ|ɡ\u0324|ŋ|t\u0361ʃ|t\u0361ʃʰ|d\u0361ʒ|d\u0361ʒ\u0324|ɲ|ʈ|ʈʰ|ɖ|ɖ\u0324|ɳ|t|tʰ|d|d\u0324|n|p|pʰ|b|b\u0324|m|j|r|l|v|ʃ|ʂ|s|ɦ|q|x|ɣ|z|ʒ|f|ɽ|ɽ\u0324)")
_MR_RULES = [(re.compile(rule), said) for rule, said in (
    (f"({_V}{_C})ə($)", r"\1\2"),
    (f"ə({_V})", r"\1"),
    ("<", ""),
    ("(ə(?:a|i|u|æ|ɔ))ː", r"\1"),
    (f"({_V}N?{_C})ə({_C}{_V})", r"\1\2"),
    ("ə\u094d", ""),
    ("N(p|pʰ|b|b\u0324|m)", r"m\1"),
    ("N(k|kʰ|ɡ|ɡ\u0324|ŋ)", r"ŋ\1"),
    ("N(t\u0361ʃ|t\u0361ʃʰ|d\u0361ʒ|d\u0361ʒ\u0324|ɲ)", r"ɲ\1"),
    ("N", "n"))]
_MR_SEGMENT = re.compile("[td]\u0361.[ʰ\u0324]?|[a-zɐ-ʯæŋẽĩũɦ][ʰ\u0324\u0329\u0325\u0303]*ː?|.", re.DOTALL)
# English vowels and marks that Epitran leaves as they are; None: no sound
_MR_RAW = {"\u0949": "ɔ", "\u0911": "ɔ", "\u0945": "æ", "\u090d": "æ", "\u0946": "e", "\u0912": "o", "\u094a": "o", "\u0955": "æ", "\u090e": "e"}
_MR_SAID = {"ts": "tʃ", "dz": "dʒ", "tsʰ": "tʃʰ", "r": "ɾ", "æː": "æ", "ɽ\u0325": "ɽ"}


def _epitran(word):
    """The segments of Epitran's trans_list."""
    said = "".join(_MR.get(m.group(), m.group()) for m in _MR_LETTERS.finditer(_nfd(word)))
    for rule, new in _MR_RULES:
        said = rule.sub(new, said)
    return _MR_SEGMENT.findall(unicodedata.normalize("NFC", said))


@functools.lru_cache(maxsize=4096)
def _marathi(word):
    out = []
    for seg in _epitran(word):
        if seg in _MR_RAW:
            if out and out[-1] == "ə":  # a vowel sign in place of the schwa
                out[-1] = _MR_RAW[seg]
            else:
                out.append(_MR_RAW[seg])
        elif seg == "\u0303" and out:  # a nasal long vowel
            out[-1] += seg
        elif seg != "ː" and not "\u0900" <= seg[0] < "\u0980":
            seg = _nfd(seg).replace("\u0361", "")
            breathy = "\u0324" in seg
            seg = unicodedata.normalize("NFC", seg.replace("\u0324", "")).replace("dʑ", "dʒ").replace("tɕ", "tʃ")
            out.append(_MR_SAID.get(seg, seg) + ("ʱ" if breathy else ""))
    return tuple(_canon(out))


# ---- Manipuri: Meetei Mayek as Devanagari, for the Hindi rules ----

_MM = {**dict(zip("ꯀꯁꯂꯃꯄꯅꯆꯇꯈꯉꯊꯋꯌꯍꯐꯒꯓꯔꯕꯖꯗꯘꯙꯚ", "कसलमपनचतखङथवयहफगझरबजदघधभ")),
       **dict(zip("ꯛꯜꯝꯞꯟꯠꯡꯢ", ["क्", "ल्", "म्", "प्", "न्", "त्", "ङ्", "इ"])),
       **dict(zip("ꯣꯤꯥꯦꯧꯨꯩ", "ोिाेौुै")), "ꯑ": "अ", "ꯎ": "उ", "ꯏ": "ई", "ꯪ": "ं", "꯭": "्", "꯬": ""}
_MM_VOWELS = {"ो": "ओ", "ि": "इ", "ा": "आ", "े": "ए", "ौ": "औ", "ु": "उ", "ै": "ऐ"}


def _devanagari(word):
    out = []
    for ch in word:
        said = _MM.get(ch, ch)
        if ch in "ꯣꯤꯥꯦꯧꯨꯩ" and out and out[-1] == "अ":
            out[-1] = _MM_VOWELS[said]
        elif said:
            out.append(said)
    return "".join(out)


@functools.lru_cache(maxsize=4096)
def _hindi(word, language):
    phones = hindi._word_phones(_devanagari(word) if language == "mni" else word, [])
    return tuple((PHONE_MAP.get(p, p), n) for p, n in phones)


# ---- text ----

_ADDRESS = re.compile(r"(?<![\w@.])(?:https?://\S+|www\.\S+|[\w.+-]+@[\w-]+(?:\.[\w-]+)+|[a-z][\w-]*(?:\.[\w-]+)*\.(?:in|com|org|net|info|io|app|dev|tv|co|gov|edu)\b(?:/\S*)?)",
                      re.IGNORECASE | re.ASCII)
_PLAIN = {"ł": "l", "đ": "d", "ø": "o", "æ": "ae", "œ": "oe", "ß": "ss", "ı": "i", "ð": "d", "þ": "th"}
_MONTHS = "January February March April May June July August September October November December".split()
_UNITS = {"km": "kilometre", "kg": "kilogram", "cm": "centimetre", "mm": "millimetre", "ml": "millilitre", "mg": "milligram", "gb": "gigabyte",
          "mb": "megabyte", "kb": "kilobyte", "km/h": "kilometre per hour", "°c": "degree Celsius", "°f": "degree Fahrenheit", "°": "degree"}
_MONEY = {"$": "dollar", "€": "euro", "£": "pound"}
_NUMBER = r"\d+(?:,\d{2,3})*(?:\.\d+)?"
_MONEY_FIRST = re.compile(rf"(₹|\bRs\.?|\bINR|[$€£])\s?({_NUMBER})(?![\d.,]*\d)")
_ORDINALS = {"one": "first", "two": "second", "three": "third", "five": "fifth", "eight": "eighth", "nine": "ninth", "twelve": "twelfth"}
_ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
_TENS = "- - twenty thirty forty fifty sixty seventy eighty ninety".split()


def _ordinal(match):
    """1st to 99th, an English word in any text."""
    n = int(match.group(1))
    if not 0 < n < 100:
        return match.group(1)
    head, last = (("", _ONES[n]) if n < 20 else ("", _TENS[n // 10]) if n % 10 == 0 else (_TENS[n // 10] + " ", _ONES[n % 10]))
    return head + (_ORDINALS.get(last) or (last[:-1] + "ie" if last.endswith("y") else last) + "th")


class Reader:
    """One language. `words`: point, minus, percent, rupees; `signs`: how signs are called in addresses and where they stand alone."""

    def __init__(self, language, voice, words, signs, letters):
        data = json.loads((HERE.parent / language / "data.json").read_text(encoding="utf-8"))
        self._language, self._id, self._voice = language, LANGUAGES.index(language), voice
        self._numbers, self._loans = data["numbers"], frozenset(data["english"])
        self._words, self._signs, self.LETTERS = words, signs, letters
        self._expand = True

    def frontend_fingerprint(self):
        return "tiny-voca-indic-30m/" + self._language

    def expand(self, on):
        """Settings > Reading text > Abbreviations: in full, or as written."""
        self._expand = on

    # numbers

    def number(self, n):
        """Lakhs and crores, as everywhere in India."""
        parts = []
        for size in (10 ** 7, 10 ** 5, 1000, 100):
            head, rest = divmod(n, size)
            if head:
                rows = self._numbers[str(size)]
                if head <= len(rows):
                    parts.append(rows[head - 1][1 if rest else 0])
                else:  # a hundred crores and more: "two crores" with their number in place of the two
                    parts.append(rows[1][1 if rest else 0].replace(self._numbers["units"][2], self.number(head), 1))
            n = rest
        if n or not parts:
            parts.append(self._numbers["units"][n])
        return " ".join(parts)

    def _whole(self, digits):
        if len(digits) > 12 or digits[0] == "0" and len(digits) > 1:
            return " ".join(self._numbers["units"][int(d)] for d in digits)
        return self.number(int(digits))

    def _amount(self, written):
        """1,50,000.25: the part after the point digit by digit."""
        whole, _, rest = written.replace(",", "").partition(".")
        said = self._whole(whole)
        return f"{said} {self._words['point']} " + " ".join(self._numbers["units"][int(d)] for d in rest) if rest else said

    def _beside(self, match, said):
        """A number in words; an ending written on it stays on it."""
        after = match.string[match.end():match.end() + 1]
        return f" {said}" + ("" if after and self._own(after) else " ")

    def _date(self, match):
        a, b, c = match.group(1, 2, 3)
        day, month, year = (c, b, a) if len(a) == 4 else (a, b, c)
        if not (1 <= int(month) <= 12 and 1 <= int(day) <= 31):
            return match.group()
        return f" {int(day)} {_MONTHS[int(month) - 1]} {year} "

    def _address(self, match):
        address = match.group()
        end = re.search(r"[.,;:!?)\"']*$", address).group()
        parts = re.findall(r"[^\W\d_]+|\d+|.", address[:len(address) - len(end)])
        return " " + " ".join(self._signs.get(p, p) for p in parts) + " " + end

    def _unit(self, match):
        return f"{match.group(1)} {_UNITS[match.group(2).lower()]} "

    def _in_words(self, text):
        text = _ADDRESS.sub(self._address, text)
        text = _MONEY_FIRST.sub(lambda m: f" {m.group(2)} {_MONEY.get(m.group(1)) or self._words['rupees']} ", text)
        text = re.sub(r"(?<![\d./-])(\d{1,2})([/.-])(\d{1,2})\2(\d{4})(?![\d/-]|\.\d)", lambda m: self._date(_Groups(m, 1, 3, 4)), text)
        text = re.sub(r"(?<![\d./-])(\d{4})-(\d{2})-(\d{2})(?![\d/-]|\.\d)", self._date, text)
        text = re.sub(r"(?<![\d:])(\d{1,2}):00(?![\d:])", r"\1", text)
        text = re.sub(r"(?<=\d):(?=\d)", " ", text)
        text = re.sub(r"(?<![\d.,])(\d{1,2})(?:st|nd|rd|th)\b", _ordinal, text, flags=re.IGNORECASE)
        if self._expand:
            text = re.sub(r"(\d)\s?(km/h|[kcm]m|[km]g|ml|[gmk]b|°[cf]?)(?![^\W_])", self._unit, text, flags=re.IGNORECASE)
        text = re.sub(r"(\d)\s?%", rf"\1 {self._words['percent']} ", text)
        text = re.sub(r"(?<![\w.,)-])[-−](?=\d)", f"{self._words['minus']} ", text)
        text = re.sub(r"(?<![\d.,])(\d+(?:\.\d+){2,})(?![\d,])", lambda m: f" {self._words['point']} ".join(m.group().split(".")), text)  # 1.5.3
        text = re.sub(rf"(?<![\d.,]){_NUMBER}(?![\d]|[.,]\d)", lambda m: self._beside(m, self._amount(m.group())), text)
        text = re.sub(r"\d+", lambda m: self._beside(m, self._whole(m.group())), text)
        return re.sub("[@%&=+#<>]", lambda m: f" {self._signs.get(m.group(), '')} ", text)

    # sounds

    def _own(self, c):
        return any(low <= ord(c) <= high for low, high in _BLOCKS[self._language])

    def _letter(self, c):
        """A Latin letter without its accent."""
        if c.isascii() or not c.isalpha() or ord(c) > 0x24F and not 0x1E00 <= ord(c) <= 0x1EFF:
            return c
        plain = "".join(b for b in unicodedata.normalize("NFKD", c) if b.isascii())
        return plain or _PLAIN.get(c.lower(), "")

    def _sounds(self, word):
        """[(sounds, language)] of a word, which may have parts in two alphabets."""
        for part in re.findall(r"[A-Za-z]+|[^A-Za-z]+", word):
            if part[0].isascii() and part[0].isalpha():
                yield _espeak(part, "en-us"), _ENGLISH
                continue
            part = "".join(c for c in part if self._own(c))
            if not part:
                continue
            if self._voice:
                said = _espeak(part, self._voice)
            else:
                said = _marathi(part) if self._language == "mr" else _hindi(part, self._language)
            yield said, _ENGLISH if part in self._loans else self._id

    def phonemize(self, text):
        text = "".join(self._letter(c) for c in unicodedata.normalize("NFC", text))
        text = unicodedata.normalize("NFC", self._in_words(text)).translate(_STRIP).replace("ॐ", "ओम्").replace("ॲ", "ऍ").replace("ऩ", "न")
        text = text.replace("ਕ਼", "ਕ")  # eSpeak would say the name of the dot
        text = "".join((_PUNCT_MAP[c] or " ") if c in _PUNCT_MAP else c for c in text if unicodedata.category(c) != "Cf")
        text = re.sub(r"(?<=\w)['’](?=\w)", "", text)
        text = re.sub(r"\.{3,}", "…", text)
        ids, stress, sentence = [_BOS], [0], 2 * self._id
        stress[0] = sentence
        for token in _TOKENS.findall(text):
            if token in PUNCTUATION:
                if ids[-1] != _IDS[token]:
                    ids.append(_IDS[token])
                    stress.append(sentence)
                continue
            said = [(_IDS[p], int(bool(nasal)) + 2 * language) for sounds, language in self._sounds(token) for p, nasal in sounds if p in _PHONES]
            if said and ids[-1] >= _FIRST_PHONE:
                ids.append(_SPACE)
                stress.append(sentence)
            ids += [i for i, _ in said]
            stress += [level for _, level in said]
        if not any(i >= _FIRST_PHONE for i in ids):
            raise NothingToPronounce(text)
        return SimpleNamespace(ids=[*ids, _EOS], stress=[*stress, sentence])


class _Groups:
    """A match with other groups in the places of 1, 2 and 3."""

    def __init__(self, match, *places):
        self._match, self._places = match, places

    def group(self, *places):
        return self._match.group(*(self._places[p - 1] for p in places)) if places else self._match.group()
