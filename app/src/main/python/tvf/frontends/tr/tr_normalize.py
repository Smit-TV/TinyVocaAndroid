"""Turkish text normalization shared by the corpus builder and the front end.

normalize(text):
* typographic quotes, apostrophes and dashes unified; zero-width / direction marks removed; spaces squeezed;
* the suffix apostrophe is dropped and the suffix joined (İstanbul'da -> İstanbulda, 1923'te -> bin dokuz yüz yirmi üçte),
  which is how eSpeak NG reads the word anyway;
* numbers written out in Turkish words:
  - thousands groups with dots (1.250.000) or spaces, decimal comma (3,5 -> üç virgül beş);
  - percent, which Turkish writes before the number (%25 -> yüzde yirmi beş; 25% too);
  - ordinals written "N." before a word (19. yüzyıl -> on dokuzuncu yüzyıl, 2. Dünya Savaşı -> ikinci Dünya Savaşı) and
    Roman numerals before a word (II. Mehmet -> ikinci Mehmet, XIX. yüzyıl -> on dokuzuncu yüzyıl);
  - dates 15.07.2016 and 15/07/2016 (on beş temmuz iki bin on altı), clock times 14:30 (on dört otuz);
  - every other number as a cardinal (bin, not "bir bin"; yüz, not "bir yüz");
* common abbreviations expanded (Dr. Prof. vb. vs. örn. yy. km kg TL ...).
Capitals are kept: eSpeak NG's Turkish voice reads acronyms (ABD, TBMM) letter by letter and lowercases with the Turkish
dotted/dotless I itself. lower_tr() is the Turkish-locale lowercasing used for matching.
"""
import re

_ONES = ["", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"]
_TENS = ["", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"]
_SCALES = [(10 ** 12, "trilyon"), (10 ** 9, "milyar"), (10 ** 6, "milyon"), (1000, "bin")]
_MONTHS = ["ocak", "şubat", "mart", "nisan", "mayıs", "haziran", "temmuz", "ağustos", "eylül", "ekim", "kasım", "aralık"]


def lower_tr(s):
    return s.replace("I", "ı").replace("İ", "i").lower()


def _below_1000(n):
    h, r = divmod(n, 100)
    parts = []
    if h:
        parts.append("yüz" if h == 1 else f"{_ONES[h]} yüz")
    if r:
        t, o = divmod(r, 10)
        if t:
            parts.append(_TENS[t])
        if o:
            parts.append(_ONES[o])
    return " ".join(parts)


def number_words(n):
    """Cardinal: 0 -> sıfır, 1000 -> bin, 1923 -> bin dokuz yüz yirmi üç, 2500000 -> iki milyon beş yüz bin."""
    if n == 0:
        return "sıfır"
    parts = []
    for value, name in _SCALES:
        if n >= value:
            q, n = divmod(n, value)
            parts.append(name if (q == 1 and value == 1000) else f"{number_words(q)} {name}")
    if n:
        parts.append(_below_1000(n))
    return " ".join(parts)


_HARMONY = {"a": "ı", "ı": "ı", "e": "i", "i": "i", "o": "u", "u": "u", "ö": "ü", "ü": "ü"}


def ordinal_words(n):
    """Ordinal: 1 -> birinci, 4 -> dördüncü, 6 -> altıncı, 19 -> on dokuzuncu, 100 -> yüzüncü."""
    words = number_words(n).split()
    last = words[-1]
    vowel = next(c for c in reversed(last) if c in _HARMONY)
    v = _HARMONY[vowel]
    if last == "dört":
        last = "dörd"
    words[-1] = last + (f"nc{v}" if last[-1] in _HARMONY else f"{v}nc{v}")
    return " ".join(words)


_ROMAN = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}


def _roman(s):
    total, prev = 0, 0
    for ch in reversed(s):
        v = _ROMAN[ch]
        total += -v if v < prev else v
        prev = max(prev, v)
    return total


_ABBR = [  # (pattern, replacement); applied before numbers
    (r"\bDr\.", "Doktor"), (r"\bProf\.", "Profesör"), (r"\bDoç\.", "Doçent"), (r"\bYrd\.", "Yardımcı"), (r"\bAv\.", "Avukat"),
    (r"\bOp\.", "Operatör"), (r"\bUzm\.", "Uzman"), (r"\bSn\.", "Sayın"), (r"\bvb\.", "ve benzeri"), (r"\bvs\.", "vesaire"),
    (r"\bvd\.", "ve diğerleri"), (r"\börn\.", "örneğin"), (r"\b[bB]kz\.", "bakınız"), (r"\bNo\.(?=\s*\d)", "numara"),
    (r"\byy\.", "yüzyıl"), (r"\bM\.\s?Ö\.", "milattan önce "), (r"\bM\.\s?S\.(?=\s*\d)", "milattan sonra "), (r"\bMÖ\b", "milattan önce"), (r"\bMS\b(?=\s*\d|\s+\w+\s+yüzyıl)", "milattan sonra"),
    (r"\bA\.Ş\.", "anonim şirketi"), (r"\bLtd\.\s*Şti\.", "limited şirketi"), (r"\bŞti\.", "şirketi"),
    (r"(?<=\d)\s*km²", " kilometrekare"), (r"(?<=\d)\s*m²", " metrekare"), (r"(?<=\d)\s*km\b", " kilometre"),
    (r"(?<=\d)\s*kg\b", " kilogram"), (r"(?<=\d)\s*cm\b", " santimetre"), (r"(?<=\d)\s*mm\b", " milimetre"),
    (r"(?<=\d)\s*m\b", " metre"), (r"(?<=\d)\s*gr?\b", " gram"), (r"(?<=\d)\s*TL\b(?!')", " Türk lirası"), (r"(?<=\d)\s*dk\b\.?", " dakika"), (r"(?<=\d)\s*sn\b\.?", " saniye"), (r"(?<=\d)\s*sa\b\.?", " saat"), (r"(?<=\d)\s*°C", " derece"),
    (r"(?<=\d)\s*°", " derece"), (r"(?<=\d)\s*\$", " dolar"), (r"(?<=\d)\s*€", " avro"), (r"\$\s*(?=\d)", ""),
]
_ABBR = [(re.compile(p), r) for p, r in _ABBR]
_DOLLAR_PRE = re.compile(r"\$\s*(\d(?:[\d.,]*\d)?)")
_EURO_PRE = re.compile(r"€\s*(\d(?:[\d.,]*\d)?)")

_QUOTES = str.maketrans({"’": "'", "‘": "'", "`": "'", "´": "'", "ʼ": "'", "“": '"', "”": '"', "„": '"', "«": '"', "»": '"',
                         "–": "-", "—": "-", "‐": "-", "​": None, "‌": None, "‍": None, "‎": None,
                         "‏": None, "﻿": None, "­": None, " ": " "})
_LETTER_NAMES = {"A": "a", "B": "be", "C": "ce", "Ç": "çe", "D": "de", "E": "e", "F": "fe", "G": "ge", "Ğ": "yumuşak ge",
                 "H": "he", "I": "ı", "İ": "i", "J": "je", "K": "ke", "L": "le", "M": "me", "N": "ne", "O": "o", "Ö": "ö",
                 "P": "pe", "R": "re", "S": "se", "Ş": "şe", "T": "te", "U": "u", "Ü": "ü", "V": "ve", "Y": "ye", "Z": "ze",
                 "Q": "kü", "W": "ve", "X": "iks"}
_ACRONYM_WORDS = {"FIFA": "Fifa", "UNESCO": "Ünesko", "UNICEF": "Ünisef", "COVID": "Kovid", "WIFI": "vayfay", "Wi-Fi": "vayfay"}
_ACRONYM_WORD = re.compile(r"\b(" + "|".join(map(re.escape, _ACRONYM_WORDS)) + r")(?=\b|')")
_ACRONYM_SUFFIX = re.compile(r"\b([A-ZÇĞİÖŞÜ]{2,6})'([a-zçğıöşü]+)")
_TR_VOWELS = set("AEIİOÖUÜ")


def _acronym(m):
    """ABD'nin -> a be denin (spelled, suffix on the last letter name); NATO'ya -> Natoya (read as a word when it has two
    vowels and does not end in two consonants)."""
    word, suffix = m.group(1), m.group(2)
    if sum(c in _TR_VOWELS for c in word) >= 2 and not (word[-1] not in _TR_VOWELS and word[-2] not in _TR_VOWELS):
        return word[0] + word[1:].replace("I", "ı").replace("İ", "i").lower() + suffix
    names = [_LETTER_NAMES.get(c, c.lower()) for c in word]
    return " ".join(names[:-1] + [names[-1] + suffix])


_APOS = re.compile(r"(?<=[\wçğıöşüÇĞİÖŞÜâîûÂÎÛ])'(?=[a-zçğıöşüâîû])")
_DATE = re.compile(r"\b(\d{1,2})[./](\d{1,2})[./](\d{4})\b")
_TIME = re.compile(r"\b([01]?\d|2[0-3])[:.]([0-5]\d)(?!\d)(?![.,:]\d)")
_GROUPED = re.compile(r"\b\d{1,3}(?:\.\d{3})+(?!\.?\d)")
_SPACE_GROUPED = re.compile(r"\b\d{1,3}(?: \d{3})+\b")
_PERCENT_PRE = re.compile(r"%\s*(\d+(?:,\d+)?)")
_PERCENT_POST = re.compile(r"(\d+(?:,\d+)?)\s*%")
_DECIMAL = re.compile(r"(\d+),(\d+)")
_ORDINAL = re.compile(r"(?<![\d.,])(\d{1,3})\.(?=\s+([^\W\d_]+))")
_ROMAN_ORD = re.compile(r"\b([IVXLC]{1,6})\.(?=\s+[^\W\d_])")
_DOT_DECIMAL = re.compile(r"(\d+)\.(\d+)")
_NUMBER = re.compile(r"\d+")
_ROMAN_NAME = re.compile(r"\b([A-ZÇĞİÖŞÜ][a-zçğıöşü]+) (X{0,3}(?:IX|IV|V?I{0,3}))(?=\b|')(?!\.)")
_YEAR_RANGE = re.compile(r"\b(\d{3,4})\s*[-–]\s*(\d{3,4})\b")
_RANGE = re.compile(r"(?<=\d)\s*[-–]\s*(?=\d)")
_NEGATIVE = re.compile(r"(?:(?<=^)|(?<=[\s(]))-(?=\d)")
_LEADING_ZERO = re.compile(r"\b0+(?=\d)")
_FRACTION = re.compile(r"(?<![\d/])(\d{1,3})/(\d{1,3})(?![\d/])")
_LOC_VOICELESS = set("çfhkpsşt")


def _locative(word):
    """dört -> dörtte, iki -> ikide, altı -> altıda (Turkish -DA)."""
    v = next(c for c in reversed(word) if c in _HARMONY)
    return word + ("t" if word[-1] in _LOC_VOICELESS else "d") + ("e" if v in "eiöü" else "a")


def _fraction(m):
    """3/4 -> dörtte üç, 1/2 -> ikide bir (denominator in the locative, then the numerator)."""
    a, b = int(m.group(1)), int(m.group(2))
    if b == 0 or a == 0:
        return m.group(0)
    return f"{_locative(number_words(b))} {number_words(a)}"


def _ordinal(m):
    n, nxt = int(m.group(1)), m.group(2)
    if nxt[0].isupper() and n >= 100:   # probably a number ending a sentence
        return m.group(0)
    return ordinal_words(n) if n else m.group(0)


def _roman_ord(m):
    s = m.group(1)
    if not re.fullmatch(r"C{0,3}(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})", s):
        return m.group(0)
    n = _roman(s)
    return ordinal_words(n) if 0 < n < 400 else m.group(0)


def _date(m):
    d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if 1 <= d <= 31 and 1 <= mo <= 12:
        return f"{number_words(d)} {_MONTHS[mo - 1]} {number_words(y)}"
    return m.group(0)


def _decimal(m):
    frac = m.group(2)
    lead = "sıfır " * (len(frac) - len(frac.lstrip("0"))) if len(frac) > 1 else ""
    return f"{number_words(int(m.group(1)))} virgül {lead}{number_words(int(frac))}"


def _roman_name(m):
    r = m.group(2)
    if len(r) < 2:   # "Karl V", "Plan X": too ambiguous
        return m.group(0)
    return f"{m.group(1)} {number_words(_roman(r))}"   # Apple II, Liga II, Age of Empires II: read as a cardinal


def numbers_to_words(text):
    text = _DATE.sub(_date, text)
    text = _GROUPED.sub(lambda m: m.group().replace(".", ""), text)
    text = _TIME.sub(lambda m: number_words(int(m.group(1))) + ("" if m.group(2) == "00" else " " + number_words(int(m.group(2)))), text)   # tr-2: 12:00'de -> on ikide
    text = _SPACE_GROUPED.sub(lambda m: m.group().replace(" ", ""), text)
    text = _PERCENT_PRE.sub(lambda m: f"yüzde {m.group(1)}", text)
    text = _PERCENT_POST.sub(lambda m: f"yüzde {m.group(1)}", text)
    text = _ROMAN_ORD.sub(_roman_ord, text)
    text = _ORDINAL.sub(_ordinal, text)
    text = _DECIMAL.sub(_decimal, text)
    text = _FRACTION.sub(_fraction, text)
    text = _YEAR_RANGE.sub(r"\1, \2", text)            # tr-2: 1990-1995 -> two numbers with a short pause
    text = _RANGE.sub(" ", text)                       # tr-2: 3-4 kişi -> üç dört kişi
    text = _NEGATIVE.sub("eksi ", text)                # tr-2: -5 derece -> eksi beş derece
    text = _LEADING_ZERO.sub(lambda m: "sıfır " * len(m.group()), text)   # tr-2: 0532 -> sıfır beş yüz otuz iki
    text = _DOT_DECIMAL.sub(lambda m: f"{number_words(int(m.group(1)))} nokta {number_words(int(m.group(2)))}", text)
    return _NUMBER.sub(lambda m: number_words(int(m.group())) if len(m.group()) <= 15 else " ", text)


def normalize(text):
    text = text.translate(_QUOTES)
    text = re.sub(r"(?<=\d)(?=[A-Za-z]\b)", " ", text)   # tr-2: 802.11a -> ... on bir a (a suffix would have an apostrophe)
    text = _DOLLAR_PRE.sub(lambda m: f"{m.group(1)} dolar", text)
    text = _EURO_PRE.sub(lambda m: f"{m.group(1)} avro", text)
    for p, r in _ABBR:
        text = p.sub(r, text)
    text = _ACRONYM_WORD.sub(lambda m: _ACRONYM_WORDS[m.group(1)], text)
    text = _ROMAN_NAME.sub(_roman_name, text)          # tr-2: Apple II -> Apple iki (prefixed II. Mehmet stays ikinci)
    text = _ACRONYM_SUFFIX.sub(_acronym, text)
    text = _APOS.sub("", text)
    text = numbers_to_words(text)
    text = re.sub(r"\bdört(?=[aeıioöuü])", "dörd", text)   # tr-2: 34'ünün -> otuz dördünün (t -> d before a vowel suffix)
    text = re.sub(r"(?<=\w)'(?=\w)", "", text)
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)
    return " ".join(text.split())
