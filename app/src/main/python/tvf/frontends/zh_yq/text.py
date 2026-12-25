"""Mandarin Chinese text frontend and zh-l1-1 phoneme/tone representation for chibi-cn-tts.

Protocol ``zh-l1-1``:
- 70 symbols: 8 control/pause/intonation tokens + 21 Mandarin initials + 41 Mandarin finals
  (including apical vowels ``ii`` [ɿ], ``iii`` [ʅ], interjection ``eh`` [ɛ], ``io`` [jo],
  and erhua rhotic coda ``rr``).
- 6 stress/tone values (``PITCH_VALUES = 6``):
  0 = non-phone (<pad>, <bos>, <eos>, <sp>, _, ?, !)
  1 = Tone 1 (high level, 55)
  2 = Tone 2 (high rising, 35)
  3 = Tone 3 (low dipping/half-3rd, 214/21)
  4 = Tone 4 (high falling, 51)
  5 = Neutral / light tone (轻声)

Both the initial and final (and optional ``rr``) of a syllable share its surface tone (after
applying Mandarin tone sandhi: 3rd-tone sandhi, 一/不 sandhi, and contextual neutral tone).
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

LAYOUT = "zh-l1-1"
DEVOICE = "none"
PITCH_VALUES = 6

PAD, BOS, EOS, SP, UNK = "<pad>", "<bos>", "<eos>", "<sp>", "<unk>"
PUNCTUATION = ("_", "?", "!")

INITIALS = (
    "b", "p", "m", "f",
    "d", "t", "n", "l",
    "g", "k", "h",
    "j", "q", "x",
    "zh", "ch", "sh", "r",
    "z", "c", "s",
)

# All Mandarin finals are voiced sonorants/vowels (used for voicing floor & FCPE dropout recovery).
FINALS = (
    # Open / 开口呼
    "a", "o", "e", "eh", "ai", "ei", "ao", "ou", "an", "en", "ang", "eng", "er",
    # Apical vowels (zi/ci/si -> ii, zhi/chi/shi/ri -> iii)
    "ii", "iii",
    # i-medial / 齐齿呼
    "i", "ia", "io", "ie", "iao", "iou", "ian", "in", "iang", "ing",
    # u-medial / 合口呼
    "u", "ua", "uo", "uai", "uei", "uan", "uen", "uang", "ueng", "ong",
    # v-medial (ü) / 撮口呼
    "v", "ve", "van", "vn", "iong",
    # Erhua rhotic coda (attached to host final, shares host syllable tone)
    "rr",
)

VOWELS = FINALS
NON_PHONES = (PAD, BOS, EOS, SP, "_", "?", "!")
EDGES = (BOS, EOS)

SYMBOLS = (PAD, BOS, EOS, SP, UNK, *PUNCTUATION, *INITIALS, *FINALS)
SYMBOL_TO_ID = {s: i for i, s in enumerate(SYMBOLS)}
ID_TO_SYMBOL = {i: s for i, s in enumerate(SYMBOLS)}

PHONE_SET = frozenset((*INITIALS, *FINALS))
VOWEL_SET = frozenset(VOWELS)
INITIAL_SET = frozenset(INITIALS)
PUNCTUATION_SET = frozenset(PUNCTUATION)
NON_PHONE_SET = frozenset(NON_PHONES)
PHONE_IDS = frozenset(SYMBOL_TO_ID[s] for s in PHONE_SET | {UNK})
LAYER1_SYMBOLS = frozenset(s for s in SYMBOLS if s not in {PAD, UNK})

TONE_NONE = 0
TONE_1, TONE_2, TONE_3, TONE_4, TONE_5 = 1, 2, 3, 4, 5


def identity() -> dict:
    """Recorded in checkpoint config.json and GGUF metadata so runtime stays language-agnostic."""
    return {
        "layout": LAYOUT,
        "devoice": DEVOICE,
        "symbols": list(SYMBOLS),
        "vowels": list(VOWELS),
        "non_phones": list(NON_PHONES),
        "edges": list(EDGES),
        "pitch_values": PITCH_VALUES,
    }


def annotation_identity() -> dict:
    return {"layout": LAYOUT, "devoice": DEVOICE, "pitch_values": PITCH_VALUES}


# ---------------------------------------------------------------------------
# Pinyin syllable -> (initial, final, tone, is_erhua) decomposition
# ---------------------------------------------------------------------------

_APICAL_II = frozenset(("z", "c", "s"))
_APICAL_III = frozenset(("zh", "ch", "sh", "r"))
_PALATALS = frozenset(("j", "q", "x"))

# Normalize pypinyin/standard pinyin spellings to canonical zh-l1-1 finals.
_FINAL_NORMALIZE = {
    "iu": "iou",
    "ui": "uei",
    "un": "uen",
    "ü": "v",
    "üe": "ve",
    "üan": "van",
    "ün": "vn",
    "ue": "ve",
    "ê": "eh",
    "eh": "eh",
    "ng": "eng",
    "n": "en",
    "m": "en",
}

_ZERO_INITIAL_Y = {
    "yi": "i", "ya": "ia", "yo": "io", "ye": "ie", "yao": "iao",
    "you": "iou", "yan": "ian", "yin": "in", "yang": "iang", "ying": "ing",
    "yu": "v", "yue": "ve", "yuan": "van", "yun": "vn", "yong": "iong",
}

_ZERO_INITIAL_W = {
    "wu": "u", "wa": "ua", "wo": "uo", "wai": "uai", "wei": "uei",
    "wan": "uan", "wen": "uen", "wang": "uang", "weng": "ueng",
}

# Sorted longest-first so zh/ch/sh match before z/c/s.
_INITIALS_SORTED = tuple(sorted(INITIALS, key=len, reverse=True))


def split_pinyin(syllable: str) -> tuple[tuple[str, ...], int]:
    """Convert one numbered Mandarin pinyin syllable (e.g. ``'zhuang4'``, ``'lv3'``, ``'huar1'``)
    into ``((phones...), tone)`` in ``zh-l1-1``.

    Tone defaults to 5 (neutral) if omitted or 0.
    """
    raw = syllable.strip().lower().replace("u:", "v").replace("ü", "v")
    if not raw:
        raise ValueError("empty pinyin syllable")

    # Extract trailing tone digit (1-5 or 0 -> 5).
    tone = 5
    if raw[-1].isdigit():
        t = int(raw[-1])
        tone = 5 if t == 0 else t
        if tone not in (1, 2, 3, 4, 5):
            raise ValueError(f"invalid tone {t} in {syllable!r}")
        base = raw[:-1]
    else:
        base = raw

    if not base:
        raise ValueError(f"missing phones in {syllable!r}")

    # Handle colloquial interjections (hm, hng, ng, n, m).
    if base in ("hm", "hng"):
        return ("h", "eng"), tone
    if base in ("ng", "n", "m"):
        return ("en",), tone
    if base in ("ê", "eh"):
        return ("eh",), tone

    # Detect erhua suffix 'r' attached to a non-'er' syllable (e.g. huar -> hua + rr).
    erhua = False
    if len(base) > 1 and base.endswith("r") and base != "er":
        erhua = True
        base = base[:-1]

    # Zero-initial y- / w- spellings.
    if base in _ZERO_INITIAL_Y:
        final = _ZERO_INITIAL_Y[base]
        phones = (final, "rr") if erhua else (final,)
        return phones, tone
    if base in _ZERO_INITIAL_W:
        final = _ZERO_INITIAL_W[base]
        phones = (final, "rr") if erhua else (final,)
        return phones, tone

    # Zero-initial pure finals (a, ai, an, ang, ao, e, ei, en, eng, er, o, ou).
    if base in VOWEL_SET:
        phones = (base, "rr") if erhua else (base,)
        return phones, tone

    # Initial + final split.
    initial = ""
    for cand in _INITIALS_SORTED:
        if base.startswith(cand):
            initial = cand
            rest = base[len(cand):]
            break
    else:
        raise ValueError(f"cannot parse pinyin syllable {syllable!r}")

    if not rest:
        raise ValueError(f"missing final in pinyin syllable {syllable!r}")

    # Normalize palatal u -> v (ju/qu/xu/jue/juan/jun).
    if initial in _PALATALS and rest.startswith("u"):
        rest = "v" + rest[1:]
    # Apical vowels after z/c/s and zh/ch/sh/r.
    if rest == "i":
        if initial in _APICAL_II:
            rest = "ii"
        elif initial in _APICAL_III:
            rest = "iii"
    # Normalize abbreviated finals (iu->iou, ui->uei, un->uen, ue->ve, etc.).
    rest = _FINAL_NORMALIZE.get(rest, rest)
    # Handle rare v+an/vn/ve spellings.
    if rest == "vn" or rest == "van" or rest == "ve":
        pass
    elif rest == "uan" and initial in _PALATALS:
        rest = "van"
    elif rest == "un" and initial in _PALATALS:
        rest = "vn"
    elif rest == "ue" and initial in _PALATALS:
        rest = "ve"

    if rest not in VOWEL_SET:
        raise ValueError(f"unknown final {rest!r} from pinyin syllable {syllable!r}")

    phones = (initial, rest, "rr") if erhua else (initial, rest)
    return phones, tone


# ---------------------------------------------------------------------------
# Chinese Text Normalization (TN)
# ---------------------------------------------------------------------------

_DIGITS = "零一二三四五六七八九"
_UNITS_SMALL = ("", "十", "百", "千")
_UNITS_BIG = ("", "万", "亿", "万亿")

# Measure words where bare 2 is spoken as 两.
_LIANG_FOLLOWERS = frozenset((
    "个", "位", "名", "人", "次", "回", "遍", "趟", "场", "家", "间", "所",
    "天", "年", "周", "月", "小时", "分钟", "秒", "点", "刻", "半",
    "元", "块", "毛", "角", "分", "斤", "两", "克", "千克", "公斤", "吨",
    "米", "厘米", "毫米", "公里", "千米", "升", "毫升", "度", "倍", "成",
    "种", "类", "项", "件", "本", "张", "条", "只", "头", "匹", "辆", "架",
    "艘", "座", "栋", "层", "排", "行", "列", "组", "套", "双", "对", "副",
    "句", "段", "篇", "章", "页", "首", "支", "根", "棵", "朵", "颗", "粒",
    "杯", "碗", "盘", "瓶", "盒", "袋", "箱", "包", "把", "门", "道", "封",
    "份", "笔", "股", "阵", "番", "声", "下", "步", "边", "侧", "头", "端",
    "百", "千", "万", "亿",
))

# Scientific/common units immediately after numbers (longest-first).
_MEASURE_UNITS = (
    ("Gbps", "吉比特每秒"), ("Mbps", "兆比特每秒"), ("kbps", "千比特每秒"), ("bps", "比特每秒"),
    ("GHz", "吉赫兹"), ("MHz", "兆赫兹"), ("kHz", "千赫兹"), ("Hz", "赫兹"),
    ("mAh", "毫安时"), ("kWh", "千瓦时"), ("Wh", "瓦时"),
    ("TB", "太字节"), ("GB", "吉字节"), ("MB", "兆"), ("KB", "千字节"), ("kB", "千字节"),
    ("km", "公里"), ("cm", "厘米"), ("mm", "毫米"), ("μm", "微米"), ("nm", "纳米"),
    ("kg", "公斤"), ("mg", "毫克"), ("ml", "毫升"), ("mL", "毫升"), ("kL", "千升"),
    ("ms", "毫秒"), ("min", "分钟"), ("fps", "帧每秒"), ("px", "像素"),
    ("kW", "千瓦"), ("MW", "兆瓦"), ("kV", "千伏"), ("mA", "毫安"),
    ("kPa", "千帕"), ("MPa", "兆帕"), ("℃", "摄氏度"), ("°C", "摄氏度"), ("°F", "华氏度"),
    ("°", "度"),
    ("m", "米"), ("g", "克"), ("L", "升"), ("s", "秒"), ("h", "小时"), ("W", "瓦"), ("V", "伏"), ("A", "安"),
)

# Common uppercase acronyms / tech terms appearing in Mandarin prose -> Mandarin phonetic reading.
_ACRONYM_READINGS = {
    "AI": "诶爱",
    "API": "诶皮爱",
    "APP": "诶皮皮",
    "ASR": "诶艾斯阿尔",
    "CEO": "西伊欧",
    "CPU": "西皮优",
    "CTO": "西踢欧",
    "DIY": "迪爱歪",
    "GDP": "鸡迪皮",
    "GPU": "鸡皮优",
    "HTML": "诶奇踢艾姆艾尔",
    "HTTP": "诶奇踢踢皮",
    "HTTPS": "诶奇踢踢皮艾斯",
    "ID": "爱迪",
    "IP": "爱皮",
    "IT": "爱踢",
    "JSON": "杰森",
    "KPI": "凯皮爱",
    "LED": "艾尔伊迪",
    "LLM": "艾尔艾尔艾姆",
    "MP3": "艾姆皮三",
    "MP4": "艾姆皮四",
    "NBA": "恩比诶",
    "OK": "欧凯",
    "OS": "欧艾斯",
    "PC": "皮西",
    "PDF": "皮迪艾夫",
    "PPT": "皮皮踢",
    "QQ": "秋秋",
    "RAM": "瑞姆",
    "SDK": "艾斯迪凯",
    "SIM": "西姆",
    "SQL": "艾斯秋艾尔",
    "TTS": "踢踢艾斯",
    "TV": "踢威",
    "UI": "优爱",
    "URL": "优阿尔艾尔",
    "USB": "优艾斯比",
    "VIP": "威爱皮",
    "VR": "威阿尔",
    "WASM": "瓦森",
    "WAV": "威夫",
    "WIFI": "歪fai",
    "WiFi": "歪fai",
    "Wi-Fi": "歪fai",
    "5G": "五鸡",
    "4G": "四鸡",
    "4K": "四凯",
    "3D": "三迪",
    "2D": "二迪",
}

_LETTER_TO_CN = {
    "A": "诶", "B": "比", "C": "西", "D": "迪", "E": "伊", "F": "艾夫",
    "G": "鸡", "H": "诶奇", "I": "爱", "J": "杰", "K": "凯", "L": "艾尔",
    "M": "艾姆", "N": "恩", "O": "欧", "P": "皮", "Q": "秋", "R": "阿尔",
    "S": "艾斯", "T": "踢", "U": "优", "V": "威", "W": "达布溜", "X": "艾克斯",
    "Y": "歪", "Z": "贼",
}


def digits_verbal(s: str, phone_mode: bool = False) -> str:
    """Read digits one by one (for years, codes, phone numbers)."""
    out = []
    for ch in s:
        if ch.isdigit():
            if phone_mode and ch == "1":
                out.append("幺")
            else:
                out.append(_DIGITS[int(ch)])
    return "".join(out)


def int_to_cn(n: int, use_liang: bool = False) -> str:
    """Convert a non-negative integer to natural Mandarin Chinese."""
    if n < 0:
        return "负" + int_to_cn(-n, use_liang=use_liang)
    if n == 0:
        return "零"
    if n == 2 and use_liang:
        return "两"

    def section(val: int, is_top: bool) -> str:
        if val == 0:
            return ""
        parts = []
        zero_pending = False
        digits = [(val // (10 ** i)) % 10 for i in range(3, -1, -1)]
        for idx, d in enumerate(digits):
            pos = 3 - idx
            if d == 0:
                if parts:
                    zero_pending = True
            else:
                if zero_pending:
                    parts.append("零")
                    zero_pending = False
                if d == 1 and pos == 1 and is_top and not parts:
                    parts.append("十")
                elif d == 2 and pos in (2, 3) and (not parts or is_top):
                    parts.append("两" + _UNITS_SMALL[pos])
                else:
                    parts.append(_DIGITS[d] + _UNITS_SMALL[pos])
        return "".join(parts)

    groups = []
    temp = n
    while temp > 0:
        groups.append(temp % 10000)
        temp //= 10000

    out = []
    need_zero = False
    for i in range(len(groups) - 1, -1, -1):
        g = groups[i]
        is_top = (i == len(groups) - 1)
        if g == 0:
            if out:
                need_zero = True
        else:
            if need_zero or (out and g < 1000):
                if not (out and out[-1].endswith("零")):
                    out.append("零")
            need_zero = False
            if g == 2 and is_top and i >= 1:
                out.append("两" + _UNITS_BIG[i])
            else:
                out.append(section(g, is_top) + _UNITS_BIG[i])
    return "".join(out)


def number_to_cn(num_str: str, use_liang: bool = False) -> str:
    """Convert signed integer or decimal string to natural Mandarin."""
    neg = num_str.startswith("-")
    if neg or num_str.startswith("+"):
        num_str = num_str[1:]
    prefix = "负" if neg else ""
    if "." in num_str:
        whole, frac = num_str.split(".", 1)
        whole_cn = int_to_cn(int(whole)) if whole else "零"
        return prefix + whole_cn + "点" + digits_verbal(frac)
    if len(num_str) > 1 and num_str.startswith("0"):
        return prefix + digits_verbal(num_str)
    val = int(num_str)
    if val >= 10 ** 12:
        return prefix + digits_verbal(num_str)
    return prefix + int_to_cn(val, use_liang=use_liang)


_UNIT_PATTERN = "|".join(re.escape(u) for u, _ in _MEASURE_UNITS)
_UNIT_MAP = dict(_MEASURE_UNITS)


def normalize_text(text: str) -> str:
    """Deterministic Mandarin Chinese Text Normalization (TN).

    Handles dates, times, temperatures, currency, percentages, fractions, phone numbers,
    ranges, units, decimals/integers, and common acronyms.
    """
    t = unicodedata.normalize("NFKC", text).strip()
    if not t:
        return ""

    # Normalize ASCII punctuation into consistent CJK or standard forms while preserving decimals.
    t = t.replace("...", "……").replace("——", "，").replace("—", "，").replace("–", "-")

    # 1. Phone numbers like 138-0013-8000 or 400-800-1234
    t = re.sub(
        r"(?<!\d)(\d{3,4})-(\d{3,4})-(\d{4})(?!\d)",
        lambda m: digits_verbal(m.group(1), True) + "，" + digits_verbal(m.group(2), True) + "，" + digits_verbal(m.group(3), True),
        t,
    )

    # 2. ISO Dates: 2026-12-19 or 2026/12/19
    t = re.sub(
        r"(?<!\d)(\d{4})[-/](\d{1,2})[-/](\d{1,2})(?!\d)",
        lambda m: f"{digits_verbal(m.group(1))}年{int_to_cn(int(m.group(2)))}月{int_to_cn(int(m.group(3)))}日",
        t,
    )

    # 3. Year: 2026年 -> 二零二六年
    t = re.sub(r"(?<!\d)(\d{4})年", lambda m: digits_verbal(m.group(1)) + "年", t)

    # 4. Times: 14:30(:05) -> 十四点三十分(零五秒)
    def _time_sub(m: re.Match) -> str:
        h, mi, sec = int(m.group(1)), int(m.group(2)), m.group(3)
        h_cn = "两" if h == 2 else int_to_cn(h)
        if sec is not None:
            s_val = int(sec)
            m_cn = "零" + int_to_cn(mi) if 0 < mi < 10 else int_to_cn(mi)
            s_cn = "零" + int_to_cn(s_val) if 0 < s_val < 10 else int_to_cn(s_val)
            return f"{h_cn}点{m_cn}分{s_cn}秒"
        if mi == 0:
            return f"{h_cn}点"
        m_cn = ("零" + int_to_cn(mi)) if mi < 10 else int_to_cn(mi)
        return f"{h_cn}点{m_cn}分"

    t = re.sub(r"(?<!\d)(\d{1,2}):(\d{2})(?::(\d{2}))?(?!\d)", _time_sub, t)

    # 5. Temperature with negative sign: -5℃ -> 零下五摄氏度
    t = re.sub(
        r"(?<!\d)-(\d+(?:\.\d+)?)\s*(℃|°C|°F|度)",
        lambda m: "零下" + number_to_cn(m.group(1)) + _UNIT_MAP.get(m.group(2), m.group(2)),
        t,
    )

    # 6. Currency: ¥128.5 / ￥50 / $100
    t = re.sub(r"[¥￥]\s*(\d+(?:\.\d+)?)", lambda m: number_to_cn(m.group(1), use_liang=True) + "元", t)
    t = re.sub(r"\$\s*(\d+(?:\.\d+)?)", lambda m: number_to_cn(m.group(1), use_liang=True) + "美元", t)

    # 7. Percentages: 35.6% -> 百分之三十五点六
    t = re.sub(r"(-?\d+(?:\.\d+)?)%", lambda m: "百分之" + number_to_cn(m.group(1)), t)

    # 8. Fractions: 3/4 -> 四分之三
    t = re.sub(
        r"(?<!\d)(\d+)/(\d+)(?!\d)",
        lambda m: f"{int_to_cn(int(m.group(2)))}分之{int_to_cn(int(m.group(1)))}",
        t,
    )

    # 9. Numeric ranges: 3-5 / 3~5 -> 三到五
    t = re.sub(
        r"(?<!\d)(\d+(?:\.\d+)?)\s*[-~～]\s*(\d+(?:\.\d+)?)(?!\d)",
        lambda m: f"{number_to_cn(m.group(1))}到{number_to_cn(m.group(2))}",
        t,
    )

    # 10. Known alphanumeric tokens before unit substitution (e.g. 5G, 4K, 3D, Wi-Fi)
    for k in sorted(_ACRONYM_READINGS, key=len, reverse=True):
        t = re.sub(rf"(?<![A-Za-z0-9]){re.escape(k)}(?![A-Za-z0-9])", _ACRONYM_READINGS[k], t)

    # 11. Numbers followed by scientific/measurement units: 12km -> 十二公里
    t = re.sub(
        rf"(?<!\d)(-?\d+(?:\.\d+)?)\s*({_UNIT_PATTERN})(?![A-Za-z0-9])",
        lambda m: number_to_cn(m.group(1), use_liang=True) + _UNIT_MAP[m.group(2)],
        t,
    )

    # 12. Remaining numbers (check following Hanzi for 两 vs 二; long digit strings >= 7 read verbally)
    def _num_sub(m: re.Match) -> str:
        num = m.group(1)
        tail = t[m.end():m.end() + 2]
        if "." not in num and not num.startswith("-") and len(num) >= 7:
            return digits_verbal(num, phone_mode=(len(num) == 11 and num.startswith("1")))
        use_liang = (num == "2") and (tail[:2] in _LIANG_FOLLOWERS or tail[:1] in _LIANG_FOLLOWERS)
        return number_to_cn(num, use_liang=use_liang)

    t = re.sub(r"(?<!\d)(-?\d+(?:\.\d+)?)(?!\d)", _num_sub, t)

    # 13. Spell out remaining short all-caps acronyms (2-5 ASCII uppercase letters)
    t = re.sub(
        r"(?<![A-Za-z])([A-Z]{2,5})(?![A-Za-z])",
        lambda m: "".join(_LETTER_TO_CN[c] for c in m.group(1)),
        t,
    )

    # Fix special colloquial token left over from WiFi
    t = t.replace("歪fai", "歪发")

    return t


# ---------------------------------------------------------------------------
# Tone Sandhi, Neutral/Light Tone (轻声), Erhua (儿化) & Prosodic Breaks
# ---------------------------------------------------------------------------

# Always-neutral grammatical particles & sentence-final modal particles.
_NEUTRAL_PARTICLES = frozenset((
    "的", "地", "得", "了", "着", "过", "吗", "呢", "吧", "啊", "呀", "哇",
    "哦", "嘛", "啦", "哪", "呗", "咧", "们", "么", "罢",
))

# Common 2+ char lexical words whose final syllable is light tone (轻声) in Standard Mandarin.
_LIGHT_TONE_LAST_WORDS = frozenset((
    "东西", "地道", "大意", "明白", "厉害", "朋友", "月亮", "清楚", "客气", "玻璃",
    "衣服", "衣裳", "耳朵", "眼睛", "先生", "小姐", "关系", "意思", "知道", "地方",
    "时候", "事情", "什么", "怎么", "这么", "那么", "没有", "觉得", "告诉", "认识",
    "喜欢", "舒服", "漂亮", "干净", "暖和", "便宜", "热闹", "实在", "答应", "打听",
    "琢磨", "包袱", "本事", "裁缝", "窗户", "聪明", "大夫", "耽误", "豆腐", "风筝",
    "功夫", "姑娘", "故事", "习惯", "行李", "糊涂", "活泼", "家伙", "讲究", "困难",
    "喇叭", "利落", "粮食", "萝卜", "麻烦", "马虎", "买卖", "毛病", "玫瑰", "蘑菇",
    "脑袋", "能耐", "葡萄", "欺负", "亲戚", "商量", "石榴", "收拾", "爽快", "痛快",
    "头发", "委屈", "位置", "尾巴", "西瓜", "稀罕", "消息", "小心", "笑话", "休息",
    "学生", "学问", "照顾", "指甲", "庄稼", "自然", "谢谢", "看看", "听听", "说说",
    "想想", "走走", "坐坐", "聊聊", "试试", "问问", "找找", "帮帮", "歇歇", "转转",
    "妈妈", "爸爸", "哥哥", "姐姐", "弟弟", "妹妹", "爷爷", "奶奶", "叔叔", "阿姨",
    "舅舅", "姑姑", "公公", "婆婆", "宝宝", "娃娃", "星星", "猩猩", "慢慢", "好好",
    "咱们", "我们", "你们", "他们", "她们", "它们", "人们", "这里", "那里", "哪里",
    "上面", "下面", "前面", "后面", "里面", "外面", "旁边", "中间", "左边", "右边",
    "早上", "晚上", "中午", "下午", "上午", "今天", "明天", "昨天", "今年", "去年",
    "明年", "出去", "进来", "过来", "过去", "起来", "下去", "回来", "回去", "出来",
    "进去", "上来", "上去", "下来", "不错", "不行", "可以", "应该", "已经", "可是",
    "但是", "因为", "所以", "如果", "虽然", "不过", "还是", "或者", "其实", "原来",
    "非常", "特别", "比较", "稍微", "大概", "可能", "一定", "必须", "需要", "开始",
    "结束", "继续", "准备", "打算", "希望", "相信", "忘记", "记得", "发现", "感觉",
    "觉得", "看见", "听见", "遇到", "碰到", "找到", "拿到", "收到", "送到", "带到",
    "桌子", "椅子", "杯子", "盘子", "筷子", "勺子", "刀子", "剪子", "镜子", "梳子",
    "刷子", "袋子", "盒子", "箱子", "瓶子", "罐子", "桶子", "篮子", "帽子", "鞋子",
    "袜子", "裤子", "裙子", "袖子", "领子", "扣子", "带子", "绳子", "链子", "钉子",
    "锤子", "梯子", "轮子", "车子", "房子", "屋子", "院子", "村子", "镇子", "城子",
    "园子", "林子", "山子", "石子", "沙子", "泥子", "土子", "木子", "竹子", "叶子",
    "果子", "种子", "茄子", "橘子", "橙子", "柚子", "桃子", "李子", "杏子", "柿子",
    "枣子", "栗子", "瓜子", "豆子", "麦子", "稻子", "谷子", "米子", "面子", "饺子",
    "包子", "粽子", "团子", "丸子", "饼子", "糕子", "糖子", "盐子", "油子", "醋子",
    "孩子", "儿子", "孙子", "侄子", "外甥", "小伙子", "老头子", "胖子", "瘦子", "个子",
    "身子", "肚子", "腰子", "脖子", "嗓子", "鼻子", "嘴巴", "舌头", "牙子", "胡子",
    "辫子", "影子", "样子", "法子", "点子", "路子", "门子", "窗子", "架子", "摊子",
    "铺子", "馆子", "亭子", "台子", "牌子", "旗子", "章子", "票子", "银子", "金子",
    "珠子", "玉子", "石子", "砖子", "瓦子", "板子", "条子", "片子", "块子", "段子",
    "句子", "词子", "字子", "册子", "本子", "稿子", "曲子", "调子", "拍子", "步子",
    "日子", "月子", "年子", "阵子", "一下子", "一会儿", "石头", "木头", "骨头", "拳头",
    "舌头", "枕头", "馒头", "芋头", "蒜头", "葱头", "罐头", "砖头", "念头", "甜头",
    "苦头", "看头", "想头", "盼头", "劲头", "兆头", "彩头", "势头", "风头", "派头",
    "里头", "外头", "上头", "下头", "前头", "后头", "东头", "西头", "南头", "北头",
    "多么", "怎么", "这么", "那么", "什么", "要么", "干嘛", "好吧", "行吧", "对吧",
))

# Remove words where last syllable is NOT actually light tone in Standard Mandarin.
_LIGHT_TONE_EXCEPTIONS = frozenset((
    "不错", "不行", "可以", "应该", "已经", "可是", "但是", "因为", "所以", "如果",
    "虽然", "不过", "还是", "或者", "其实", "原来", "非常", "特别", "比较", "稍微",
    "大概", "可能", "一定", "必须", "需要", "开始", "结束", "继续", "准备", "打算",
    "希望", "相信", "忘记", "发现", "感觉", "遇到", "碰到", "找到", "拿到", "收到",
    "送到", "带到", "今天", "明天", "昨天", "今年", "去年", "明年", "上午", "下午",
    "中午", "旁边", "中间", "左边", "右边", "位置", "自然", "困难", "普通", "位置",
    "这里", "那里", "哪里", "慢慢", "好好", "一会儿",
))
_LIGHT_TONE_LAST_WORDS = _LIGHT_TONE_LAST_WORDS - _LIGHT_TONE_EXCEPTIONS

# Non-erhua words containing '儿' (must NOT merge into host syllable as 'rr').
_NON_ERHUA_WORDS = frozenset((
    "儿童", "儿子", "女儿", "而且", "偶尔", "幼儿", "幼儿园", "婴儿", "胎儿", "孤儿",
    "少儿", "健儿", "宠儿", "弃儿", "儿歌", "儿科", "儿戏", "儿女", "儿媳", "儿孙",
    "产儿", "新生儿", "男儿", "孩儿", "鱼儿", "鸟儿", "花儿",  # Note: keep 花儿/鸟儿/鱼儿 as erhua below!
))
_NON_ERHUA_WORDS = frozenset((
    "儿童", "儿子", "女儿", "而且", "偶尔", "幼儿", "幼儿园", "婴儿", "胎儿", "孤儿",
    "少儿", "健儿", "宠儿", "弃儿", "儿歌", "儿科", "儿戏", "儿女", "儿媳", "儿孙",
    "产儿", "新生儿", "男儿", "高尔夫", "马尔代夫", "阿尔卑斯", "哈尔滨", "贝尔",
    "诺贝尔", "首尔", "尼泊尔", "厄瓜多尔", "安道尔", "塞尔维亚", "威尔士", "英特尔",
    "戴尔", "海尔", "沃尔玛", "福尔摩斯", "尔等", "出尔反尔", "不过尔尔", "莞尔",
    "卓尔", "荷尔蒙", "布尔", "摩尔", "焦耳", "库尔德", "喀布尔", "蒙特利尔", "塞舌尔",
))

# High-frequency polyphone phrase overrides for pypinyin fallback accuracy (also helps g2pw edge cases).
_POLYPHONE_PHRASES = {
    "银行": ["yin2", "hang2"],
    "行长": ["hang2", "zhang3"],
    "行业": ["hang2", "ye4"],
    "同行": ["tong2", "hang2"],
    "行列": ["hang2", "lie4"],
    "行走": ["xing2", "zou3"],
    "行动": ["xing2", "dong4"],
    "行为": ["xing2", "wei2"],
    "行人": ["xing2", "ren2"],
    "不行": ["bu4", "xing2"],
    "很行": ["hen3", "xing2"],
    "也行": ["ye3", "xing2"],
    "都行": ["dou1", "xing2"],
    "还行": ["hai2", "xing2"],
    "真行": ["zhen1", "xing2"],
    "太行": ["tai4", "xing2"],
    "挺行": ["ting3", "xing2"],
    "可行": ["ke3", "xing2"],
    "就行": ["jiu4", "xing2"],
    "才行": ["cai2", "xing2"],
    "音乐": ["yin1", "yue4"],
    "乐器": ["yue4", "qi4"],
    "乐队": ["yue4", "dui4"],
    "乐曲": ["yue4", "qu3"],
    "快乐": ["kuai4", "le4"],
    "乐观": ["le4", "guan1"],
    "乐趣": ["le4", "qu4"],
    "乐坏": ["le4", "huai4"],
    "乐呵": ["le4", "he5"],
    "乐意": ["le4", "yi4"],
    "乐园": ["le4", "yuan2"],
    "重复": ["chong2", "fu4"],
    "重新": ["chong2", "xin1"],
    "重叠": ["chong2", "die2"],
    "重要": ["zhong4", "yao4"],
    "重量": ["zhong4", "liang4"],
    "重大": ["zhong4", "da4"],
    "长大": ["zhang3", "da4"],
    "成长": ["cheng2", "zhang3"],
    "校长": ["xiao4", "zhang3"],
    "市长": ["shi4", "zhang3"],
    "长度": ["chang2", "du4"],
    "长期": ["chang2", "qi1"],
    "长城": ["chang2", "cheng2"],
    "很长": ["hen3", "chang2"],
    "太长": ["tai4", "chang2"],
    "多长": ["duo1", "chang2"],
    "好长": ["hao3", "chang2"],
    "变长": ["bian4", "chang2"],
    "加长": ["jia1", "chang2"],
    "拉长": ["la1", "chang2"],
    "延长": ["yan2", "chang2"],
    "长短": ["chang2", "duan3"],
    "长远": ["chang2", "yuan3"],
    "长久": ["chang2", "jiu3"],
    "长途": ["chang2", "tu2"],
    "长跑": ["chang2", "pao3"],
    "长江": ["chang2", "jiang1"],
    "留得": ["liu2", "de5"],
    "盛了": ["cheng2", "le5"],
    "盛一碗": ["cheng2", "yi4", "wan3"],
    "盛饭": ["cheng2", "fan4"],
    "盛汤": ["cheng2", "tang1"],
    "盛菜": ["cheng2", "cai4"],
    "盛粥": ["cheng2", "zhou1"],
    "盛水": ["cheng2", "shui3"],
    "盛满": ["cheng2", "man3"],
    "盛出": ["cheng2", "chu1"],
    "大夫": ["dai4", "fu5"],
    "还给": ["huan2", "gei3"],
    "数了": ["shu3", "le5"],
    "数一数二": ["shu3", "yi4", "shu3", "er4"],
    "背着": ["bei1", "zhe5"],
    "干脆": ["gan1", "cui4"],
    "太差": ["tai4", "cha4"],
    "很差": ["hen3", "cha4"],
    "真差": ["zhen1", "cha4"],
    "最差": ["zui4", "cha4"],
    "较差": ["jiao4", "cha4"],
    "更差": ["geng4", "cha4"],
    "差劲": ["cha4", "jin4"],
    "差评": ["cha4", "ping2"],
    "差点": ["cha4", "dian3"],
    "差一点": ["cha4", "yi4", "dian3"],
    "差远": ["cha4", "yuan3"],
    "好货": ["hao3", "huo4"],
    "会计": ["kuai4", "ji4"],
    "会议": ["hui4", "yi4"],
    "调整": ["tiao2", "zheng3"],
    "调节": ["tiao2", "jie2"],
    "空调": ["kong1", "tiao2"],
    "调查": ["diao4", "cha2"],
    "调动": ["diao4", "dong4"],
    "声调": ["sheng1", "diao4"],
    "语调": ["yu3", "diao4"],
    "方便": ["fang1", "bian4"],
    "便宜": ["pian2", "yi5"],
    "好奇": ["hao4", "qi2"],
    "爱好": ["ai4", "hao4"],
    "好客": ["hao4", "ke4"],
    "好像": ["hao3", "xiang4"],
    "好处": ["hao3", "chu4"],
    "觉得": ["jue2", "de5"],
    "感觉": ["gan3", "jue2"],
    "睡觉": ["shui4", "jiao4"],
    "午觉": ["wu3", "jiao4"],
    "穿着": ["chuan1", "zhe5"],
    "着急": ["zhao2", "ji2"],
    "着火": ["zhao2", "huo3"],
    "着迷": ["zhao2", "mi2"],
    "着陆": ["zhuo2", "lu4"],
    "沉着": ["chen2", "zhuo2"],
    "穿着打扮": ["chuan1", "zhuo2", "da3", "ban4"],
    "首都": ["shou3", "du1"],
    "都市": ["du1", "shi4"],
    "成都": ["cheng2", "du1"],
    "都是": ["dou1", "shi4"],
    "都有": ["dou1", "you3"],
    "都会": ["dou1", "hui4"],
    "处理": ["chu3", "li3"],
    "相处": ["xiang1", "chu3"],
    "到处": ["dao4", "chu4"],
    "地方": ["di4", "fang5"],
    "地道": ["di4", "dao5"],
    "目的": ["mu4", "di4"],
    "的确": ["di2", "que4"],
    "打车": ["da3", "che1"],
    "一打": ["yi4", "da2"],
    "数量": ["shu4", "liang4"],
    "数学": ["shu4", "xue2"],
    "数字": ["shu4", "zi4"],
    "数不清": ["shu3", "bu5", "qing1"],
    "数一数": ["shu3", "yi5", "shu3"],
    "几乎": ["ji1", "hu1"],
    "茶几": ["cha2", "ji1"],
    "几个": ["ji3", "ge4"],
    "几岁": ["ji3", "sui4"],
    "朝代": ["chao2", "dai4"],
    "朝着": ["chao2", "zhe5"],
    "朝阳": ["zhao1", "yang2"],
    "朝气": ["zhao1", "qi4"],
    "难过": ["nan2", "guo4"],
    "困难": ["kun4", "nan5"],
    "灾难": ["zai1", "nan4"],
    "逃难": ["tao2", "nan4"],
    "还钱": ["huan2", "qian2"],
    "归还": ["gui1", "huan2"],
    "还有": ["hai2", "you3"],
    "还是": ["hai2", "shi4"],
    "还没": ["hai2", "mei2"],
    "背诵": ["bei4", "song4"],
    "背景": ["bei4", "jing3"],
    "背包": ["bei1", "bao1"],
    "背负": ["bei1", "fu4"],
    "应该": ["ying1", "gai1"],
    "应当": ["ying1", "dang1"],
    "应用": ["ying4", "yong4"],
    "答应": ["da1", "ying5"],
    "反应": ["fan3", "ying4"],
    "供应": ["gong1", "ying4"],
    "提供": ["ti2", "gong1"],
    "供奉": ["gong4", "feng4"],
    "口供": ["kou3", "gong4"],
    "称呼": ["cheng1", "hu1"],
    "名称": ["ming2", "cheng1"],
    "称心": ["chen4", "xin1"],
    "对称": ["dui4", "chen4"],
    "相处": ["xiang1", "chu3"],
    "相信": ["xiang1", "xin4"],
    "互相": ["hu4", "xiang1"],
    "照片": ["zhao4", "pian4"],
    "相片": ["xiang4", "pian4"],
    "相机": ["xiang4", "ji1"],
    "长相": ["zhang3", "xiang4"],
    "和蔼": ["he2", "ai3"],
    "和平": ["he2", "ping2"],
    "暖和": ["nuan3", "huo5"],
    "掺和": ["chan1", "huo5"],
    "附和": ["fu4", "he4"],
    "和面": ["huo2", "mian4"],
    "垃圾": ["la1", "ji1"],
    "星期": ["xing1", "qi1"],
    "研究": ["yan2", "jiu1"],
    "质量": ["zhi4", "liang4"],
    "企图": ["qi3", "tu2"],
    "法国": ["fa3", "guo2"],
    "俄罗斯": ["e2", "luo2", "si1"],
    "亚洲": ["ya4", "zhou1"],
    "主角": ["zhu3", "jue2"],
    "成绩": ["cheng2", "ji4"],
    "综合": ["zong1", "he2"],
    "危险": ["wei1", "xian3"],
    "企业": ["qi3", "ye4"],
    "得罪": ["de2", "zui4"],
    "得到": ["de2", "dao4"],
    "得分": ["de2", "fen1"],
    "不得不": ["bu4", "de2", "bu4"],
    "觉得": ["jue2", "de5"],
    "记得": ["ji4", "de5"],
    "懂得": ["dong3", "de5"],
    "免得": ["mian3", "de5"],
    "省得": ["sheng3", "de5"],
    "懒得": ["lan3", "de5"],
    "总得": ["zong3", "dei3"],
    "还得": ["hai2", "dei3"],
    "可得": ["ke3", "dei3"],
    "非得": ["fei1", "dei3"],
    "就得": ["jiu4", "dei3"],
    "只得": ["zhi3", "dei3"],
    "降落": ["jiang4", "luo4"],
    "降低": ["jiang4", "di1"],
    "降温": ["jiang4", "wen1"],
    "投降": ["tou2", "xiang2"],
    "强迫": ["qiang3", "po4"],
    "勉强": ["mian3", "qiang3"],
    "强大": ["qiang2", "da4"],
    "强调": ["qiang2", "diao4"],
    "倔强": ["jue2", "jiang4"],
    "参加": ["can1", "jia1"],
    "参考": ["can1", "kao3"],
    "人参": ["ren2", "shen1"],
    "参差": ["cen1", "ci1"],
    "差别": ["cha1", "bie2"],
    "差距": ["cha1", "ju4"],
    "差不多": ["cha4", "bu5", "duo1"],
    "出差": ["chu1", "chai1"],
    "差遣": ["chai1", "qian3"],
    "盛开": ["sheng4", "kai1"],
    "盛大": ["sheng4", "da4"],
    "藏起来": ["cang2", "qi3", "lai5"],
    "收藏": ["shou1", "cang2"],
    "宝藏": ["bao3", "zang4"],
    "西藏": ["xi1", "zang4"],
    "省会": ["sheng3", "hui4"],
    "节省": ["jie2", "sheng3"],
    "反省": ["fan3", "xing3"],
    "不省人事": ["bu4", "xing3", "ren2", "shi4"],
    "传记": ["zhuan4", "ji4"],
    "自传": ["zi4", "zhuan4"],
    "传统": ["chuan2", "tong3"],
    "传播": ["chuan2", "bo1"],
    "转动": ["zhuan4", "dong4"],
    "旋转": ["xuan2", "zhuan3"],
    "转身": ["zhuan3", "shen1"],
    "转移": ["zhuan3", "yi2"],
    "转弯": ["zhuan3", "wan1"],
    "露面": ["lou4", "mian4"],
    "露馅": ["lou4", "xian4"],
    "暴露": ["bao4", "lu4"],
    "露水": ["lu4", "shui3"],
    "揭露": ["jie1", "lu4"],
    "薄弱": ["bo2", "ruo4"],
    "微薄": ["wei1", "bo2"],
    "薄荷": ["bo4", "he5"],
    "薄饼": ["bao2", "bing3"],
    "太薄": ["tai4", "bao2"],
    "血汗": ["xue4", "han4"],
    "血液": ["xue4", "ye4"],
    "血压": ["xue4", "ya1"],
    "流血": ["liu2", "xie3"],
    "吐血": ["tu4", "xie3"],
    "校对": ["jiao4", "dui4"],
    "校准": ["jiao4", "zhun3"],
    "学校": ["xue2", "xiao4"],
    "校园": ["xue2", "yuan2"],
    "模型": ["mo2", "xing2"],
    "模式": ["mo2", "shi4"],
    "模仿": ["mo2", "fang3"],
    "模样": ["mu2", "yang4"],
    "模具": ["mu2", "ju4"],
    "模板": ["mu2", "ban3"],
    "宿舍": ["su4", "she4"],
    "一宿": ["yi4", "xiu3"],
    "星宿": ["xing1", "xiu4"],
    "干活": ["gan4", "huo2"],
    "干活儿": ["gan4", "huo2", "er5"],
    "干净": ["gan1", "jing5"],
    "干燥": ["gan1", "zao4"],
    "饼干": ["bing3", "gan1"],
    "干部": ["gan4", "bu4"],
    "干嘛": ["gan4", "ma5"],
    "空隙": ["kong4", "xi4"],
    "空闲": ["kong4", "xian2"],
    "空气": ["kong1", "qi4"],
    "空间": ["kong1", "jian1"],
    "天空": ["tian1", "kong1"],
    "没空": ["mei2", "kong4"],
    "有空": ["you3", "kong4"],
    "只得": ["zhi3", "dei3"],
    "只有": ["zhi3", "you3"],
    "只是": ["zhi3", "shi4"],
    "一只": ["yi4", "zhi1"],
    "船只": ["chuan2", "zhi1"],
    "种树": ["zhong4", "shu4"],
    "种植": ["zhong4", "zhi2"],
    "种子": ["zhong3", "zi5"],
    "种类": ["zhong3", "lei4"],
    "品种": ["pin3", "zhong3"],
    "各种": ["ge4", "zhong3"],
    "分别": ["fen1", "bie2"],
    "分钟": ["fen1", "zhong1"],
    "分享": ["fen1", "xiang3"],
    "分析": ["fen1", "xi1"],
    "成分": ["cheng2", "fen4"],
    "身份": ["shen1", "fen4"],
    "水分": ["shui3", "fen4"],
    "过分": ["guo4", "fen4"],
    "充分": ["chong1", "fen4"],
    "缘分": ["yuan2", "fen4"],
    "部分": ["bu4", "fen4"],
    "切菜": ["qie1", "cai4"],
    "切割": ["qie1", "ge1"],
    "亲切": ["qin1", "qie4"],
    "密切": ["mi4", "qie4"],
    "一切": ["yi2", "qie4"],
    "确切": ["que4", "qie4"],
    "急切": ["ji2", "qie4"],
    "尽快": ["jin3", "kuai4"],
    "尽量": ["jin3", "liang4"],
    "尽管": ["jin3", "guan3"],
    "尽头": ["jin4", "tou2"],
    "尽力": ["jin4", "li4"],
    "无尽": ["wu2", "jin4"],
    "发觉": ["fa1", "jue2"],
    "发展": ["fa1", "zhan3"],
    "发现": ["fa1", "xian4"],
    "理发": ["li3", "fa4"],
    "白发": ["bai2", "fa4"],
    "长发": ["chang2", "fa4"],
    "头发": ["tou2", "fa5"],
    "看守": ["kan1", "shou3"],
    "看护": ["kan1", "hu4"],
    "看门": ["kan1", "men2"],
    "看见": ["kan4", "jian4"],
    "看书": ["kan4", "shu1"],
    "看着": ["kan4", "zhe5"],
    "散步": ["san4", "bu4"],
    "散发": ["san4", "fa1"],
    "分散": ["fen1", "san4"],
    "松散": ["song1", "san3"],
    "零散": ["ling2", "san3"],
    "散文": ["san3", "wen2"],
    "禁不住": ["jin1", "bu5", "zhu4"],
    "情不自禁": ["qing2", "bu4", "zi4", "jin1"],
    "禁止": ["jin4", "zhi3"],
    "严禁": ["yan2", "jin4"],
    "系鞋带": ["ji4", "xie2", "dai4"],
    "系统": ["xi4", "tong3"],
    "联系": ["lian2", "xi4"],
    "关系": ["guan1", "xi5"],
    "系列": ["xi4", "lie4"],
    "系上": ["ji4", "shang4"],
    "假期": ["jia4", "qi1"],
    "放假": ["fang4", "jia4"],
    "请假": ["qing3", "jia4"],
    "暑假": ["shu3", "jia4"],
    "寒假": ["han2", "jia4"],
    "假如": ["jia3", "ru2"],
    "假设": ["jia3", "she4"],
    "真假": ["zhen1", "jia3"],
    "假装": ["jia3", "zhuang1"],
    "倒茶": ["dao4", "cha2"],
    "倒水": ["dao4", "shui3"],
    "倒车": ["dao4", "che1"],
    "倒计时": ["dao4", "ji4", "shi2"],
    "倒立": ["dao4", "li4"],
    "倒塌": ["dao3", "ta1"],
    "摔倒": ["shuai1", "dao3"],
    "倒闭": ["dao3", "bi4"],
    "晕倒": ["yun1", "dao3"],
    "打倒": ["da3", "dao3"],
    "答应": ["da1", "ying5"],
    "回答": ["hui2", "da2"],
    "答案": ["da2", "an4"],
    "问答": ["wen4", "da2"],
    "曲折": ["qu1", "zhe2"],
    "弯曲": ["wan1", "qu1"],
    "曲线": ["qu1", "xian4"],
    "歌曲": ["ge1", "qu3"],
    "曲子": ["qu3", "zi5"],
    "曲调": ["qu3", "diao4"],
    "弹琴": ["tan2", "qin2"],
    "弹性": ["tan2", "xing4"],
    "反弹": ["fan3", "tan2"],
    "子弹": ["zi3", "dan4"],
    "炸弹": ["zha4", "dan4"],
    "导弹": ["dao3", "dan4"],
    "弹药": ["dan4", "yao4"],
    "率领": ["shuai4", "ling3"],
    "坦率": ["tan3", "shuai4"],
    "效率": ["xiao4", "lv4"],
    "频率": ["pin2", "lv4"],
    "概率": ["gai4", "lv4"],
    "汇率": ["hui4", "lv4"],
    "采样率": ["cai3", "yang4", "lv4"],
    "实时率": ["shi2", "shi2", "lv4"],
    "积累": ["ji1", "lei3"],
    "累积": ["lei3", "ji1"],
    "劳累": ["lao2", "lei4"],
    "好累": ["hao3", "lei4"],
    "累了": ["lei4", "le5"],
    "连累": ["lian2", "lei3"],
    "牵累": ["qian1", "lei3"],
    "稍微": ["shao1", "wei1"],
    "稍等": ["shao1", "deng3"],
    "稍后": ["shao1", "hou4"],
    "兴致": ["xing4", "zhi4"],
    "高兴": ["gao1", "xing4"],
    "兴趣": ["xing4", "qu4"],
    "兴奋": ["xing1", "fen4"],
    "复兴": ["fu4", "xing1"],
    "兴旺": ["xing1", "wang4"],
    "作为": ["zuo4", "wei2"],
    "因为": ["yin1", "wei4"],
    "为了": ["wei4", "le5"],
    "为什么": ["wei4", "shen2", "me5"],
    "以为": ["yi3", "wei2"],
    "认为": ["ren4", "wei2"],
    "成为": ["cheng2", "wei2"],
    "行为": ["xing2", "wei2"],
    "为人": ["wei2", "ren2"],
    "为止": ["wei2", "zhi3"],
    "给予": ["ji3", "yu3"],
    "供给": ["gong1", "ji3"],
    "自给自足": ["zi4", "ji3", "zi4", "zu2"],
    "给你": ["gei3", "ni3"],
    "给我": ["gei3", "wo3"],
    "载重": ["zai4", "zhong4"],
    "下载": ["xia4", "zai3"],
    "加载": ["jia1", "zai3"],
    "搭载": ["da1", "zai4"],
    "记载": ["ji4", "zai3"],
    "转载": ["zhuan3", "zai3"],
    "三年五载": ["san1", "nian2", "wu3", "zai3"],
    "一载": ["yi4", "zai3"],
}

# Pause / phrase-break trigger words (insert <sp> before them inside long unpunctuated clauses).
_PROSODY_BREAK_BEFORE = frozenset((
    "但是", "不过", "然而", "可是", "而且", "并且", "因为", "所以", "如果", "只要",
    "虽然", "尽管", "或者", "还是", "然后", "接着", "同时", "此外", "另外", "因此",
    "于是", "甚至", "否则", "以免", "为了", "关于", "对于", "通过", "根据", "按照",
))

_HANZI_RE = re.compile(r"[\u4e00-\u9fff]")
_COMMA_PAUSE = frozenset(("，", ",", "、", "；", ";", "：", ":", "。", "."))
_CLOSING = frozenset(("」", "』", "）", ")", "】", "〉", "》", "\"", "'", "”", "’"))
_OPENING = frozenset(("「", "『", "（", "(", "【", "〈", "《", "“", "‘"))
_ENDS = frozenset(("。", "．", "！", "？", "!", "?", "…"))


def _is_hanzi(ch: str) -> bool:
    return "\u4e00" <= ch <= "\u9fff"


def _merge_erhua_words(words_py: list[tuple[str, list[str]]]) -> list[tuple[str, list[str]]]:
    """Merge erhua ('儿') into host syllable BEFORE tone sandhi so 哪儿有 -> nar2 you3."""
    merged_words: list[tuple[str, list[str]]] = []
    for w_idx, (word, pys) in enumerate(words_py):
        new_chars: list[str] = []
        new_pys: list[str] = []
        for ch, py in zip(word, pys):
            is_erhua_char = (
                ch == "儿"
                and word not in _NON_ERHUA_WORDS
                and not (len(word) == 1 and w_idx == 0)
            )
            if is_erhua_char and new_pys:
                prev_py = new_pys[-1]
                t_digit = prev_py[-1] if prev_py[-1].isdigit() else "5"
                p_base = prev_py[:-1] if prev_py[-1].isdigit() else prev_py
                if p_base != "er" and not p_base.endswith("r"):
                    new_pys[-1] = f"{p_base}r{t_digit}"
                    continue
            elif is_erhua_char and not new_pys and merged_words and merged_words[-1][1]:
                # Separate token '儿' following a host word (e.g. jieba split '哪' + '儿')
                prev_w, prev_pys = merged_words[-1]
                if (prev_w + "儿") not in _NON_ERHUA_WORDS:
                    prev_py = prev_pys[-1]
                    t_digit = prev_py[-1] if prev_py[-1].isdigit() else "5"
                    p_base = prev_py[:-1] if prev_py[-1].isdigit() else prev_py
                    if p_base != "er" and not p_base.endswith("r"):
                        prev_pys[-1] = f"{p_base}r{t_digit}"
                        continue
            new_chars.append(ch)
            new_pys.append(py)
        if new_chars:
            merged_words.append(("".join(new_chars), new_pys))
    return merged_words


def _apply_tone_sandhi(words_py: list[tuple[str, list[str]]]) -> list[tuple[str, list[str]]]:
    """Apply Mandarin surface tone sandhi (一, 不, and 3rd-tone sandhi + light-tone rules)
    across segmented ``(word, [pinyin_with_tone, ...])`` pairs inside a single clause.
    """
    # Deep copy pinyin lists so callers aren't mutated.
    items = [(w, list(pys)) for w, pys in words_py]

    # 1. Contextual light tones (轻声) within words:
    #    - grammatical particles
    #    - lexical light-tone words
    #    - reduplicated AA verbs/kinship (看看, 听听, 妈妈)
    #    - V-一-V / V-不-V patterns (看一看, 好不好)
    for idx, (word, pys) in enumerate(items):
        if len(word) == 1 and word in _NEUTRAL_PARTICLES:
            # Keep 得 as de2/dei3 if phrase/g2pw explicitly marked de2 or dei3; only force de -> de5.
            base = pys[0][:-1] if pys[0][-1].isdigit() else pys[0]
            if word == "得" and pys[0] in ("de2", "dei3"):
                pass
            elif word == "地" and pys[0] == "di4":
                pass
            elif word == "哪" and (idx < len(items) - 1 or base.endswith("r")):
                # Interrogative 哪 / 哪儿 is tone 3; only clause-final modal particle 哪 is neutral.
                pass
            elif word == "过" and idx + 1 < len(items) and items[idx + 1][0] in ("年", "节", "去", "来", "程", "度"):
                pass
            else:
                pys[0] = base + "5"
        elif len(word) >= 2 and word in _LIGHT_TONE_LAST_WORDS:
            last_base = pys[-1][:-1] if pys[-1][-1].isdigit() else pys[-1]
            pys[-1] = last_base + "5"
        elif len(word) == 2 and word[0] == word[1] and _is_hanzi(word[0]):
            # Reduplication: 看看, 试试, 妈妈 (skip adverbs like 往往, 常常, 渐渐, 处处, 仅仅)
            if word not in ("往往", "常常", "渐渐", "处处", "仅仅", "刚刚", "满满", "轻轻", "悄悄", "慢慢", "好好", "早早", "深深", "远远", "紧紧"):
                last_base = pys[1][:-1] if pys[1][-1].isdigit() else pys[1]
                pys[1] = last_base + "5"
        elif len(word) == 3 and word[0] == word[2] and word[1] in ("一", "不"):
            mid_base = pys[1][:-1] if pys[1][-1].isdigit() else pys[1]
            pys[1] = mid_base + "5"

    # Flatten to char-level with word boundaries preserved for 一/不 and 3rd-tone sandhi.
    chars: list[str] = []
    pinyins: list[str] = []
    word_ids: list[int] = []
    for wid, (word, pys) in enumerate(items):
        for ch, py in zip(word, pys):
            chars.append(ch)
            pinyins.append(py)
            word_ids.append(wid)

    n = len(chars)

    def _tone(i: int) -> int:
        py = pinyins[i]
        return int(py[-1]) if py and py[-1].isdigit() else 5

    def _set_tone(i: int, t: int) -> None:
        py = pinyins[i]
        base = py[:-1] if py and py[-1].isdigit() else py
        pinyins[i] = f"{base}{t}"

    # 2. 不 (bu) sandhi: bu4 -> bu2 before tone 4 (except when already neutral bu5).
    for i in range(n - 1):
        if chars[i] == "不" and _tone(i) == 4 and _tone(i + 1) == 4:
            _set_tone(i, 2)

    # 3. 一 (yi) sandhi:
    #    - Skip digits/dates/ordinals (e.g. 二零二一, 第一, 一月, 星期一, 初一, 十一点, 一二三).
    _DIGIT_CHARS = frozenset("零一二三四五六七八九十百千万亿第初")
    for i in range(n):
        if chars[i] != "一" or _tone(i) == 5:
            continue
        prev_c = chars[i - 1] if i > 0 else ""
        next_c = chars[i + 1] if i + 1 < n else ""
        # Ordinal / date / decimal / counting / sentence-final keeps yi1
        if prev_c in ("第", "初", "零", "点", "十", "二", "三", "四", "五", "六", "七", "八", "九"):
            _set_tone(i, 1)
            continue
        if next_c in ("", "月", "日", "号", "楼", "班", "级", "等", "名", "维", "线", "期", "二", "三"):
            _set_tone(i, 1)
            continue
        if i + 1 < n and _is_hanzi(next_c):
            nt = _tone(i + 1)
            if nt == 4:
                _set_tone(i, 2)
            elif nt in (1, 2, 3):
                _set_tone(i, 4)
        else:
            _set_tone(i, 1)

    # 4. 3rd-tone sandhi:
    #    First within each segmented word (captures 2+1 vs 1+2 grouping like 展览|馆 -> 2-2-3 vs 纸|老虎 -> 3-2-3),
    #    then across adjacent word boundaries when two 3rd tones still touch.
    # Step 4a: intra-word
    i = 0
    while i < n:
        wid = word_ids[i]
        j = i
        while j < n and word_ids[j] == wid:
            j += 1
        # Within [i, j), any consecutive run of tone 3 turns all except last into tone 2.
        k = i
        while k < j:
            if _tone(k) == 3:
                end = k
                while end < j and _tone(end) == 3:
                    end += 1
                if end - k >= 2:
                    for pos in range(k, end - 1):
                        _set_tone(pos, 2)
                k = end
            else:
                k += 1
        i = j

    # Step 4b: cross-word touching 3rd tones (right-to-left pairing keeps final syllable tone 3)
    i = 0
    while i < n:
        if _tone(i) == 3:
            end = i
            while end < n and _tone(end) == 3:
                end += 1
            if end - i >= 2:
                for pos in range(i, end - 1):
                    _set_tone(pos, 2)
            i = end
        else:
            i += 1

    # Write back into word tuples.
    out: list[tuple[str, list[str]]] = []
    cursor = 0
    for word, pys in items:
        out.append((word, pinyins[cursor:cursor + len(pys)]))
        cursor += len(pys)
    return out


@dataclass(frozen=True)
class Reading:
    text: str
    normalized: str
    pinyin: tuple[str, ...]
    symbols: tuple[str, ...]
    pitch: tuple[int, ...]


class MandarinFrontend:
    """Phase 1 Golden Mandarin Frontend: deterministic TN + jieba + g2pW/pypinyin + tone sandhi
    + neutral tone + erhua + prosodic breaks + sentence-final mood.

    Conforms to the reader interface expected by ``read(reader, text) -> (symbols, pitch)``.
    """

    def __init__(self, use_g2pw: bool = True, device: str = "cpu"):
        import jieba
        import pypinyin

        self._jieba = jieba
        self._pypinyin = pypinyin
        # Load high-frequency polyphone overrides into pypinyin.
        pypinyin.load_phrases_dict({k: [[p] for p in v] for k, v in _POLYPHONE_PHRASES.items()})
        # Silence jieba's noisy startup log.
        jieba.setLogLevel(30)
        for phrase in _POLYPHONE_PHRASES:
            jieba.add_word(phrase)
        for word in _NON_ERHUA_WORDS:
            jieba.add_word(word)

        self._g2pw = None
        self.backend_name = "pypinyin+rules"
        if use_g2pw:
            try:
                from g2pw import G2PWConverter
                use_gpu = False
                if str(device).startswith("cuda"):
                    try:
                        import onnxruntime as ort
                        use_gpu = "CUDAExecutionProvider" in ort.get_available_providers()
                    except Exception:
                        use_gpu = False
                self._g2pw = G2PWConverter(
                    style="pinyin",
                    enable_non_tradional_chinese=True,
                    use_cuda=use_gpu,
                    batch_size=128,
                )
                self.backend_name = f"g2pw({'cuda' if use_gpu else 'cpu'})+pypinyin+rules"
            except Exception:
                self._g2pw = None

        self.config = {
            "model": "chibi-cn-frontend",
            "name": self.backend_name,
            "version": "1",
            "layout": LAYOUT,
        }

    def _clause_pinyin(self, clause: str, precomputed_g2pw: list[str | None] | None = None) -> list[tuple[str, list[str]]]:
        """Segment a Hanzi clause and assign lexical pinyin with tone numbers per char."""
        g2pw_out: list[str | None] | None = precomputed_g2pw
        if g2pw_out is None and self._g2pw is not None:
            try:
                res = self._g2pw(clause)
                if res and len(res[0]) == len(clause):
                    g2pw_out = res[0]
            except Exception:
                g2pw_out = None

        words = [w for w in self._jieba.lcut(clause) if w]
        out: list[tuple[str, list[str]]] = []
        offset = 0
        for word in words:
            if not any(_is_hanzi(c) for c in word):
                offset += len(word)
                continue
            # Always get pypinyin word-level readings as fallback and for phrase overrides.
            py_word = self._pypinyin.pinyin(
                word,
                style=self._pypinyin.Style.TONE3,
                neutral_tone_with_five=True,
                heteronym=False,
                errors=lambda s: ["" for _ in s],
            )
            pys = [item[0] for item in py_word]
            if word in _POLYPHONE_PHRASES and len(_POLYPHONE_PHRASES[word]) == len(word):
                pys = list(_POLYPHONE_PHRASES[word])
            elif g2pw_out is not None:
                # Merge g2pW disambiguation where it produced a valid pinyin token.
                merged = []
                for k, ch in enumerate(word):
                    g = g2pw_out[offset + k]
                    if g and _is_hanzi(ch):
                        # g2pW outputs tone3 without '5' for neutral tone occasionally; ensure digit.
                        g_clean = g.strip().lower().replace("u:", "v").replace("ü", "v")
                        if g_clean and not g_clean[-1].isdigit():
                            g_clean += "5"
                        # Normalize Taiwan Mandarin g2pW quirk: conjunction '和' labeled 'han4' -> Mainland 'he2'.
                        if ch == "和" and g_clean == "han4":
                            g_clean = "he2"
                        merged.append(g_clean)
                    else:
                        merged.append(pys[k])
                pys = merged
            # Filter strictly to Hanzi chars inside the word.
            hanzi_chars, hanzi_pys = [], []
            for ch, py in zip(word, pys):
                if _is_hanzi(ch) and py:
                    hanzi_chars.append(ch)
                    hanzi_pys.append(py)
            if hanzi_chars:
                out.append(("".join(hanzi_chars), hanzi_pys))
            offset += len(word)

        # Cross-word span overrides for short unambiguous Mainland phrases that jieba splits
        # (e.g. "太|差|了", "很|行", "盛|了", "数|了", "乐|坏", "还|给", "背|着", "好|货").
        flat_chars = [ch for w, _ in out for ch in w]
        flat_pys = [py for _, ps in out for py in ps]
        flat_str = "".join(flat_chars)
        _SPAN_OVERRIDES = (
            ("太差", ("tai4", "cha4")),
            ("很差", ("hen3", "cha4")),
            ("真差", ("zhen1", "cha4")),
            ("最差", ("zui4", "cha4")),
            ("较差", ("jiao4", "cha4")),
            ("更差", ("geng4", "cha4")),
            ("很行", ("hen3", "xing2")),
            ("也行", ("ye3", "xing2")),
            ("都行", ("dou1", "xing2")),
            ("还行", ("hai2", "xing2")),
            ("真行", ("zhen1", "xing2")),
            ("不行", ("bu4", "xing2")),
            ("盛了", ("cheng2", "le5")),
            ("盛一", ("cheng2", "yi4")),
            ("盛饭", ("cheng2", "fan4")),
            ("盛汤", ("cheng2", "tang1")),
            ("盛菜", ("cheng2", "cai4")),
            ("盛粥", ("cheng2", "zhou1")),
            ("盛满", ("cheng2", "man3")),
            ("大夫", ("dai4", "fu5")),
            ("数了", ("shu3", "le5")),
            ("还给", ("huan2", "gei3")),
            ("背着", ("bei1", "zhe5")),
            ("乐坏", ("le4", "huai4")),
            ("好货", ("hao3", "huo4")),
            ("行长", ("hang2", "zhang3")),
        )
        changed = False
        for phrase, repl in _SPAN_OVERRIDES:
            start = 0
            while True:
                idx = flat_str.find(phrase, start)
                if idx < 0:
                    break
                for k, rp in enumerate(repl):
                    flat_pys[idx + k] = rp
                changed = True
                start = idx + len(phrase)
        if changed:
            new_out: list[tuple[str, list[str]]] = []
            cur = 0
            for w, ps in out:
                new_out.append((w, flat_pys[cur:cur + len(ps)]))
                cur += len(ps)
            out = new_out
        return out

    def read(self, text: str, _precomputed_clauses: dict[str, list[str | None]] | None = None) -> Reading:
        norm = normalize_text(text)
        if not norm or not _HANZI_RE.search(norm):
            raise NothingToRead(f"no readable Mandarin text in {text!r}")

        # Inspect trailing punctuation on original trimmed text for sentence-final mood.
        stripped = unicodedata.normalize("NFKC", text).strip()
        tail_chars = []
        for ch in reversed(stripped):
            if ch in _CLOSING or ch.isspace():
                continue
            if not ch.isalnum() and ch != "_":
                tail_chars.append(ch)
            else:
                break
        trailing = "".join(reversed(tail_chars))

        # Split normalized text into Hanzi runs separated by punctuation runs.
        segments = re.findall(r"[\u4e00-\u9fff]+|[^\u4e00-\u9fff]+", norm)
        symbols: list[str] = [BOS]
        pitch: list[int] = [TONE_NONE]
        pinyin_all: list[str] = []

        last_was_pause = True  # after BOS

        for seg in segments:
            if _HANZI_RE.search(seg):
                # Merge erhua BEFORE tone sandhi so 哪儿有 (nar3 + you3) sandhis to nar2 + you3.
                pre = _precomputed_clauses.get(seg) if _precomputed_clauses is not None else None
                words_py = _apply_tone_sandhi(_merge_erhua_words(self._clause_pinyin(seg, precomputed_g2pw=pre)))
                for w_idx, (word, pys) in enumerate(words_py):
                    # Place <sp> at every word boundary (mirroring chibi-yomi's accent-phrase '/'):
                    # forced alignment assigns frames to <sp> iff teacher pauses >= 7 frames (~75 ms).
                    if w_idx > 0 and not last_was_pause:
                        symbols.append(SP)
                        pitch.append(TONE_NONE)
                        last_was_pause = True

                    for syl in pys:
                        phones, tone = split_pinyin(syl)
                        pinyin_all.append(syl)
                        for ph in phones:
                            symbols.append(ph)
                            pitch.append(tone)
                        last_was_pause = False
            else:
                # Punctuation segment: check if it carries pause/mood inside utterance.
                if last_was_pause:
                    continue
                if "?" in seg or "？" in seg:
                    symbols.append("?")
                    pitch.append(TONE_NONE)
                    last_was_pause = True
                elif "!" in seg or "！" in seg:
                    symbols.append("!")
                    pitch.append(TONE_NONE)
                    last_was_pause = True
                elif "…" in seg or any(c in _COMMA_PAUSE for c in seg):
                    symbols.append("_")
                    pitch.append(TONE_NONE)
                    last_was_pause = True

        if len(symbols) <= 1:
            raise NothingToRead(f"no phonemes produced for {text!r}")

        # Ensure trailing mood symbol matches final punctuation cleanly (avoid duplicates).
        if symbols[-1] in PUNCTUATION_SET or symbols[-1] == SP:
            # Upgrade trailing '_' to '?' or '!' if trailing punctuation had ?/!.
            if "?" in trailing:
                symbols[-1] = "?"
            elif "!" in trailing:
                symbols[-1] = "!"
            elif symbols[-1] == SP:
                symbols.pop()
                pitch.pop()
        else:
            if "?" in trailing:
                symbols.append("?")
                pitch.append(TONE_NONE)
            elif "!" in trailing:
                symbols.append("!")
                pitch.append(TONE_NONE)
            elif trailing.strip():
                symbols.append("_")
                pitch.append(TONE_NONE)

        symbols.append(EOS)
        pitch.append(TONE_NONE)
        return Reading(
            text=text,
            normalized=norm,
            pinyin=tuple(pinyin_all),
            symbols=tuple(symbols),
            pitch=tuple(pitch),
        )

    def read_batch(self, texts: list[str], g2pw_chunk: int = 256) -> list[Reading | Exception]:
        """Batch-disambiguate all Hanzi clauses through g2pW in big batches (~20-50x faster)."""
        precomputed: dict[str, list[str | None]] = {}
        if self._g2pw is not None:
            unique_clauses: list[str] = []
            seen: set[str] = set()
            for t in texts:
                norm = normalize_text(t)
                for seg in re.findall(r"[\u4e00-\u9fff]+", norm):
                    if seg not in seen:
                        seen.add(seg)
                        unique_clauses.append(seg)
            for s in range(0, len(unique_clauses), g2pw_chunk):
                chunk = unique_clauses[s:s + g2pw_chunk]
                try:
                    preds = self._g2pw(chunk)
                    for seg, pred in zip(chunk, preds):
                        if pred and len(pred) == len(seg):
                            precomputed[seg] = pred
                except Exception:
                    pass
        out: list[Reading | Exception] = []
        for t in texts:
            try:
                out.append(self.read(t, _precomputed_clauses=precomputed))
            except Exception as err:
                out.append(err)
        return out


class NothingToRead(ValueError):
    """Raised when a text yields no Mandarin phonemes."""


def read(reader: MandarinFrontend, text: str) -> tuple[tuple[str, ...], tuple[int, ...]] | None:
    try:
        r = reader.read(text)
    except NothingToRead:
        return None
    return r.symbols, r.pitch


def model_input(symbols, pitch) -> tuple[tuple[str, ...], list[int], list[int]]:
    """Validate zh-l1-1 layer-1 sequence and convert to ``(symbols, ids, stress)``."""
    symbols = tuple(symbols)
    pitch = [int(p) for p in pitch]
    if len(symbols) != len(pitch):
        raise ValueError("symbols and pitch must have the same length")
    if len(symbols) < 3 or symbols[0] != BOS or symbols[-1] != EOS:
        raise ValueError("sequence must start with <bos>, end with <eos>, and have phonemes")
    if not any(s in PHONE_SET for s in symbols):
        raise ValueError("sequence must contain at least one phoneme")
    for s, p in zip(symbols, pitch):
        if s not in LAYER1_SYMBOLS:
            raise ValueError(f"invalid layer-1 symbol {s!r}")
        if not 0 <= p < PITCH_VALUES:
            raise ValueError(f"pitch/tone value {p} out of range 0..{PITCH_VALUES - 1}")
        if (p > 0) != (s in PHONE_SET):
            raise ValueError(f"tone/phoneme mismatch: symbol={s!r}, tone={p}")
    ids = [SYMBOL_TO_ID[s] for s in symbols]
    return symbols, ids, pitch


# ---------------------------------------------------------------------------
# Sentence splitting & chunking (for long Chinese texts)
# ---------------------------------------------------------------------------

def finished(text: str) -> str:
    """Append '。' unless text (ignoring trailing closing quotes/brackets) ends with a mark."""
    t = text.strip()
    if not t:
        return t
    i = len(t) - 1
    while i >= 0 and t[i] in _CLOSING:
        i -= 1
    if i >= 0 and (t[i] in _ENDS or t[i] in ("、", "，", ",")):
        return t
    return t + "。"


def sentences(text: str) -> list[str]:
    """Split text into speakable Mandarin sentences respecting brackets and decimal numbers."""
    out: list[str] = []
    for line in re.split(r"[\r\n]+", text):
        line = re.sub(r"\s+", " ", line).strip()
        if not line:
            continue
        depth = 0
        start = 0
        n = len(line)
        i = 0
        while i < n:
            ch = line[i]
            if ch in _OPENING:
                depth += 1
            elif ch in _CLOSING and depth > 0:
                depth -= 1
            elif depth == 0 and ch in _ENDS:
                # Skip decimal points like 3.14 or ３．５
                if ch == "．" and i > 0 and i + 1 < n and line[i - 1].isdigit() and line[i + 1].isdigit():
                    i += 1
                    continue
                # Consume consecutive end marks (e.g. ……, ？！) and closing quotes.
                j = i + 1
                while j < n and (line[j] in _ENDS or line[j] in _CLOSING):
                    j += 1
                piece = line[start:j].strip()
                if piece:
                    out.append(piece)
                start = j
                i = j
                continue
            i += 1
        tail = line[start:].strip()
        if tail:
            if out and not any(c.isalnum() for c in tail):
                out[-1] += tail
            else:
                out.append(tail)
    return [s for s in out if any(c.isalnum() for c in s)]


def shorter(text: str) -> list[str]:
    """Split an overly long sentence on commas/semicolons/colons, or in half as last resort."""
    parts = [p.strip() for p in re.split(r"(?<=[、，,；;：:])", text) if p.strip()]
    if len(parts) > 1:
        return parts
    if len(text) <= 1:
        return []
    mid = (len(text) + 1) // 2
    return [text[:mid], text[mid:]]
