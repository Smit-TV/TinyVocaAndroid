"""Tiny Voca Fast for Android: written Thai as Thai that can be said: numbers, dates, times, prices, units, abbreviations, Latin words. From Xajja
TTS (Eggchad; Apache-2.0), code/tinyfront/src/normalize.rs, in Python. Each step is a scanner: a function takes the text and a position and gives
the end of what it reads, or None. Changed: a number of up to 18 digits is an amount (there 12), and abbreviations can be left as written."""
import math

from . import latin

WB = "\u200b"  # the word boundary inside normalized text
_NS, _NE = "\ue000", "\ue001"  # start and end of a number while rewriting, never in the output
_HIDE = 0xE100  # _HIDE + its code: a letter of a Latin word that latin.py will read
MOST_DIGITS = 18
_DIGITS = "ศูนย์ หนึ่ง สอง สาม สี่ ห้า หก เจ็ด แปด เก้า".split()
_MONTHS = (
    'ม.ค.=มกราคม;ก.พ.=กุมภาพันธ์;มี.ค.=มีนาคม;เม.ย.=เมษายน;พ.ค.=พฤษภาคม;มิ.ย.=มิถุนายน;ก.ค.=กรกฎาคม;ส.ค.=สิงหาคม;ก.ย.=กันยายน;ต.ค.=ตุลาคม;'
    'พ.ย.=พฤศจิกายน;ธ.ค.=ธันวาคม')
_THAI = (
    'ก=กอ;ข=ขอ;ฃ=ขอ;ค=คอ;ฅ=คอ;ฆ=คอ;ง=งอ;จ=จอ;ฉ=ฉอ;ช=ชอ;ซ=ซอ;ฌ=ชอ;ญ=ยอ;ฎ=ดอ;ฏ=ตอ;ฐ=ถอ;ฑ=ทอ;ฒ=ทอ;ณ=นอ;ด=ดอ;ต=ตอ;ถ=ถอ;ท=ทอ;ธ=ทอ;น=นอ;บ=บอ;ป=ปอ;ผ=ผอ;'
    'ฝ=ฝอ;พ=พอ;ฟ=ฟอ;ภ=พอ;ม=มอ;ย=ยอ;ร=รอ;ล=ลอ;ว=วอ;ศ=สอ;ษ=สอ;ส=สอ;ห=หอ;ฬ=ลอ;อ=ออ;ฮ=ฮอ;ฤ=รึ;ฦ=ลึ')
_LATIN = (
    'A=เอ;B=บี;C=ซี;D=ดี;E=อี;F=เอฟ;G=จี;H=เอช;I=ไอ;J=เจ;K=เค;L=แอล;M=เอ็ม;N=เอ็น;O=โอ;P=พี;Q=คิว;R=อาร์;S=เอส;T=ที;U=ยู;V=วี;W=ดับเบิลยู;'
    'X=เอ็กซ์;Y=วาย;Z=แซด')
_ABBREVIATIONS = (
    'พ.ศ.=พุทธศักราช;ค.ศ.=คริสต์ศักราช;ก.ท.ม.=กรุงเทพมหานคร;กทม.=กรุงเทพมหานคร;จ.=จังหวัด;ต.=ตำบล;ถ.=ถนน;ซ.=ซอย;น.ส.=นางสาว;นส.=นางสาว;'
    'ด.ช.=เด็กชาย;ด.ญ.=เด็กหญิง;ดร.=ด็อกเตอร์;ผศ.=ผู้ช่วยศาสตราจารย์;รศ.=รองศาสตราจารย์;นพ.=นายแพทย์;พญ.=แพทย์หญิง;ร.ร.=โรงเรียน;รร.=โรงเรียน;'
    'ร.พ.=โรงพยาบาล;รพ.=โรงพยาบาล;บจก.=บริษัทจำกัด;บมจ.=บริษัทมหาชนจำกัด;พล.อ.=พลเอก;พล.ท.=พลโท;พล.ต.=พลตรี;พ.อ.=พันเอก;พ.ท.=พันโท;พ.ต.=พันตรี;'
    'ร.อ.=ร้อยเอก;ร.ท.=ร้อยโท;ร.ต.=ร้อยตรี;พล.ต.อ.=พลตำรวจเอก;พล.ต.ท.=พลตำรวจโท;พล.ต.ต.=พลตำรวจตรี;พ.ต.อ.=พันตำรวจเอก;พ.ต.ท.=พันตำรวจโท;'
    'พ.ต.ต.=พันตำรวจตรี;พล.อ.อ.=พลอากาศเอก;พล.อ.ท.=พลอากาศโท;พล.อ.ต.=พลอากาศตรี;พล.ร.อ.=พลเรือเอก;พล.ร.ท.=พลเรือโท;พล.ร.ต.=พลเรือตรี;'
    'ร.ต.อ.=ร้อยตำรวจเอก;ร.ต.ท.=ร้อยตำรวจโท;ร.ต.ต.=ร้อยตำรวจตรี;ม.จ.=หม่อมเจ้า;ม.ร.ว.=หม่อมราชวงศ์;ม.ล.=หม่อมหลวง;กม.=กิโลเมตร;ซม.=เซนติเมตร;'
    'มม.=มิลลิเมตร;กก.=กิโลกรัม;มก.=มิลลิกรัม;มล.=มิลลิลิตร;ตร.ม.=ตารางเมตร;ตร.กม.=ตารางกิโลเมตร;ตร.ว.=ตารางวา;ลบ.ม.=ลูกบาศก์เมตร;ชม.=ชั่วโมง;'
    'โทร.=โทร;น.ส.พ.=หนังสือพิมพ์;นสพ.=หนังสือพิมพ์;น.พ.=นายแพทย์;พ.ญ.=แพทย์หญิง;ทพ.=ทันตแพทย์;ทพญ.=ทันตแพทย์หญิง;ภก.=เภสัชกร;ภญ.=เภสัชกรหญิง;'
    'อ.ดร.=อาจารย์ด็อกเตอร์;จ.ส.อ.=จ่าสิบเอก;จ.ส.ท.=จ่าสิบโท;จ.ส.ต.=จ่าสิบตรี;ส.ต.อ.=สิบตำรวจเอก;ส.ต.ท.=สิบตำรวจโท;ส.ต.ต.=สิบตำรวจตรี;'
    'ด.ต.=ดาบตำรวจ;พ.จ.อ.=พันจ่าเอก')
_TITLES = (
    'รศ=รองศาสตราจารย์;ผศ=ผู้ช่วยศาสตราจารย์;ดร=ด็อกเตอร์;นพ=นายแพทย์;พญ=แพทย์หญิง;ศ=ศาสตราจารย์')
_WEEKDAYS = (
    'จ=จันทร์;อ=อังคาร;พ=พุธ;พฤ=พฤหัส;ศ=ศุกร์;ส=เสาร์;อา=อาทิตย์')
_ACRONYMS = (
    'สว|สส|สนช|สสส|รมว|รมต|ผบ|รฟท|กบข|กค|ทบ|ทอ|ทร|อย')
_UNITS = (
    'km/h=กิโลเมตรต่อชั่วโมง;กม./ชม.=กิโลเมตรต่อชั่วโมง;km=กิโลเมตร;cm=เซนติเมตร;mm=มิลลิเมตร;m=เมตร;kg=กิโลกรัม;g=กรัม;mg=มิลลิกรัม;'
    'ml=มิลลิลิตร;l=ลิตร;L=ลิตร;ม.=เมตร;ล.=ลิตร;°C=องศาเซลเซียส;°F=องศาฟาเรนไฮต์;°=องศา;%=เปอร์เซ็นต์;KB=กิโลไบต์;MB=เมกะไบต์;GB=กิกะไบต์;'
    'TB=เทราไบต์;W=วัตต์;kW=กิโลวัตต์;kWh=กิโลวัตต์ชั่วโมง;V=โวลต์;Hz=เฮิรตซ์;กม=กิโลเมตร;กก=กิโลกรัม;ซม=เซนติเมตร;มม=มิลลิเมตร;มล=มิลลิลิตร;'
    'มก=มิลลิกรัม;ชม=ชั่วโมง;ตรม=ตารางเมตร;ตรม.=ตารางเมตร;ตร.ม=ตารางเมตร;ตรว=ตารางวา;ตรว.=ตารางวา;ตร.ว=ตารางวา')
_CURRENCY = (
    '฿=บาท;$=ดอลลาร์;€=ยูโร;£=ปอนด์;¥=เยน;THB=บาท;USD=ดอลลาร์;EUR=ยูโร')
_SIGNS = (
    '&=และ;+=บวก;×=คูณ;@=แอท')
_MAGNITUDES = (
    'ร้อย|พัน|หมื่น|แสน|ล้าน')
_COUNTED = (
    'บาท|สตางค์|คน|ปี|เดือน|วัน|ชั่วโมง|นาที|วินาที|ครั้ง|ตัว|เรื่อง|แห่ง|ชิ้น|หลัง|คัน|เล่ม|ใบ|นาฬิกา|เปอร์เซ็นต์|จุด|กิโล|เซน|มิลลิ|เมตร|กรัม|'
    'ลิตร|ไร่|ตาราง|องศา|ดอลลาร์|ยูโร|ปอนด์|เยน|โมง|ทุ่ม|ถ้วย|ช้อน|ขวบ|กล่อง|ขวด|สัปดาห์|รอบ|นิ้ว|แก้ว|เครื่อง|ราย|คู่|ท่าน|หน้า|ร้อย|พัน|หมื่น|'
    'แสน|ล้าน')
_DAYS = (
    'จันทร์|อังคาร|พุธ|พฤหัสบดี|พฤหัส|ศุกร์|เสาร์|อาทิตย์')


def _pairs(table):
    return [entry.split("=", 1) for entry in table.split(";")]


# "%" and "=" are no keys here, so that the first "=" always parts a key from its words
_MONTHS, _THAI, _LATIN, _ABBREVIATIONS, _TITLES, _WEEKDAYS, _UNITS, _CURRENCY, _SIGNS = map(
    _pairs, (_MONTHS, _THAI, _LATIN, _ABBREVIATIONS, _TITLES, _WEEKDAYS, _UNITS, _CURRENCY, _SIGNS))
_SHORT = _MONTHS + _ABBREVIATIONS
_SHORT_NAME, _TITLE, _THAI_LETTER, _LATIN_LETTER, _SIGN = map(dict, (_SHORT, _TITLES, _THAI, _LATIN, _SIGNS))
_MEASURES = _UNITS + [p for p in _SHORT if p[1].endswith(("เมตร", "กรัม", "ลิตร", "วา", "ชั่วโมง"))]
_LONG_SHORT = [p for p in _SHORT if p[0].count(".") > 1]
expand = True


class Refusal(ValueError):
    """The text can be read in more than one way, or in none."""


def _no(kind, s):
    raise Refusal(kind, "".join(chr(ord(c) - _HIDE) if hidden(c) else c for c in s if c not in (WB, _NS, _NE)))


def _set(*ranges):
    return frozenset(c for r in ranges for c in (r if len(r) != 3 or r[1] != "-" else map(chr, range(ord(r[0]), ord(r[2]) + 1))))


_CONSONANT, _TONE = _set("ก-ฮ"), _set("่-๋")
_SIGN_OF = _set("ะ-ู", "็-์")
_TH = _set("ก-ฮ", "ะ-ู", "็-์", "เ-ๅ")
_ABOVE = _set("ิ-ู", "ั")
_TH_DOT, _ANY_TH_DOT = _TH | {"."}, _set("ก-๎", ".")
_AL = _set("a-z", "A-Z")
_NAME = _AL | _set("0-9", "_-")
_DASH2, _DASH3 = frozenset("-–"), frozenset("-–—")
_PUNCT, _GAP = frozenset(",.?!;:—"), frozenset(" " + WB)
_d, _sp = str.isdecimal, str.isspace


def hidden(c):
    return _HIDE <= ord(c) < _HIDE + 128


def c(s, i):
    return s[i] if i < len(s) else "\0"


def _p(s, i):
    return s[i - 1] if i > 0 else "\0"


def _run(s, i, letters):
    n = len(s)
    while i < n and s[i] in letters:
        i += 1
    return i


def _run_d(s, i):
    n = len(s)
    while i < n and s[i].isdecimal():
        i += 1
    return i


def _ws(s, i):
    n = len(s)
    while i < n and s[i].isspace():
        i += 1
    return i


def _ws1(s, i):
    return i + (i < len(s) and s[i].isspace())


def _digs(s, i, low, high):
    """The end of a number of `low` to `high` digits"""
    e = _run_d(s, i)
    return e if low <= e - i <= high else None


def _at(s, i, word):
    return i + len(word) if s.startswith(word, i) else None


def _one(s, i, words):
    return next((i + len(w) for w in words if s.startswith(w, i)), None)


def _words(alternatives):
    return tuple(alternatives.split("|"))


_ACRONYMS, _MAGNITUDES, _COUNTED, _DAYS = map(_words, (_ACRONYMS, _MAGNITUDES, _COUNTED, _DAYS))


def _keys(table, s, i):
    """(end, words) of the keys found at i, longest first"""
    if i >= len(s):
        return []
    return sorted(((i + len(k), v) for k, v in table if s.startswith(k, i)), key=lambda x: -x[0])


def _abbr(s, i, letters):
    """An abbreviation goes on here: one to four letters and a stop"""
    e = _run(s, i, letters)
    return 1 <= e - i <= 4 and c(s, e) == "."


def _num(s, i, whole=False):
    """The ends of the number at i, in the order in which a regular expression tries them; with `whole` those where it cannot go on"""
    r = _run_d(s, i)
    if r == i:
        return []
    out = []
    if r - i <= 3:
        j, groups = r, []
        while c(s, j) == "," and all(_d(c(s, j + k)) for k in (1, 2, 3)):
            j += 4
            groups.append(j)
        for e in reversed(groups):
            if c(s, e) == ".":
                out += range(_run_d(s, e + 1), e + 1, -1)
            out.append(e)
            if whole:
                break  # after an earlier group comes a comma, so the number goes on
    j = r
    while c(s, j) == "." and _d(c(s, j + 1)):
        j = _run_d(s, j + 1)
    out += [k for k in range(j, i, -1) if _d(s[k - 1])]
    return [k for k in out if not _d(c(s, k + (c(s, k) == ".")))] if whole and not (r - i <= 3 and c(s, r) == ",") else (
        [k for n, k in enumerate(out) if n < len(out) - (j - i) or not _d(c(s, k + (c(s, k) == ".")))] if whole else out)


def _mags(s, i):
    out = []
    while (i := _one(s, i, _MAGNITUDES)) is not None:
        out.append(i)
    return out[::-1]


def _dash(s, i, of=_DASH3):
    j = _ws1(s, i)
    return _ws1(s, j + 1) if c(s, j) in of else None


def _hyphen(s, i):
    return _dash(s, i, _DASH2)


def _to(s, i):
    """A dash or ถึง"""
    j = _dash(s, i)
    if j is None:
        j = _at(s, _ws(s, i), "ถึง")
        return j if j is None else _ws(s, j)
    return j


def _oclock(s, i):
    j = _ws(s, i)
    if c(s, j) != "น":
        return None
    if c(s, j + 1) == ".":
        return None if _abbr(s, j + 2, _CONSONANT) else j + 2
    return _at(s, j, "นาฬิกา") or (None if c(s, j + 1) in _TH else j + 1)


def _month(s, i):
    return next((e for a, b in _MONTHS for e in (_at(s, i, a) or _at(s, i, b),) if e), None)


def _counted(s, i):
    """The end of a word that is counted, or of a month"""
    for w in _COUNTED:
        e = _at(s, i, w)
        if e and (w != "หน้า" or e == len(s) or _sp(s[e]) or s[e] in ",."):
            return e
    return next((e for m in _MONTHS if (e := _at(s, i, m[1]))), None)


def _currency(s, i):
    return next(((i + len(k), v) for k, v in _CURRENCY + [("บาท", "บาท")] if s.startswith(k, i)), None)


def _wb(words):
    return WB + words + WB


def _said(words):
    """A spelled-out number: words kept apart, both edges marked for the spacing rule"""
    return _NS + WB.join(words) + _NE


def _sub(s, f):
    """f(s, i, out) gives the end of what it found at i, and writes what stands there instead"""
    out, i, n = [], 0, len(s)
    while i <= n:
        e = f(s, i, out)
        if e is not None and e > i:
            i = e
        else:
            if i < n:
                out.append(s[i])
            i += 1
    return "".join(out)


def _swap(s, new, f):
    def g(s, i, out):
        e = f(s, i)
        if e is not None:
            out.append(new)
        return e
    return _sub(s, g)


# ---- numbers

def number_words(n):
    if n >= 1_000_000:
        rest = n % 1_000_000
        return [*number_words(n // 1_000_000), "ล้าน", *([] if rest == 0 else ["เอ็ด"] if rest == 1 else number_words(rest))]
    if n < 10:
        return [_DIGITS[n]]
    w = []
    for scale, name in ((100_000, "แสน"), (10_000, "หมื่น"), (1_000, "พัน"), (100, "ร้อย")):
        if n >= scale:
            w += [_DIGITS[n // scale], name]
        n %= scale
    ten, one = divmod(n, 10)
    w += [] if ten == 0 else ["สิบ"] if ten == 1 else ["ยี่", "สิบ"] if ten == 2 else [_DIGITS[ten], "สิบ"]
    return w + ([] if one == 0 else ["เอ็ด"] if one == 1 else [_DIGITS[one]])


def _int(s):
    return int("0" + "".join(x for x in s if _d(x)))


def digit_words(s):
    return [_DIGITS[int(x)] for x in s if _d(x)]


def num_words(raw):
    """'2,500' '0.5' '081234' '-3'. Leading zero or too many digits: digit by digit."""
    if raw[0] == "-":
        return ["ลบ", *num_words(raw[1:])]
    first, *parts = raw.split(".")
    first = first.replace(",", "")
    w = digit_words(first) if len(first) > 1 and first[0] in "0" or len(first) > MOST_DIGITS else number_words(_int(first))
    for part in parts:
        w += ["จุด", *digit_words(part)]
    return w


def _baht(raw, unit):
    k = raw.find(".")
    if unit == "บาท" and k >= 0 and len(raw) == k + 3 and _d(raw[k + 1:]):
        satang = _int(raw[k + 1:])
        return [*num_words(raw[:k]), "บาท", *([*number_words(satang), "สตางค์"] if satang else [])]
    return [*num_words(raw), unit]


def _value(raw):
    return math.nan if raw.count(".") > 1 else float(raw.replace(",", ""))


def _rising(a, b, all_):
    if not _value(a) < _value(b):
        _no("ambiguous_dash", all_)


# ---- dates and times

def _date(day, month, year, all_, out):
    day, month = _int(day), _int(month)
    if not (1 <= day <= 31 and 1 <= month <= 12):
        _no("bad_date", all_)
    out += ["วันที่", _said(number_words(day)), WB, _MONTHS[month - 1][1], _said(number_words(_int(year)))]


def _day_word(s, i):
    j = _at(s, i, "วันที่")
    return _ws(s, j) if j else i


def _dmy(s, i, out):
    a = _day_word(s, i)
    b = _digs(s, a, 1, 2)
    if not b or c(s, b) != "/" or _d(_p(s, a)) or _p(s, a) == "/":
        return None
    e = _digs(s, b + 1, 1, 2)
    if not e or c(s, e) != "/":
        return None
    y = _digs(s, e + 1, 2, 4)
    if not y or y - e == 4 or c(s, y) == "/":
        return None
    _date(s[a:b], s[b + 1:e], s[e + 1:y], s[i:y], out)
    return y


def _ymd(s, i, out):
    a = _day_word(s, i)
    y = _digs(s, a, 4, 4)
    if not y or c(s, y) != "-" or _d(_p(s, a)) or _p(s, a) == "-":
        return None
    e = _digs(s, y + 1, 2, 2)
    b = _digs(s, e + 1, 2, 2) if e and c(s, e) == "-" else None
    if not b or c(s, b) == "-":
        return None
    _date(s[e + 1:b], s[y + 1:e], s[a:y], s[i:b], out)
    return b


def _clock_words(h, m, sec, all_):
    if h > 24 or m > 59 or sec > 59:
        _no("bad_time", all_)
    w = [*number_words(h), "นาฬิกา"]
    for n, unit in ((m, "นาที"), (sec, "วินาที")):
        if n > 0:
            w += [*number_words(n), unit]
    return w


def _time(s, i):
    """8:30 or 8.30, then 8"""
    h = _digs(s, i, 1, 2)
    if not h:
        return []
    return [h + 3, h] if c(s, h) in ":." and _d(c(s, h + 1)) and _d(c(s, h + 2)) else [h]


def _time_range(s, i, out):
    a = _at(s, i, "เวลา")
    a = _ws(s, a) if a else i
    if not _d(c(s, a)) or _d(_p(s, a)) or _p(s, a) in ":.,-":
        return None

    def found():
        for a2 in _time(s, a):
            for mark, j in ((True, _oclock(s, a2)), (False, a2)):
                b = _to(s, j) if j is not None else None
                if b is None:
                    continue
                for b2 in _time(s, b):
                    if _d(c(s, b2)) or c(s, b2) == ":":
                        continue
                    for mark2, e in ((True, _oclock(s, b2)), (False, b2)):
                        if e is not None and not ((k := _hyphen(s, e)) is not None and _d(c(s, k))):
                            return a2, b, b2, e, mark or mark2
        return None

    m = found()
    if not m:
        return None
    a2, b, b2, e, mark = m
    x, y = s[a:a2], s[b:b2]
    if not (mark or a > i and ("." in x or "." in y) or ":" in x and ":" in y):
        out.append(s[i:e])
        return e

    def end(t):
        h, _, m = t.replace(".", ":").partition(":")
        return _clock_words(_int(h), _int(m), 0, s[i:e])

    out += [s[i:a], _said([*end(x), "ถึง", *end(y)])]
    return e


def _clock(s, i, out):
    def first():
        if _d(_p(s, i)) or _p(s, i) in ":.":
            return None
        h = _digs(s, i, 1, 2)
        if not h:
            return None
        hour = _int(s[i:h])
        if c(s, h) == ":":
            e, sec = _digs(s, h + 1, 2, 2), 0
            if not e:
                return None
            m = _int(s[h + 1:e])
            if c(s, e) == ":":
                f = _digs(s, e + 1, 2, 2)
                if not f or c(s, f) == ":":
                    return None
                sec, e = _int(s[e + 1:f]), f
            return hour, m, sec, _oclock(s, e) or e
        if c(s, h) == ".":
            e = _digs(s, h + 1, 2, 2)
            f = _oclock(s, e) if e else None
            return (hour, _int(s[h + 1:e]), 0, f) if f else None
        e = _oclock(s, h)
        return (hour, 0, 0, e) if e and s[e - 1] == "." else None

    def after_word():
        if not s.endswith(("เวลา", "เวลาราว", "เวลาประมาณ"), 0, i):
            return None
        a = _ws(s, i)
        h = _digs(s, a, 1, 2)
        e = _digs(s, h + 1, 2, 2) if h and c(s, h) == "." else None
        if not e or c(s, e) == ".":
            return None
        j = _ws(s, e)
        k = _at(s, j, "วิ")
        if _one(s, j, ("นาที", "วินาที", "ชั่วโมง", "ชม")) or k and c(s, k) not in _TH:
            return None
        return _int(s[a:h]), _int(s[h + 1:e]), 0, _oclock(s, e) or e

    m = first() or after_word()
    if not m:
        return None
    h, minute, sec, e = m
    out.append(_said(_clock_words(h, minute, sec, s[i:e])))
    return e


# ---- numbers said digit by digit

def _digitwise(s, i):
    def short():
        j = _at(s, i, "สายด่วน")
        if not j:
            if s.endswith("ค่า", 0, i):
                return None
            j = _at(s, i, "โทรศัพท์")
            if not j:
                j = _at(s, i, "โทร")
                if not j:
                    return None
                j += c(s, j) == "."
        a = _ws(s, j)
        e = _digs(s, a, 3, 4)
        if not e:
            return None
        tail = e
        while _d(c(s, tail)) or c(s, tail) in ",.:/-":
            tail += 1
        k = _ws1(s, e)
        if any(map(_d, s[e:tail])) or _counted(s, k) or _one(s, k, ("รุ่น", "เบอร์", "สาย")):
            return None
        return a, e

    def post():
        j = _at(s, i, "รหัสไปรษณีย์")
        if j:
            a = _ws(s, j)
        else:
            if j := _at(s, i, "กรุงเทพ"):
                j = _at(s, j, "มหานคร") or j
            elif j := _at(s, i, "กทม"):
                j += c(s, j) == "."
            elif not (j := _at(s, i, "ก.ท.ม.")):
                j = _one(s, i, ("จ.", "จังหวัด"))
                if not j:
                    return None
                start = _ws1(s, j)
                j = _run(s, start, _TH)
                if j == start:
                    return None
            a = _ws(s, j)
            if a == j:
                return None
        e = _digs(s, a, 5, 5)
        if not e or s[a] not in "123456789":
            return None
        k = _ws(s, e)
        return (a, e) if k == len(s) or s[k] in ",.;)" or _at(s, k, "โทร") else None

    return short() or post()


def _phone(s, i):
    if _d(_p(s, i)) or _p(s, i) == "-" or c(s, i) not in "01+":
        return None

    def sep(j):
        return j + 1 if j is not None and c(s, j) in "- " else None

    def minus(j):
        return j + 1 if j is not None and c(s, j) == "-" else None

    def digs(j, low, high):
        return _digs(s, j, low, high) if j is not None else None

    def end(e):
        return e if e is not None and c(s, e) != "-" else None

    zero = _digs(s, i + 1, 1, 2) if s[i] == "0" else None
    a = zero
    if a is None and (j := _at(s, i, "+66")):
        a = _digs(s, sep(j) or j, 1, 2)
    found = end(digs(sep(digs(sep(a), 3, 4)), 3, 4)) or end(digs(minus(zero), 6, 7))
    if found:
        return found
    a = _digs(s, i + 1, 3, 3) if s[i] == "1" else None
    return end(digs(minus(digs(minus(a), 3, 3)), 3, 3))


# ---- money, ranges, units

def _not_num(s, i):
    q = _p(s, i)
    return not (_d(q) or q in _AL or q in ".,")


def _currency_range(s, i, out):
    if not _not_num(s, i) or c(s, i) == "\0":
        return None

    def before(j):
        found = _currency(s, j) if c(s, j) != "บ" else None
        return [found, None] if found else [None]

    def after(j):
        found = _currency(s, j) or ((j + 2, "บาท") if s.startswith(".-", j) else None)
        return [found, None] if found else [None]

    def spaces(j):
        k = _ws1(s, j)
        return (k, j) if k > j else (j,)

    def found():
        for pre_a in before(i):
            a = _ws1(s, pre_a[0] if pre_a else i)
            for a2 in _num(s, a, True):
                for j in spaces(a2):
                    for suf_a in after(j):
                        b = _to(s, suf_a[0] if suf_a else j)
                        if b is None:
                            continue
                        for pre_b in before(b):
                            b1 = _ws1(s, pre_b[0] if pre_b else b)
                            for b2 in _num(s, b1):
                                k = _ws1(s, b2)
                                for mag in [*_mags(s, k), None]:
                                    for j2 in spaces(mag or b2):
                                        for suf_b in after(j2):
                                            e = suf_b[0] if suf_b else j2
                                            if c(s, e) not in _AL:
                                                return pre_a, s[a:a2], suf_a, pre_b, s[b1:b2], s[k:mag] if mag else None, suf_b, e
        return None

    m = found()
    if not m:
        return None
    pre_a, a, suf_a, pre_b, b, mag, suf_b, e = m
    if not pre_a and not suf_b:
        out.append(s[i:e])
        return e
    names = [x[1] for x in (pre_a, suf_a, pre_b, suf_b) if x]
    unit = names[0]
    if any(n != unit for n in names) or mag and suf_a:
        _no("ambiguous_dash", s[i:e])
    _rising(a, b, s[i:e])
    if mag:
        out.append(_said([*num_words(a), "ถึง", *num_words(b), mag, unit]))
        return e

    def two(r):
        return len(r) > 3 and r[-3] == "." and _d(r[-2:])

    left = _baht(a, unit) if unit == "บาท" and (two(a) or two(b)) else num_words(a)
    out.append(_said([*left, "ถึง", *_baht(b, unit)]))
    return e


def _currency_first(s, i, out):
    found = _currency(s, i) if c(s, i) != "บ" else None
    if not found:
        return None
    a = _ws1(s, found[0])
    ends = _num(s, a)
    if not ends:
        return None
    e = ends[0]
    k = _ws1(s, e)
    mags = _mags(s, k)
    if mags:
        out.append(_said([*num_words(s[a:e]), s[k:mags[0]], found[1]]))
        return mags[0]
    out.append(_said(_baht(s[a:e], found[1])))
    return e


def _currency_last(s, i, out):
    for e in _num(s, i, True) if _not_num(s, i) else ():
        found = _currency(s, _ws1(s, e))
        if found and c(s, found[0]) not in _AL:
            out.append(_said(_baht(s[i:e], found[1])))
            return found[0]
    return None


def _unit_range(s, i, out):
    for a in _num(s, i, True):
        u = _ws1(s, a)
        for ue, _ in _keys(_MEASURES, s, u):
            b = _to(s, ue)
            if b is None:
                continue
            for b2 in _num(s, b, True):
                k = _ws1(s, b2)
                q = c(s, k + ue - u)
                if s.startswith(s[u:ue], k) and q not in _AL and q not in _TH:
                    out += [s[i:a], "-", s[b:b2]]
                    return k
    return None


def _day(s, i):
    return _one(s, i, _DAYS)


def _day_at(s, i):
    j = _at(s, i, "วัน")
    j = _day(s, j) if j else None
    j = _at(s, j, "ที่") if j else None
    return _ws1(s, j) if j else None


def _month_year(s, i):
    e = _month(s, i)
    if not e:
        return None
    j = _ws1(s, e)
    j = _ws1(s, _one(s, j, ("พ.ศ.", "ค.ศ.")) or j)
    y = _run_d(s, j)
    return e if y - j < 2 else min(y, j + 4)


def _day_month(s, i):
    j = _digs(s, i, 1, 2)
    return _month(s, _ws1(s, j) if j else i) is not None


def _hour(s, i):
    j = _digs(s, i, 1, 2)
    if j:
        j = _one(s, _ws1(s, j), ("โมง", "ทุ่ม"))
        return (_one(s, j, ("เช้า", "เย็น", "ครึ่ง")) or j) if j else None
    if j := _at(s, i, "บ่าย"):
        k = _ws1(s, j)
        if _d(c(s, k)):
            j = _at(s, _ws1(s, k + 1), "โมง") or k + 1
        return _at(s, j, "ครึ่ง") or j
    if j := _at(s, i, "ตี"):
        k = _ws1(s, j)
        return (_at(s, k + 1, "ครึ่ง") or k + 1) if _d(c(s, k)) else None
    j = _at(s, i, "เที่ยง")
    return (_one(s, j, ("คืน", "วัน", "ครึ่ง")) or j) if j else None


def _class(s, i):
    if _p(s, i) in _ANY_TH_DOT:
        return None
    if j := _at(s, i, "อนุบาล"):
        k = _ws1(s, j)
        return k + 1 if _d(c(s, k)) else j
    j = _one(s, i, ("อ.", "ป.", "ม.", "ปวช.", "ปวส."))
    return _digs(s, _ws1(s, j), 1, 2) if j else None


def _class_right(s, i, j):
    e = _run(s, i, _CONSONANT)
    if c(s, e) == "." and s.startswith(s[i:e + 1], j):
        return False
    k = _one(s, j, ("ป.", "ม."))
    return bool(k and _d(c(s, _ws1(s, k))) or _one(s, j, ("ปวช.", "ปวส.")))


def _dated(s, i):
    j = _day_at(s, i)
    e = _digs(s, j, 1, 2) if j else None
    return (_month_year(s, _ws1(s, e)) or e) if e else None


def _date_follows(s, i, j):
    k = _digs(s, j, 1, 2)
    return bool(_at(s, j, "วันที่") or c(s, j) == _NS or k and _month(s, _ws1(s, k)))


_WORD_RANGES = (  # the left side; is it followed by the right one: text, start of the left side, start of the right side
    (_month_year, lambda s, i, j: _day_month(s, j)),
    (_day, lambda s, i, j: _day(s, _at(s, j, "วัน") or j)),
    (_dated, lambda s, i, j: (k := _day_at(s, j)) and _d(c(s, k))),
    (_hour, lambda s, i, j: _hour(s, j)),
    (lambda s, i: i + 1 if _d(c(s, i)) else None, lambda s, i, j: _at(s, j, "ปัจจุบัน")),
    (lambda s, i: _one(s, i, ("วันนี้", "บัดนี้", "พรุ่งนี้")), _date_follows),
    (lambda s, i: _at(s, i, "แรกเกิด"), lambda s, i, j: _d(c(s, j))),
    (_class, _class_right),
)
_TO_WB = _wb("ถึง")


def _weekend(s, i, out):
    j = _one(s, i, ("เสาร์", "ส."))
    k = _hyphen(s, j) if j else None
    if k is None:
        return None
    k = _at(s, k, "วัน") or k
    e = _at(s, k, "อาทิตย์")
    if not e:
        e = _at(s, k, "อา.")
        if not e or c(s, e) in _CONSONANT:
            return None
    out.append("เสาร์" + _wb("อาทิตย์"))
    return e


def _same_unit(s, i, out):
    """10 คน-20 คน"""
    for a in _num(s, i, True):
        w = _ws1(s, a)
        e = _run(s, w, _TH)
        b = _dash(s, e) if e - w > 1 else None
        if b is None:
            continue
        for b2 in _num(s, b, True):
            k = _ws1(s, b2)
            if s.startswith(s[w:e], k):
                _rising(s[i:a], s[b:b2], s[i:k])
                out += [s[i:e], _TO_WB, s[b:b2]]
                return k
    return None


def _same_word(s, i, out):
    """ชั้น 2-ชั้น 5"""
    if c(s, i) not in _TH or c(s, i + 1) not in _TH:
        return None
    e = _run(s, i, _TH)
    a = _ws1(s, e)
    for a2 in _num(s, a, True):
        k = _dash(s, a2)
        if k is None or not s.startswith(s[i:e], k):
            continue
        b = _ws1(s, k + e - i)
        ends = _num(s, b)
        if ends:
            _rising(s[a:a2], s[b:ends[0]], s[i:ends[0]])
            out += [s[i:a2], _TO_WB]
            return k
    return None


def _word_ranges(s):
    s = _sub(s, _weekend)
    for left, right in _WORD_RANGES:
        def step(s, i, out, left=left, right=right):
            e = left(s, i)
            j = _dash(s, e) if e else None
            if j is None or not right(s, i, j):
                return None
            out += [s[i:e], _TO_WB]
            return j
        s = _sub(s, step)
    return _sub(_sub(s, _same_unit), _same_word)


def _name_range(s, i, out):
    if _p(s, i) in _TH_DOT or c(s, i) not in _TH:
        return None
    for table, dot in ((_MONTHS, ""), (_WEEKDAYS, ".")):
        for j, a in _keys(table, s, i):
            j = _at(s, j, dot)
            k = _hyphen(s, j) if j is not None else None
            if k is None:
                continue
            for e, b in _keys(table, s, k):
                e = _at(s, e, dot)
                if e is not None and not _abbr(s, e, _TH):
                    out.append(_wb(a) + "ถึง" + _wb(b))
                    return e
    return None


def _level_range(s, i, out):
    e = _run(s, i, _CONSONANT) + 1
    if _p(s, i) in _ANY_TH_DOT or not 2 <= e - i <= 4 or c(s, e - 1) != ".":
        return None
    last = e
    a = _ws1(s, last)
    a2 = _digs(s, a, 1, 2)
    j = _hyphen(s, a2) if a2 else None
    if j is None:
        return None
    b = _ws1(s, j + last - i) if s.startswith(s[i:last], j) else j
    e = _digs(s, b, 1, 2)
    if not e or c(s, e) in ".,-":
        return None
    _rising(s[a:a2], s[b:e], s[i:e])
    out += [s[i:last], s[a:a2], _TO_WB, s[j:e]]
    return e


_BEFORE_CLASS = _words("ชั้น|เรียน|จบ|ระดับ|วุฒิ|ครู|เด็ก|น้อง|พี่|หลักสูตร|ห้อง")


def _moo_address(s, i, out):
    j = _at(s, i, "ม.")
    if not j or _p(s, i) in _TH_DOT:
        return None
    a = _ws1(s, j)
    e = _digs(s, a, 1, 2)
    if not e:
        return None
    k = _ws(s, e)
    if not _one(s, _ws(s, k + (c(s, k) == ",")), ("ต.", "ตำบล", "อ.", "อำเภอ")):
        return None
    out.append(s[i:e] if s[:i].rstrip().endswith(_BEFORE_CLASS) else _wb("หมู่") + s[a:e])
    return e


def _house(s, i):
    """The text before i ends with a house number"""
    b = i
    while _d(_p(s, b)):
        b -= 1
    return b < i and (_p(s, b) == "/" and _d(_p(s, b - 1)) or s[:b].rstrip().endswith(("เลขที่", "บ้าน", "ที่อยู่")))


def _moo(s, i, out):
    j = _at(s, _ws1(s, i), "ม.") if _d(_p(s, i)) else None
    if not j:
        return None
    e = _ws1(s, j)
    if not _d(c(s, e)):
        return None
    if _house(s, i) or _one(s, _ws(s, _run_d(s, e)), ("ต.", "ถ.", "ซ.", "ตำบล", "ถนน", "ซอย")):
        out.append(" หมู่ ")
    elif e > j:
        out.append(s[i:e])  # ยาว 12 ม. 4 ด้าน: a metre
    else:
        _no("ambiguous_abbreviation", s[i:e])
    return e


def _unit(s, i, out):
    if not _d(_p(s, i)):
        return None
    j = _ws1(s, i)
    every = _keys(_UNITS, s, j)
    found = next((x for x in every if not (c(s, x[0]) in _AL or c(s, x[0]) in _TH_DOT or _d(c(s, x[0])))), None) or next(
        (x for x in every if x[0] == j + 1 and s[j] in "%°"), None)
    if not found:
        return None
    out.append(WB + found[1])
    return found[0]


def _range(s, i, out):
    for a in _num(s, i, True) if _not_num(s, i) else ():
        b = _hyphen(s, a)
        if b is None:
            continue
        for e in _num(s, b, True):
            tail = e
            while _d(c(s, tail)) or c(s, tail) in ",.":
                tail += 1
            if c(s, e) != "-" and not any(map(_d, s[e:tail])):
                _rising(s[i:a], s[b:e], s[i:e])
                out.append(_said([*num_words(s[i:a]), "ถึง", *num_words(s[b:e])]))
                return e
    return None


_PARTS = _words("ถ้วย|ช้อน|แก้ว|กิโล|ลิตร|เมตร|นิ้ว|ไร่|ปอนด์|ออนซ์")


def _fraction(s, i, out):
    if _d(_p(s, i)) or _p(s, i) in "/.,-":
        return None

    def part(j):
        k = j + 2
        e = k + (2 if c(s, k) == "1" and c(s, k + 1) in "0123456" else c(s, k) in "23456789")
        if c(s, j) not in "123456789" or c(s, j + 1) != "/" or e == k:
            return None
        q = _one(s, _ws1(s, e), _PARTS)
        return (j, e) if q and not _d(c(s, q)) else None

    h = _digs(s, i, 1, 2)
    found = (part(h + 1) if h and _sp(c(s, h)) else None) or part(i)
    if not found:
        return None
    j, e = found
    a, b = int(s[j]), _int(s[j + 2:e])
    if a >= b:
        out.append(s[i:e])
    else:
        out.append(_said([*(number_words(_int(s[i:j])) if j > i else []), "เศษ", *number_words(a), "ส่วน", *number_words(b)]))
    return e


# ---- dashes that cannot be read safely

def _left_dash(s, i):
    if not _d(s[i]) and s[i] != _NE:
        return None
    ends = [x[0] for x in _keys(_MEASURES, s, _ws1(s, i + 1))]
    if c(s, i + 1) == WB:
        ends += [e for u in _UNITS if (e := _at(s, i + 2, u[1]))]
    for e in [*ends, i + 1]:
        j = _hyphen(s, e)
        if j is None:
            continue
        k = j + (c(s, j) == WB)
        k = k + 1 if c(s, k) in "฿$€£¥" else j
        if _d(c(s, k)) or c(s, k) == _NS:
            return k + 1
    return None


def _open_dash(s, i):
    if not _d(s[i]) and s[i] != _NE:
        return None
    e, hit = _ws1(s, i + 1), None
    while k := _counted(s, e) or _one(s, e, ("ห้อง", "ชั้น", "ข้อ", "แผ่น")):
        e = k
        j = _dash(s, e)
        if j is not None and (_d(c(s, j)) or c(s, j) == _NS):
            hit = j
    return hit


def _joined_dash(s, i):
    if not (s[i] in _TH or s[i] == "ๆ") or c(s, i + 1) not in _DASH2:
        return None
    k = _ws1(s, i + 2)
    return k + 1 if _d(c(s, k)) or c(s, k) == _NS else None


_DASHED = tuple(w + "-" for w in _words("โควิด|โคโรนา|โอเมก้า|โอเมกา|อะพอลโล|อพอลโล"))
_MODELS = tuple(w + "-" for w in _words("เอฟ|บี|ซี|ที|ยู|เอ็ม|มิก|ซู|เอเค"))
_KINDS = _words("เครื่องบินขับไล่|เครื่องบินรบ|เครื่องบิน|จรวด|ปืน|ขีปนาวุธ|รถถัง|วิตามิน")


def _dash_name(s, i):
    """Names read without ถึง, such as โควิด-19 and เอฟ-16"""
    e = _one(s, i, _DASHED)
    if e or _p(s, i) in _TH:
        return e
    return next((e for k in _KINDS if s.startswith(k, i) and (e := _one(s, i + len(k), _MODELS))), None) or _one(s, i, _MODELS)


def _find(s, f):
    return next(((i, e) for i in range(len(s)) if (e := f(s, i)) is not None), None)


# ---- abbreviations and Latin words

def _amphoe(s, i, out):
    def place(i, w):
        j = _at(s, i, w)
        return j if j and _p(s, i) not in _TH_DOT and c(s, _ws1(s, j)) in _TH and not _abbr(s, j, _TH) else None

    e = place(i, "อ.")
    if not e:
        return None

    def known(s, k):
        j = place(k, "ต.") or place(k, "จ.") or _one(s, k, ("ตำบล", "จังหวัด"))
        if j:
            return j
        j = _at(s, k, "อ.")
        return _at(s, _ws1(s, j), "เมือง") if j else None

    if not _find(s, known) or s[:i].rstrip().endswith("อาจารย์"):
        _no("ambiguous_abbreviation", s[i:e])
    out.append(_wb("อำเภอ"))
    return e


def _known_glued(s, i, out):
    if _p(s, i) == "." or c(s, i) not in _TH or not any(c(s, i + k) == "." for k in range(1, 5)):
        return None
    for e, v in _keys(_LONG_SHORT, s, i):
        if _one(s, e, ("พ.ศ.", "ค.ศ.", "ดร.", "นพ.", "ม.จ.", "ม.ล.", "ม.ร.ว.")) or not _abbr(s, e, _TH):
            out.append(_wb(v))
            return e
    return None


def _latin_word(w, words):
    """A listed word or a run of capitals, written in Thai; else None"""
    low = w.lower()
    v = words.latin.get(low) or words.latin.get(low.replace("-", ""))
    if v:
        return _wb(v)
    if len(w) == 1 or len(w) <= 6 and w.isalpha() and w.isupper():
        return WB + "".join(_LATIN_LETTER[x] + WB for x in w.upper())
    return None


# ---- the whole text

_ORDER = {"ฺ": 1, "ุ": 2, "ู": 2, **dict.fromkeys(_TONE, 3)}
_CLEAN = {**{0xE50 + n: str(n) for n in range(10)}, 0x37E: ";", 0x212A: "K", 0x1FEF: "`", 0xA0: " ",
          **dict.fromkeys(range(_HIDE, _HIDE + 128), "\ufffd")}
_NOTHING = str.maketrans("", "", "\u200c\u200d\u2060\ufeff\xad\ufe0f")
_BRACKETS = str.maketrans({**dict.fromkeys('"“”„«»\'‘’`~*_', None), **dict.fromkeys("()[]{}…", ",")})


def _clean(t):
    s = []
    for x in t.translate(_CLEAN):
        order = _ORDER.get(x, 0)
        k = len(s)
        while order and k and _ORDER.get(s[k - 1], 0) > order:
            k -= 1
        s.insert(k, x)
    s = "".join(s).translate(_NOTHING).replace("เเ", "แ").replace("ํา", "ำ")

    def turn(s, new):
        return _sub(s, lambda s, i, out: out.append(found[1]) or i + found[0] if i < len(s) and (found := new(s[i], c(s, i + 1), c(s, i + 2))) else None)

    s = turn(s, lambda a, b, q: (3, b + "ำ") if a == "ํ" and b in _TONE and q == "า" else None)
    s = turn(s, lambda a, b, q: (2, b + "ำ") if a == "ำ" and b in _TONE else None)
    s = turn(s, lambda a, b, q: (2, b + a) if a in _TONE and b in _ABOVE else None)
    s = "".join(x for i, x in enumerate(s) if not (i and x == s[i - 1] and x in _SIGN_OF)).translate(_BRACKETS)
    return _swap(s, ",", lambda s, i: e if (e := _run(s, i, ".")) > i + 1 else None)


def _tidy(s):
    def left(s, i):
        e = _run(s, i, " ")
        return e + 1 if c(s, e) == _NS and _p(s, i) != _NE else None

    def right(s, i):
        if c(s, i) != _NE:
            return None
        e = _run(s, i + 1, " ")
        return e if e > i + 1 and _counted(s, _run(s, e, WB)) else None

    def marks(s, i, out):
        e = _run(s, i, _GAP)
        if c(s, e) not in _PUNCT:
            return None
        out.append(s[e] + " ")
        return _run(s, e + 1, _GAP)

    def strongest(s, i, out):
        e = i
        while c(s, e) in _PUNCT and c(s, e + 1) == " ":
            e += 2
        if e <= i + 2:
            return None
        out.append(next(x for x in "?!.—;:," if x in s[i:e]) + " ")
        return e

    s = _swap(_swap(s, WB, left), WB, right).replace(_NS, WB).replace(_NE, WB)
    s = _swap(s, " ", lambda s, i: e if (e := _ws(s, i)) > i else None)
    s = _sub(_sub(s, marks), strongest)
    s = _swap(s, " ", lambda s, i: e if " " in s[i:(e := _run(s, i, _GAP))] else None)
    s = _swap(s, WB, lambda s, i: e if (e := _run(s, i, WB)) > i else None).rstrip(" " + WB)
    return s[_run(s, _run(s, 0, _GAP), _PUNCT | {" "}):]


def _numbers(s):
    """Steps that need a digit in the text"""
    s = _swap(s, ".-", lambda s, i: _at(s, _ws1(s, i + 2), "บาท") if s.startswith(".-", i) and _d(_p(s, i)) else None)

    def short_baht(s, i, out):
        if not _d(_p(s, i)):
            return None
        j = _ws1(s, i)
        g = next(iter(_mags(s, j)), j)
        e = _at(s, _ws1(s, g), "บ.")
        if not e or c(s, e) in _TH:
            return None
        out.append(s[i:g] + "บาท")
        return e

    def half(s, i):
        h = _digs(s, i, 1, 2)
        if not h or _d(_p(s, i)) or _p(s, i) in ".,":
            return None
        j = _one(s, h, (".15", ".30", ".45"))
        return _one(s, _ws1(s, j), ("ชม", "ชั่วโมง")) if j else None

    s = _sub(s, short_baht)
    if found := _find(s, half):
        _no("ambiguous_time", s[slice(*found)])
    s = _sub(s, _fraction)

    def times(s, i):
        j = _ws1(s, i)
        e = _ws1(s, j + 1)
        return e if _d(_p(s, i)) and c(s, j) in "xX×" and _d(c(s, e)) else None

    s = _swap(s, _wb("คูณ"), times)
    s = _sub(_sub(s, _dmy), _ymd)

    def dates(s, i, out):
        e = _dash(s, i + 1) if c(s, i) == _NE else None
        if e is None or not s.startswith("วันที่" + _NS, e):
            return None
        out.append(_NE + _TO_WB)
        return e

    def digitwise(s, i, out):
        found = _digitwise(s, i)
        if not found:
            return None
        a, e = found
        out += [s[i:a], _said(digit_words(s[a:e]))]
        return e

    def phone(s, i, out):
        e = _phone(s, i)
        if e:
            out.append(_said([*(["บวก"] if s[i] == "+" else []), *digit_words(s[i:e])]))
        return e

    def price_range(s, i):
        if not s.startswith(".-", i) or not _d(_p(s, i)):
            return None
        j = _ws1(s, i + 2)
        e = _ws1(s, j + (c(s, j) in _DASH2))
        return e if any(s.startswith(".-", k) for k in _num(s, e, True)) else None

    def price(s, i, out):
        e = next((e for e in _num(s, i, True) if s.startswith(".-", e)), None) if _not_num(s, i) else None
        if e is None:
            return None
        out.append(_said([*num_words(s[i:e]), "บาท"]))
        return e + 2

    for step in (dates, _time_range, _clock, digitwise, phone):
        s = _sub(s, step)
    s = _swap(s, "-", price_range)
    for step in (_currency_range, _currency_first, price, _currency_last, _unit_range):
        s = _sub(s, step)
    return s


def _word_dashes(s):
    dashes = any(x in _DASH3 for x in s)
    if dashes:
        s = _sub(_sub(_word_ranges(s), _name_range), _level_range)
    if any(map(_d, s)):
        s = _swap(s, f"{WB}นอ{WB}สอ{WB}", lambda s, i: e if (e := _at(s, i, "น.ส.")) and _p(s, i) not in _ANY_TH_DOT and _d(c(s, _ws1(s, e))) else None)
        for step in (_moo_address, _moo, _unit):
            s = _sub(s, step)
    if not dashes:
        return s
    s = _sub(s, _range)
    # never lose a dash between two numbers without saying so
    for t, f in ((s, _left_dash), (s, _open_dash), (_swap(s, "", _dash_name), _joined_dash)):
        if found := _find(t, f):
            _no("ambiguous_dash", t[slice(*found)])
    return s


def _after_dashes(s, words):
    if any(map(_d, s)):
        def letter_and_digit(s, i, out):
            e = i + (c(s, i) == "-")
            a, b = _p(s, i), c(s, e)
            if not (a in _AL and _d(b) or _d(a) and b in _AL):
                return None
            out.append(WB)
            return e

        def slash(s, i):
            j = _ws1(s, i)
            e = _ws1(s, j + 1)
            return e if _d(_p(s, i)) and c(s, j) == "/" and _d(c(s, e)) else None

        def number(s, i, out):
            a = i + (c(s, i) == "-" and (i == 0 or _sp(_p(s, i))))
            ends = _num(s, a)
            if not ends:
                return None
            out.append(_said(num_words(s[i:ends[0]])))
            return ends[0]

        s = _sub(s, letter_and_digit)
        s = _swap(s, _wb("ต่อ"), lambda s, i: i + 1 if c(s, i) == ":" and _d(_p(s, i)) and _d(c(s, i + 1)) else None)
        s = _sub(_swap(s, _wb("ทับ"), slash), number)
    if "." in s:
        def professor(s, i):
            e = _at(s, i, "ศ.")
            if not e or _p(s, i) in _ANY_TH_DOT:
                return None
            return e if _one(s, _ws1(s, e), ("ดร.", "นพ.", "พญ.")) or _at(s, e, "เกียรติคุณ") else None

        if expand:
            s = _swap(s, _wb("ศาสตราจารย์"), professor)
            s = _sub(_sub(s, _amphoe), _known_glued)
        s = _sub(s, lambda s, i, out: _dotted(s, i, out, words))

        def glued(s, i):
            if s[i] not in _TH or c(s, i + 1) != ".":
                return None
            k = _run(s, i + 2, WB)
            return k + 1 if c(s, k) in _TH else None

        if found := _find(s, glued):  # ปีก.ล.ต.: where the abbreviation starts is unknown
            _no("unknown_abbreviation", s[slice(*found)])

    def latin_words(s, i, out):
        e = _run(s, i, _AL)
        if e == i:
            return None
        while c(s, e) == "-" and c(s, e + 1) in _AL:
            e = _run(s, e + 1, _AL)
        w = _latin_word(s[i:e], words)
        if w:
            out.append(w)
            return e
        for part in s[i:e].split("-"):  # Coca-Cola is read as two words, e-commerce as อี and a word
            w = _latin_word(part, words)
            if w:
                out.append(w)
                continue
            for piece in latin.pieces(part):  # LINEPay = LINE + Pay, apps = app
                low = piece.lower()
                v = words.latin.get(low) or (words.latin.get(low[:-1]) if low[-1] == "s" and len(low) > 3 else None)
                out.append(_wb(v or "".join(chr(_HIDE + ord(x)) for x in piece)))
        return e

    def sign(s, i, out):
        v = _SIGN.get(c(s, i))
        if not v:
            return None
        out.append(_wb(v))
        return i + 1

    def long_dash(s, i):
        e = _run(s, i + 1, _DASH3)
        if _sp(c(s, i)):
            return e + 1 if e > i + 1 and _sp(c(s, e)) else None
        long = _run(s, i, "–—")
        minus = _run(s, i, "-")
        return long if long > i else minus if minus > i + 1 else None

    return _swap(_sub(_sub(s, latin_words), sign), "—", long_dash).replace("-", " ")


def _dotted(s, i, out, words):
    if _p(s, i) in _TH:
        return None
    e = i
    while _abbr(s, e, _TH):
        e = _run(s, e, _TH) + 1
    if e == i:
        e = _run(s, i, _CONSONANT) + 1
        if e - i != 6 or c(s, e - 1) != ".":
            return None
    w = s[i:e]
    if w in ("น.อ.", "น.ท.", "น.ต.") and expand:
        _no("ambiguous_abbreviation", w)
    if w in _SHORT_NAME and expand:
        out.append(_wb(_SHORT_NAME[w]))
        return e
    parts, letters = w[:-1].split("."), w.replace(".", "")
    names = [_TITLE.get(t) for t in parts] if len(parts) > 1 and expand else [None]
    if None in names:
        plain = all(x in _CONSONANT for x in letters)
        if len(parts) == 1 and len(letters) > 1:
            # "กกต. ประกาศ" is an abbreviation, "ตลก. แล้ว" a full stop
            q = c(s, _ws(s, e))
            more = q in _TH or _d(q) or q in (_NS, WB)
            if not plain or _is_word(letters, words) or not more and letters not in _ACRONYMS:
                out.append(w)
                return e
        if not plain:
            _no("unknown_abbreviation", w)
        names = [_THAI_LETTER[x] for x in letters]
    out.append(WB + "".join(n + WB for n in names))
    return e


def _is_word(w, words):
    """Letters without vowel signs that are ordinary Thai: ตลก, or two common words in a row (คนจน). กกต is not."""
    return words.common_word(w, 100) or w not in _ACRONYMS and any(
        words.common_word(w[:i], 1000) and words.common_word(w[i:], 1000) for i in range(2, len(w) - 1))


def rewrite(t, words):
    """The text in Thai letters, marks and word boundaries; the letters of Latin words are hidden (`hidden`)"""
    s = _clean(t)
    s = _swap(s, "ๆ", lambda s, i: e + 1 if c(s, e := _ws(s, i)) == "ๆ" else None)
    for v in ("โปรด", "ทูล", "น้อม"):
        s = s.replace(v + "เกล้าฯ", v + "เกล้า" + v + "กระหม่อม")
    s = s.replace("ฯลฯ", WB + "และอื่นๆ").replace("ฯพณฯ", "พะนะท่าน").replace("ฯ", "")
    if any(map(_d, s)):
        s = _numbers(s)
    s = _tidy(_after_dashes(_word_dashes(s), words))
    for x in s:
        if not (x in _TH or x == "ๆ" or x in _GAP or x in _PUNCT or hidden(x)):
            _no("unreadable_character", x)
    if not any(x in _CONSONANT or hidden(x) for x in s):
        _no("nothing_to_say", t)
    for i, x in enumerate(s):
        q = _p(s, i)
        if x in _TONE and q not in _CONSONANT and q not in _ABOVE or (x in _SIGN_OF or x == "ๆ") and (i == 0 or q in _GAP or q in _PUNCT):
            _no("broken_spelling", s[max(i - 6, 0):i + 7])
    return s


def pieces(t, words):
    """The text as a list: a str of Thai letters and word boundaries, (a mark or a space,), or a list of the syllables of a Latin word"""
    s, out, i = rewrite(t, words), [], 0
    while i < len(s):
        e = i
        if hidden(s[i]):
            while e < len(s) and hidden(s[e]):
                e += 1
            out += latin.read("".join(chr(ord(x) - _HIDE) for x in s[i:e]))
            e = _run(s, e, WB)
        elif s[i] in _PUNCT:
            out.append((s[i],))
            e = i + 1 + (c(s, i + 1) == " ")
        elif s[i] == " ":
            out.append((" ",))
            e = i + 1
        else:
            while e < len(s) and s[e] not in _PUNCT and s[e] != " " and not hidden(s[e]):
                e += 1
            if t := s[i:e].removesuffix(WB):
                out.append(t)
        i = e
    return out
