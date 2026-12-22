#!/usr/bin/env python3
"""Uzbek (Latin) text normalization for TTS.

Two modes:
  * normalize(text, mode="infer")  -> aggressive: expand numbers/dates/time/units
        to spoken Uzbek words (production input; kills number hallucination).
  * normalize(text, mode="train")  -> conservative: apostrophe canonicalization +
        Cyrillic->Latin + whitespace ONLY. Read-speech transcripts already spell
        numbers as words, so we must NOT rewrite them (would break text<->audio
        alignment). Digits, if any slip through, are still expanded as a safety net.

Apostrophes are unified to STRAIGHT QUOTE (U+0027), the dominant form in the
training corpus. Consistency is preferred over orthographic purity for byte-BPE.

The module uses only the Python standard library.
"""
import re
import unicodedata

APOSTROPHE = "'"  # U+0027 canonical
_APOS_VARIANTS = dict.fromkeys(
    [0x02BB, 0x2018, 0x2019, 0x02BC, 0x0060, 0x2032, 0x00B4, 0x2035, 0x055A, 0xFF07], APOSTROPHE
)

_CYR2LAT = {
    "а":"a","б":"b","в":"v","г":"g","д":"d","е":"e","ё":"yo","ж":"j","з":"z","и":"i",
    "й":"y","к":"k","л":"l","м":"m","н":"n","о":"o","п":"p","р":"r","с":"s","т":"t",
    "у":"u","ф":"f","х":"x","ц":"ts","ч":"ch","ш":"sh","щ":"sh","ъ":APOSTROPHE,"ь":"",
    "ы":"i","э":"e","ю":"yu","я":"ya","ў":"o"+APOSTROPHE,"қ":"q","ғ":"g"+APOSTROPHE,"ҳ":"h",
}

_ONES = ["", "bir","ikki","uch","to'rt","besh","olti","yetti","sakkiz","to'qqiz"]
_TENS = ["", "o'n","yigirma","o'ttiz","qirq","ellik","oltmish","yetmish","sakson","to'qson"]
_SCALE = [(10**9, "milliard"), (10**6, "million"), (10**3, "ming"), (100, "yuz")]

_ABBR = {
    "km":"kilometr","kg":"kilogramm","sm":"santimetr","mm":"millimetr","litr":"litr",
    "mln":"million","mlrd":"milliard","prof":"professor","dots":"dotsent",
    "soat":"soat","kun":"kun","yil":"yil","dona":"dona",
}
_MONTHS = ["", "yanvar","fevral","mart","aprel","may","iyun","iyul","avgust",
           "sentabr","oktabr","noyabr","dekabr"]

_ORD_SUFFIX = re.compile(r"\b(\d+)[-‐-―]?(?:inchi|nchi|chi)\b", re.IGNORECASE)
_ORDINAL_LAST = {
    "bir":"birinchi","ikki":"ikkinchi","uch":"uchinchi","to'rt":"to'rtinchi",
    "besh":"beshinchi","olti":"oltinchi","yetti":"yettinchi","sakkiz":"sakkizinchi",
    "to'qqiz":"to'qqizinchi","o'n":"o'ninchi","yigirma":"yigirmanchi","o'ttiz":"o'ttizinchi",
    "qirq":"qirqinchi","ellik":"ellikinchi","oltmish":"oltmishinchi","yetmish":"yetmishinchi",
    "sakson":"saksoninchi","to'qson":"to'qsoninchi","yuz":"yuzinchi","ming":"minginchi",
    "million":"millioninchi","milliard":"milliardinchi","nol":"nolinchi",
}


def _int_to_words(n: int) -> str:
    if n == 0:
        return "nol"
    if n < 0:
        return "minus " + _int_to_words(-n)
    parts = []
    for value, name in _SCALE:
        if n >= value:
            count, n = n // value, n % value
            if value == 100:
                parts.append(_int_to_words(count) + " yuz")   # 100 -> "bir yuz" (rasmiy/aniq)
            else:
                lead = _int_to_words(count)
                parts.append((lead + " " if not (value == 1000 and count == 1) else "") + name)
    if n >= 20:
        parts.append(_TENS[n // 10]); n %= 10
    elif n >= 10:
        parts.append(_TENS[1]); n -= 10
    if 0 < n < 10:
        parts.append(_ONES[n])
    return " ".join(p for p in parts if p).strip()


def _ordinal_words(n: int) -> str:
    w = _int_to_words(n).split()
    if not w:
        return "nolinchi"
    w[-1] = _ORDINAL_LAST.get(w[-1], w[-1] + "inchi")
    return " ".join(w)


def number_to_words(num_str: str) -> str:
    num_str = num_str.replace(" ", "").replace(" ", "")
    sign = ""
    if num_str.startswith("-"):
        sign, num_str = "minus ", num_str[1:]
    if re.fullmatch(r"\d+[.,]\d+", num_str):
        intp, frac = re.split(r"[.,]", num_str, 1)
        return sign + _int_to_words(int(intp)) + " butun " + " ".join(_int_to_words(int(d)) for d in frac)
    if num_str.isdigit():
        return sign + _int_to_words(int(num_str))
    return sign + num_str


def _expand_time(text):
    def repl(m):
        h, mn = int(m.group(1)), int(m.group(2))
        if mn == 0:
            return number_to_words(str(h))                       # 23:00 -> yigirma uch
        mnw = ("nol " + number_to_words(str(mn))) if mn < 10 else number_to_words(str(mn))
        return number_to_words(str(h)) + " " + mnw               # 15:05 -> o'n besh nol besh
    return re.sub(r"\b(\d{1,2}):(\d{2})\b", repl, text)


def _expand_dates(text):
    def repl(m):
        d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        mo_name = _MONTHS[mo] if 1 <= mo <= 12 else number_to_words(str(mo))
        return f"{number_to_words(str(d))} {mo_name} {number_to_words(str(y))}"
    return re.sub(r"\b(\d{1,2})[.\-/](\d{1,2})[.\-/](\d{4})\b", repl, text)


def _expand_ordinals(text):
    return _ORD_SUFFIX.sub(lambda m: _ordinal_words(int(m.group(1))), text)


def _expand_units(text):
    keys = sorted((re.escape(k) for k in _ABBR if k.isalnum()), key=len, reverse=True)
    if keys:
        text = re.sub(r"\b(" + "|".join(keys) + r")\b",
                      lambda m: _ABBR.get(m.group(0), m.group(0)), text)
    return text


def _expand_numbers(text):
    text = re.sub(r"(?<=\d)[  ](?=\d{3}\b)", "", text)  # join thousands separators
    text = re.sub(r"\b(\d+)-(?=[A-Za-zʻ'])",            # N-word ordinals: 2-qavat
                  lambda m: _ordinal_words(int(m.group(1))) + " ", text)
    return re.sub(r"\d+[.,]\d+|\d+", lambda m: number_to_words(m.group(0)), text)


def cyrillic_to_latin(text):
    out = []
    for ch in text:
        rep = _CYR2LAT.get(ch.lower())
        if rep is not None:
            out.append(rep.upper() if ch.isupper() and rep else rep)
        else:
            out.append(ch)
    return "".join(out)


def canonicalize_apostrophes(text):
    return text.translate(_APOS_VARIANTS)


# Loanwords/terms the TTS model mispronounces -> a phonetic respelling it says correctly
# (each entry verified via STT round-trip). Matched as stems, so inflected forms
# (dokumentatsiyani, ...da) are covered too. Grow this as new bad words turn up; alternatively
# prefer a native Uzbek word (hujjat, qo'llanma, ...). Most loanwords are fine and not listed.
_PRON_FIX = {
    "dokumentatsiya": "dokumyentatsiya",
}
def _fix_pronunciation(text):
    for bad, good in _PRON_FIX.items():
        text = re.sub(bad, good, text, flags=re.IGNORECASE)
    return text


def normalize(text: str, mode: str = "infer", to_lower: bool = False) -> str:
    """mode='infer' expands numbers/units; mode='train' keeps transcript verbatim
    except apostrophe/Cyrillic/whitespace canonicalization (+ stray-digit safety)."""
    if not text:
        return ""
    text = unicodedata.normalize("NFC", text)
    text = canonicalize_apostrophes(text)
    text = cyrillic_to_latin(text)
    if mode == "infer":
        text = _expand_dates(text)
        text = _expand_time(text)
        text = _expand_ordinals(text)
        text = _expand_units(text)
        text = _expand_numbers(text)
        text = _fix_pronunciation(text)
    else:  # train: only expand digits if any slipped in (rare in read-speech transcripts)
        if any(c.isdigit() for c in text):
            text = _expand_dates(text); text = _expand_ordinals(text); text = _expand_numbers(text)
    text = "".join(c for c in text if unicodedata.category(c)[0] != "C" or c in "\n\t")
    text = re.sub(r"[ \t]+", " ", text).strip()
    return text.lower() if to_lower else text


if __name__ == "__main__":
    import sys
    tests = [
        "Soat 14:30 da 2-qavatga 235 kishi keldi.",
        "1234 so'm, 5.5 km, 2024-yilda, 21-asr.",
        "Бухоро шаҳрига xush kelibsiz.",
        "general uning changalida — mol-mulki garovga qoʻyilgan o‘l",
    ]
    for t in (sys.argv[1:] or tests):
        print("INFER:", repr(normalize(t, "infer")))
        print("TRAIN:", repr(normalize(t, "train")))
        print()
