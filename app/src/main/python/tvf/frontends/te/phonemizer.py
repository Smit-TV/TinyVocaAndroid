"""
Custom Rule-Based Telugu Grapheme-to-Phoneme (G2P) Phonemizer (v3).
Converts Telugu Unicode text (including code-mixed English words, currency ₹,
dates, times, phone numbers/OTPs, digits, and punctuation) into clean IPA
phoneme sequences + syllable weight (stress) IDs.
Zero external dependencies (pure Python). Preserves exact 54-token v2 VOCAB.
"""

import re
import unicodedata
from typing import Dict, List, Tuple

# Special tokens (exact v2 alignment)
SPECIAL_TOKENS = [
    "<pad>",    # 0: Padding
    "<sil>",    # 1: Silence / Utterance boundary
    "<sp>",     # 2: Word boundary space
    "<comma>",  # 3: Short pause (, ; :)
    "<period>", # 4: Sentence pause (. | !)
    "<quest>",  # 5: Question pause (?)
]

# Complete Telugu IPA phoneme inventory (exact v2 alignment)
TELUGU_PHONEMES = [
    # Short & Long Vowels + Diphthongs
    "a", "aː", "i", "iː", "u", "uː", "e", "eː", "o", "oː", "aɪ", "aʊ",
    # Velars
    "k", "kʰ", "ɡ", "ɡʰ", "ŋ",
    # Palatal Affricates & Nasal
    "tʃ", "tʃʰ", "dʒ", "dʒʰ", "ɲ",
    # Retroflexes
    "ʈ", "ʈʰ", "ɖ", "ɖʰ", "ɳ",
    # Dentals
    "t̪", "t̪ʰ", "d̪", "d̪ʰ", "n",
    # Labials
    "p", "pʰ", "b", "bʰ", "m",
    # Approximants / Liquids
    "j", "r", "l", "ɭ", "ʋ",
    # Fricatives / Sibilants / Glottal
    "ʃ", "ʂ", "s", "h",
    # Borrowed sounds (e.g., English loanwords)
    "f", "z",
]

VOCAB = SPECIAL_TOKENS + TELUGU_PHONEMES
PHONEME_TO_ID: Dict[str, int] = {p: i for i, p in enumerate(VOCAB)}
ID_TO_PHONEME: Dict[int, str] = {i: p for i, p in enumerate(VOCAB)}

LONG_VOWELS = {"aː", "iː", "uː", "eː", "oː", "aɪ", "aʊ"}
SHORT_VOWELS = {"a", "i", "u", "e", "o"}
ALL_VOWELS = LONG_VOWELS | SHORT_VOWELS

# Independent Telugu Vowels (U+0C05 - U+0C14)
INDEPENDENT_VOWELS: Dict[str, List[str]] = {
    "అ": ["a"],
    "ఆ": ["aː"],
    "ఇ": ["i"],
    "ఈ": ["iː"],
    "ఉ": ["u"],
    "ఊ": ["uː"],
    "ఋ": ["r", "u"],
    "ౠ": ["r", "uː"],
    "ఌ": ["l", "u"],
    "ౡ": ["l", "uː"],
    "ఎ": ["e"],
    "ఏ": ["eː"],
    "ఐ": ["aɪ"],
    "ఒ": ["o"],
    "ఓ": ["oː"],
    "ఔ": ["aʊ"],
}

# Dependent Vowel Signs / Gunintalu (U+0C3E - U+0C4C)
MATRAS: Dict[str, List[str]] = {
    "ా": ["aː"],
    "ి": ["i"],
    "ీ": ["iː"],
    "ు": ["u"],
    "ూ": ["uː"],
    "ృ": ["r", "u"],
    "ౄ": ["r", "uː"],
    "ె": ["e"],
    "ే": ["eː"],
    "ై": ["aɪ"],
    "ొ": ["o"],
    "ో": ["oː"],
    "ౌ": ["aʊ"],
}

# Telugu Consonants (U+0C15 - U+0C39)
CONSONANTS: Dict[str, str] = {
    "క": "k",   "ఖ": "kʰ",  "గ": "ɡ",   "ఘ": "ɡʰ",  "ఙ": "ŋ",
    "చ": "tʃ",  "ఛ": "tʃʰ", "జ": "dʒ",  "ఝ": "dʒʰ", "ఞ": "ɲ",
    "ౘ": "tʃ",  "ౙ": "dʒ",
    "ట": "ʈ",   "ఠ": "ʈʰ",  "డ": "ɖ",   "ఢ": "ɖʰ",  "ణ": "ɳ",
    "త": "t̪",   "థ": "t̪ʰ",  "ద": "d̪",   "ధ": "d̪ʰ",  "న": "n",
    "ప": "p",   "ఫ": "pʰ",  "బ": "b",   "భ": "bʰ",  "మ": "m",
    "య": "j",   "ర": "r",   "ఱ": "r",   "ల": "l",   "ళ": "ɭ",
    "ఴ": "ɭ",   "వ": "ʋ",   "శ": "ʃ",   "ష": "ʂ",   "స": "s",
    "హ": "h",
}

VIRAMA = "్"      # U+0C4D (Halant / Pollu)
ANUSVARA = "ం"    # U+0C02 (Sunna)
VISARGA = "ః"     # U+0C03 (Visarga)

# Place of articulation groups for homorganic nasal assimilation of Anusvara
VELAR_CHARS = set("కఖగఘఙ")
PALATAL_CHARS = set("చఛజఝఞౘౙ")
RETROFLEX_CHARS = set("టఠడఢణ")
DENTAL_CHARS = set("తథదధన")

# Telugu Unicode digits -> ASCII digits
TELUGU_DIGITS = str.maketrans("౦౧౨౩౪౫౬౭౮౯", "0123456789")

# Kannada -> Telugu character repair table (Whisper occasionally emits Kannada codepoints
# for Telugu sounds since Kannada block U+0C80..U+0CFF aligns +0x80 with Telugu U+0C00..U+0C7F)
_KANNADA_TO_TELUGU: Dict[int, int] = {}
for _cp in range(0x0C80, 0x0D00):
    _te_cp = _cp - 0x80
    # Valid Telugu block characters corresponding to Kannada codepoints
    if (
        (0x0C01 <= _te_cp <= 0x0C03)
        or (0x0C05 <= _te_cp <= 0x0C14)
        or (0x0C15 <= _te_cp <= 0x0C39)
        or (0x0C3E <= _te_cp <= 0x0C4C)
        or _te_cp == 0x0C4D
        or (0x0C66 <= _te_cp <= 0x0C6F)
    ):
        _KANNADA_TO_TELUGU[_cp] = _te_cp

# Telugu cardinal number words
_ONES = [
    "", "ఒకటి", "రెండు", "మూడు", "నాలుగు", "ఐదు",
    "ఆరు", "ఏడు", "ఎనిమిది", "తొమ్మిది", "పది",
    "పదకొండు", "పన్నెండు", "పదమూడు", "పద్నాలుగు", "పదిహేను",
    "పదహారు", "పదిహేడు", "పద్దెనిమిది", "పంతొమ్మిది",
]
_TENS = [
    "", "", "ఇరవై", "ముప్పై", "నలభై", "యాభై",
    "అరవై", "డెబ్బై", "ఎనభై", "తొంభై",
]
_MONTHS_TE = [
    "", "జనవరి", "ఫిబ్రవరి", "మార్చి", "ఏప్రిల్", "మే", "జూన్",
    "జులై", "ఆగస్టు", "సెప్టెంబర్", "అక్టోబర్", "నవంబర్", "డిసెంబర్",
]

# Common English words, acronyms, and Whisper Romanizations in Telugu speech -> Telugu script
# (Case-sensitive entries checked first, then lowercase lookup)
_CASE_SENSITIVE_LEXICON: Dict[str, str] = {
    "A": "ఆ",
    "E": "ఈ",
    "I": "ఇ",
    "B": "బి",
    "C": "సి",
    "P": "పి",
    "J": "జె",
    "EMI": "ఈ ఎం ఐ",
    "SMS": "ఎస్ ఎం ఎస్",
    "OTP": "ఓ టీ పీ",
    "MLA": "ఎం ఎల్ ఏ",
    "BJP": "బి జె పి",
    "TDP": "టి డి పి",
    "KCR": "కె సి ఆర్",
    "AP": "ఏ పి",
    "CM": "సి ఎం",
    "LKG": "ఎల్ కె జి",
    "FSSI": "ఎఫ్ ఎస్ ఎస్ ఐ",
    "FSS": "ఎఫ్ ఎస్ ఎస్",
    "LAND": "ల్యాండ్",
    "IT": "ఐ టి",
    "AI": "ఏ ఐ",
    "TV": "టి వి",
    "PM": "పి ఎం",
    "AC": "ఏ సి",
    "ID": "ఐ డి",
}

_ENGLISH_TO_TELUGU: Dict[str, str] = {
    # Synth code-mixed vocabulary (all 57 words + inflections)
    "amount": "అమౌంట్",
    "appointment": "అపాయింట్మెంట్",
    "bank": "బ్యాంక్",
    "bill": "బిల్",
    "booking": "బుకింగ్",
    "branch": "బ్రాంచ్",
    "budget": "బడ్జెట్",
    "call": "కాల్",
    "care": "కేర్",
    "check": "చెక్",
    "clear": "క్లియర్",
    "confirm": "కన్ఫర్మ్",
    "copy": "కాపీ",
    "counter": "కౌంటర్",
    "courier": "కొరియర్",
    "current": "కరెంట్",
    "customer": "కస్టమర్",
    "date": "డేట్",
    "delivery": "డెలివరీ",
    "details": "డీటెయిల్స్",
    "discount": "డిస్కౌంట్",
    "due": "డ్యూ",
    "electricity": "ఎలక్ట్రిసిటీ",
    "emi": "ఈ ఎం ఐ",
    "fee": "ఫీ",
    "grocery": "గ్రోసరీ",
    "health": "హెల్త్",
    "hospital": "హాస్పిటల్",
    "insurance": "ఇన్సూరెన్స్",
    "internet": "ఇంటర్నెట్",
    "late": "లేట్",
    "loan": "లోన్",
    "meeting": "మీటింగ్",
    "message": "మెసేజ్",
    "mobile": "మొబైల్",
    "number": "నంబర్",
    "office": "ఆఫీస్",
    "online": "ఆన్లైన్",
    "order": "ఆర్డర్",
    "payment": "పేమెంట్",
    "pincode": "పిన్ కోడ్",
    "plan": "ప్లాన్",
    "receipt": "రిసీట్",
    "recharge": "రీఛార్జ్",
    "registered": "రిజిస్టర్డ్",
    "rent": "రెంట్",
    "room": "రూమ్",
    "school": "స్కూల్",
    "share": "షేర్",
    "sms": "ఎస్ ఎం ఎస్",
    "status": "స్టేటస్",
    "ticket": "టికెట్",
    "tracking": "ట్రాకింగ్",
    "train": "ట్రెయిన్",
    "update": "అప్డేట్",
    "verification": "వెరిఫికేషన్",
    "whatsapp": "వాట్సాప్",
    # Frequent real-dataset English & Romanized words
    "so": "సో",
    "the": "ది",
    "is": "ఇస్",
    "and": "అండ్",
    "of": "ఆఫ్",
    "in": "ఇన్",
    "to": "టు",
    "for": "ఫర్",
    "it": "ఇట్",
    "at": "ఎట్",
    "as": "యాజ్",
    "by": "బై",
    "on": "ఆన్",
    "or": "ఆర్",
    "we": "వి",
    "me": "మి",
    "our": "అవర్",
    "this": "దిస్",
    "that": "దట్",
    "are": "ఆర్",
    "but": "బట్",
    "yes": "యెస్",
    "yeah": "యా",
    "ok": "ఓకే",
    "okay": "ఓకే",
    "just": "జస్ట్",
    "very": "వెరీ",
    "more": "మోర్",
    "most": "మోస్ట్",
    "only": "ఓన్లీ",
    "already": "ఆల్రెడీ",
    "almost": "ఆల్మోస్ట్",
    "again": "అగైన్",
    "any": "ఎనీ",
    "like": "లైక్",
    "same": "సేమ్",
    "good": "గుడ్",
    "safe": "సేఫ్",
    "way": "వే",
    "time": "టైమ్",
    "life": "లైఫ్",
    "food": "ఫుడ్",
    "plus": "ప్లస్",
    "people": "పీపుల్",
    "party": "పార్టీ",
    "organic": "ఆర్గానిక్",
    "agriculture": "అగ్రికల్చర్",
    "farming": "ఫార్మింగ్",
    "government": "గవర్నమెంట్",
    "telugu": "తెలుగు",
    "awareness": "అవేర్నెస్",
    "next": "నెక్స్ట్",
    "police": "పోలీస్",
    "oil": "ఆయిల్",
    "demand": "డిమాండ్",
    "system": "సిస్టమ్",
    "company": "కంపెనీ",
    "price": "ప్రైస్",
    "definitely": "డెఫినెట్లీ",
    "minimum": "మినిమమ్",
    "process": "ప్రాసెస్",
    "jagan": "జగన్",
    "political": "పొలిటికల్",
    "local": "లోకల్",
    "scheme": "స్కీమ్",
    "department": "డిపార్ట్మెంట్",
    "social": "సోషల్",
    "business": "బిజినెస్",
    "teachers": "టీచర్స్",
    "nature": "నేచర్",
    "education": "ఎడ్యుకేషన్",
    "land": "ల్యాండ్",
    "years": "ఇయర్స్",
    "culture": "కల్చర్",
    "infrastructure": "ఇన్ఫ్రాస్ట్రక్చర్",
    "road": "రోడ్",
    "love": "లవ్",
    "model": "మోడల్",
    "value": "వాల్యూ",
    "energy": "ఎనర్జీ",
    "public": "పబ్లిక్",
    "elections": "ఎలక్షన్స్",
    "natural": "నేచురల్",
    "diversity": "డైవర్సిటీ",
    "knowledge": "నాలెడ్జ్",
    "water": "వాటర్",
    "community": "కమ్యూనిటీ",
    "soil": "సాయిల్",
    "parents": "పేరెంట్స్",
    "british": "బ్రిటిష్",
    "sense": "సెన్స్",
    "temperature": "టెంపరేచర్",
    "tourism": "టూరిజం",
    "thirumala": "తిరుమల",
    "konda": "కొండ",
    "horsley": "హార్స్లీ",
    "hills": "హిల్స్",
    "akshayapathar": "అక్షయపాత్ర",
    "iwala": "ఇవాళ",
    "ithi": "ఇది",
    "generation": "జనరేషన్",
    "friendly": "ఫ్రెండ్లీ",
    "station": "స్టేషన్",
    "stations": "స్టేషన్స్",
    "phone": "ఫోన్",
    "video": "వీడియో",
    "otp": "ఓ టీ పీ",
    "pin": "పిన్",
}

# Rule-based English G2P fallback (strictly outputs symbols in TELUGU_PHONEMES)
_EN_DIGRAPHS: List[Tuple[str, List[str]]] = [
    ("tion", ["ʃ", "a", "n"]),
    ("sion", ["ʃ", "a", "n"]),
    ("ough", ["oː"]),
    ("augh", ["aː"]),
    ("ight", ["aɪ", "ʈ"]),
    ("tch", ["tʃ"]),
    ("sh", ["ʃ"]),
    ("ch", ["tʃ"]),
    ("th", ["t̪"]),
    ("ph", ["f"]),
    ("wh", ["ʋ"]),
    ("qu", ["k", "ʋ"]),
    ("ck", ["k"]),
    ("ng", ["ŋ"]),
    ("ee", ["iː"]),
    ("ea", ["iː"]),
    ("oo", ["uː"]),
    ("ai", ["eː"]),
    ("ay", ["eː"]),
    ("ei", ["eː"]),
    ("ey", ["eː"]),
    ("oa", ["oː"]),
    ("ow", ["oː"]),
    ("ou", ["aʊ"]),
    ("au", ["aː"]),
    ("aw", ["aː"]),
    ("oi", ["o", "j"]),
    ("oy", ["o", "j"]),
]

_EN_SINGLE: Dict[str, List[str]] = {
    "a": ["a"], "b": ["b"], "c": ["k"], "d": ["ɖ"], "e": ["e"],
    "f": ["f"], "g": ["ɡ"], "h": ["h"], "i": ["i"], "j": ["dʒ"],
    "k": ["k"], "l": ["l"], "m": ["m"], "n": ["n"], "o": ["o"],
    "p": ["p"], "q": ["k"], "r": ["r"], "s": ["s"], "t": ["ʈ"],
    "u": ["u"], "v": ["ʋ"], "w": ["ʋ"], "x": ["k", "s"], "y": ["j"], "z": ["z"],
}


def int_to_telugu_words(n: int) -> str:
    """Convert a non-negative integer into natural spoken Telugu words."""
    if n == 0:
        return "సున్నా"
    if n < 0:
        return "మైనస్ " + int_to_telugu_words(-n)
    if n >= 10_000_000_000:
        return " ".join(int_to_telugu_words(int(d)) for d in str(n))

    parts: List[str] = []

    crores = n // 10_000_000
    n %= 10_000_000
    if crores > 0:
        if crores == 1:
            parts.append("కోటి" if n > 0 else "ఒక కోటి")
        else:
            parts.append(f"{int_to_telugu_words(crores)} {'కోట్ల' if n > 0 else 'కోట్లు'}")

    lakhs = n // 100_000
    n %= 100_000
    if lakhs > 0:
        if lakhs == 1:
            parts.append("లక్ష" if n > 0 else "ఒక లక్ష")
        else:
            parts.append(f"{int_to_telugu_words(lakhs)} {'లక్షల' if n > 0 else 'లక్షలు'}")

    thousands = n // 1_000
    n %= 1_000
    if thousands > 0:
        if thousands == 1:
            parts.append("వెయ్యి")
        else:
            parts.append(f"{int_to_telugu_words(thousands)} {'వేల' if n > 0 else 'వేలు'}")

    hundreds = n // 100
    n %= 100
    if hundreds > 0:
        if hundreds == 1:
            parts.append("వంద" if n == 0 else "నూట")
        else:
            parts.append(f"{_ONES[hundreds]} {'వందల' if n > 0 else 'వందలు'}")

    if n > 0:
        if n < 20:
            parts.append(_ONES[n])
        else:
            t, o = divmod(n, 10)
            if o == 0:
                parts.append(_TENS[t])
            else:
                parts.append(f"{_TENS[t]} {_ONES[o]}")

    return " ".join(parts)


def _digits_to_telugu_words(digits: str) -> str:
    return ", ".join(int_to_telugu_words(int(d)) for d in digits if d.isdigit())


def normalize_telugu_text(text: str) -> str:
    """
    Clean Unicode, repair stray Kannada Whisper chars, expand currency/dates/times/
    phone-numbers/OTPs/numbers, and transliterate known code-mixed English words.
    """
    text = unicodedata.normalize("NFC", text)
    # Remove zero-width & replacement chars
    text = text.replace("\u200c", "").replace("\u200d", "").replace("\ufeff", "").replace("\ufffd", "")
    # Repair stray Kannada Unicode codepoints emitted by Whisper into Telugu
    text = text.translate(_KANNADA_TO_TELUGU)
    # Convert Telugu digits to ASCII digits
    text = text.translate(TELUGU_DIGITS)
    # Normalize quotes, danda
    text = text.replace("।", ".").replace("॥", ".")
    text = re.sub(r"[\"'`“”‘’()\[\]{}]", " ", text)

    # 1. Currency ₹3,850 or ₹95.50
    def _replace_rupee(m: re.Match) -> str:
        raw = m.group(1).replace(",", "")
        if "." in raw:
            left, right = raw.split(".", 1)
            rs = int(left) if left else 0
            ps = int(right[:2].ljust(2, "0")) if right else 0
            out = f"{int_to_telugu_words(rs)} రూపాయలు"
            if ps > 0:
                out += f" {int_to_telugu_words(ps)} పైసలు"
            return f" {out} "
        return f" {int_to_telugu_words(int(raw))} రూపాయలు "

    text = re.sub(r"₹\s*(\d+(?:,\d+)*(?:\.\d+)?)", _replace_rupee, text)

    # 2. DD-MM-YYYY dates (e.g., 05-06-2026 -> ఐదు జూన్ రెండు వేల ఇరవై ఆరు)
    def _replace_date(m: re.Match) -> str:
        d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if 1 <= mo <= 12 and 1 <= d <= 31:
            return f" {int_to_telugu_words(d)} {_MONTHS_TE[mo]} {int_to_telugu_words(y)} "
        return f" {int_to_telugu_words(d)} {int_to_telugu_words(mo)} {int_to_telugu_words(y)} "

    text = re.sub(r"\b(\d{1,2})[-/](\d{1,2})[-/](\d{4})\b", _replace_date, text)

    # 3. Financial year range YYYY-YY (e.g., 2025-26)
    def _replace_fy(m: re.Match) -> str:
        y1, y2 = int(m.group(1)), int(m.group(2))
        return f" {int_to_telugu_words(y1)} {int_to_telugu_words(y2)} "

    text = re.sub(r"\b(\d{4})-(\d{2})\b", _replace_fy, text)

    # 4. Time H:MM (e.g., 8:30 -> ఎనిమిది గంటల ముప్పై నిమిషాల)
    def _replace_time(m: re.Match) -> str:
        hr, mn = int(m.group(1)), int(m.group(2))
        if mn == 0:
            return f" {int_to_telugu_words(hr)} గంటల "
        return f" {int_to_telugu_words(hr)} గంటల {int_to_telugu_words(mn)} నిమిషాల "

    text = re.sub(r"\b(\d{1,2}):(\d{2})\b", _replace_time, text)

    # 5. Phone numbers (5+5 digits, e.g., 98480 12345) -> digit by digit
    def _replace_phone(m: re.Match) -> str:
        return f" {_digits_to_telugu_words(m.group(1) + m.group(2))} "

    text = re.sub(r"\b(\d{5})\s+(\d{5})\b", _replace_phone, text)

    # 6. Digit codes after OTP/PIN/number keywords -> digit by digit
    def _replace_tagged_digits(m: re.Match) -> str:
        kw, digs = m.group(1), m.group(2)
        return f"{kw} {_digits_to_telugu_words(digs)} "

    text = re.sub(
        r"\b(pincode|pin|otp|ఓటీపీ|కోడ్|code|నంబర్|నెంబర్|number|id)\s*[:\-]?\s*(\d{3,10})\b",
        _replace_tagged_digits,
        text,
        flags=re.IGNORECASE,
    )

    # Now normalize dashes safely after date/FY parsing
    text = re.sub(r"[–—\-]+", " ", text)
    text = text.replace("%", " శాతం ")

    # 7. Remaining decimal and integer numbers
    def _replace_number(match: re.Match) -> str:
        raw = match.group(0).replace(",", "")
        if "." in raw:
            left, right = raw.split(".", 1)
            left_w = int_to_telugu_words(int(left)) if left else "సున్నా"
            right_w = " ".join(int_to_telugu_words(int(d)) for d in right if d.isdigit())
            return f" {left_w} పాయింట్ {right_w} "
        val = int(raw)
        if len(raw) >= 10:
            return f" {_digits_to_telugu_words(raw)} "
        return f" {int_to_telugu_words(val)} "

    text = re.sub(r"\d+(?:,\d+)*(?:\.\d+)?", _replace_number, text)

    # 8. Transliterate known English words / acronyms to Telugu script
    def _replace_latin(match: re.Match) -> str:
        w = match.group(0)
        if w in _CASE_SENSITIVE_LEXICON:
            return _CASE_SENSITIVE_LEXICON[w]
        lw = w.lower()
        if lw in _ENGLISH_TO_TELUGU:
            return _ENGLISH_TO_TELUGU[lw]
        return w

    text = re.sub(r"[A-Za-z]+", _replace_latin, text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _assimilate_anusvara(next_char: str) -> str:
    """Determine homorganic nasal phoneme for Telugu Anusvara based on following consonant."""
    if next_char in VELAR_CHARS:
        return "ŋ"
    if next_char in PALATAL_CHARS:
        return "ɲ"
    if next_char in RETROFLEX_CHARS:
        return "ɳ"
    if next_char in DENTAL_CHARS:
        return "n"
    return "m"


def _phonemize_latin_chunk(chunk: str) -> List[str]:
    """Digraph-aware rule-based English G2P fallback using TELUGU_PHONEMES."""
    w = chunk.lower()
    # Handle silent trailing 'e' on words > 2 letters ending in consonant + 'e'
    if len(w) > 2 and w.endswith("e") and w[-2] not in "aeiouy":
        w = w[:-1]
    out: List[str] = []
    i = 0
    n = len(w)
    while i < n:
        matched = False
        for dg, phs in _EN_DIGRAPHS:
            if w.startswith(dg, i):
                out.extend(phs)
                i += len(dg)
                matched = True
                break
        if matched:
            continue
        ch = w[i]
        # Collapse doubled identical consonants (e.g., 'll' -> 'l')
        if i + 1 < n and w[i + 1] == ch and ch not in "aeio":
            i += 1
        if ch in _EN_SINGLE:
            out.extend(_EN_SINGLE[ch])
        i += 1
    return out


def phonemize_word(word: str) -> Tuple[List[str], List[int]]:
    """
    Convert a single Telugu (or fallback Latin) word into (phonemes, stress_ids).
    Stress IDs:
      0 = consonant / non-vowel
      1 = heavy vowel (long vowel / diphthong) OR word-initial vowel
      2 = non-initial light (short) vowel
    """
    phonemes: List[str] = []
    i = 0
    n = len(word)

    while i < n:
        ch = word[i]

        if ch in INDEPENDENT_VOWELS:
            phonemes.extend(INDEPENDENT_VOWELS[ch])
            i += 1

        elif ch in CONSONANTS:
            phonemes.append(CONSONANTS[ch])
            if i + 1 < n and word[i + 1] == VIRAMA:
                i += 2  # Inherent 'a' suppressed
            elif i + 1 < n and word[i + 1] in MATRAS:
                phonemes.extend(MATRAS[word[i + 1]])
                i += 2
            else:
                phonemes.append("a")  # Inherent short 'a'
                i += 1

        elif ch == ANUSVARA:
            next_ch = word[i + 1] if i + 1 < n else ""
            phonemes.append(_assimilate_anusvara(next_ch))
            i += 1

        elif ch == VISARGA:
            phonemes.append("h")
            i += 1

        elif ch.isascii() and ch.isalpha():
            j = i
            while j < n and word[j].isascii() and word[j].isalpha():
                j += 1
            phonemes.extend(_phonemize_latin_chunk(word[i:j]))
            i = j

        else:
            # Skip unrecognized diacritics/symbols safely
            i += 1

    # Assign syllable weight / stress IDs
    stresses: List[int] = []
    seen_first_vowel = False
    for ph in phonemes:
        if ph in ALL_VOWELS:
            if not seen_first_vowel or ph in LONG_VOWELS:
                stresses.append(1)
            else:
                stresses.append(2)
            seen_first_vowel = True
        else:
            stresses.append(0)

    return phonemes, stresses


class TeluguPhonemizer:
    """Main G2P interface used across alignment, training, and inference."""

    def __init__(self) -> None:
        self.vocab = VOCAB
        self.phoneme_to_id = PHONEME_TO_ID
        self.id_to_phoneme = ID_TO_PHONEME

    @property
    def vocab_size(self) -> int:
        return len(self.vocab)

    def text_to_phonemes(self, text: str) -> Tuple[List[str], List[int]]:
        """Convert full Telugu sentence into IPA phoneme list + stress IDs."""
        norm = normalize_telugu_text(text)
        tokens = re.findall(r"[^\s,;:\.\!\?]+|[,;:\.\!\?]", norm)

        phonemes: List[str] = ["<sil>"]
        stresses: List[int] = [0]

        for tok in tokens:
            if tok in {",", ";", ":"}:
                if phonemes[-1] == "<sp>":
                    phonemes.pop()
                    stresses.pop()
                if phonemes[-1] not in {"<comma>", "<period>", "<quest>", "<sil>"}:
                    phonemes.append("<comma>")
                    stresses.append(0)
            elif tok in {".", "!"}:
                if phonemes[-1] == "<sp>":
                    phonemes.pop()
                    stresses.pop()
                if phonemes[-1] not in {"<period>", "<quest>", "<sil>"}:
                    phonemes.append("<period>")
                    stresses.append(0)
            elif tok == "?":
                if phonemes[-1] == "<sp>":
                    phonemes.pop()
                    stresses.pop()
                if phonemes[-1] not in {"<period>", "<quest>", "<sil>"}:
                    phonemes.append("<quest>")
                    stresses.append(0)
            else:
                w_ph, w_st = phonemize_word(tok)
                if not w_ph:
                    continue
                if phonemes[-1] not in {"<sil>", "<sp>", "<comma>", "<period>", "<quest>"}:
                    phonemes.append("<sp>")
                    stresses.append(0)
                phonemes.extend(w_ph)
                stresses.extend(w_st)

        if phonemes[-1] != "<sil>":
            phonemes.append("<sil>")
            stresses.append(0)

        return phonemes, stresses

    def encode(self, text: str) -> Tuple[List[int], List[int], List[str]]:
        """Encode Telugu text to (phoneme_ids, stress_ids, phoneme_symbols)."""
        phonemes, stresses = self.text_to_phonemes(text)
        ids = [self.phoneme_to_id[p] for p in phonemes]
        return ids, stresses, phonemes


if __name__ == "__main__":
    g2p = TeluguPhonemizer()
    print(f"Telugu Tiny-Voca v3 Vocab Size: {g2p.vocab_size}")
    samples = [
        "05-06-2026 లోపు office meeting కోసం ₹3,850 చెల్లించాలి.",
        "ఖమ్మం నుండి school fee payment కోసం 98480 12345 నంబర్‌కు కాల్ చేయండి.",
        "మీ electricity bill verification కోసం ఓటీపీ 5614 నమోదు చేసి pincode 520010 చూడండి.",
        "ಪ್ರಾಜಾ ರಾಜ್ಯಂ ಪಾಟ್ಟಿ ఈది 2026 లో 18% ఓట్లు సాధించింది.",
    ]
    for s in samples:
        ids, st, ph = g2p.encode(s)
        print(f"\nInput   : {s}")
        print(f"Norm    : {normalize_telugu_text(s)}")
        print(f"Phonemes: {' '.join(ph)}")
        print(f"Length  : {len(ids)} tokens")
