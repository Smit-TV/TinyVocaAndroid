"""Tiny Voca Fast for Android: the Persian front end of tiny-ava v2, rewritten in Python from the Kotlin of its Android
app (github.com/mallahyari/tiny-ava, Apache-2.0: PersianTextNormalizer, PersianPhonemeMapper, PersianKeyboardPhonemes;
tables.json is taken from there). The words are read by its small ByT5 model (persian-g2p-tiny, MIT), which comes as
the package fa-g2p."""
import json
import re
import unicodedata
from collections import OrderedDict
from pathlib import Path
from types import SimpleNamespace

HELPER = "fa-g2p"
_TABLES = json.loads(Path(__file__).with_name("tables.json").read_text(encoding="utf-8"))
SPECIALS = ("<pad>", "<bos>", "<eos>", "<sp>", "<unk>")
PUNCTUATION = (",", ".", "?", "!", ";", ":", '"', "'", "(", ")", "—", "…")
CONSONANTS = ("p", "b", "t", "d", "k", "ɡ", "f", "v", "θ", "ð", "s", "z", "ʃ", "ʒ", "h",
              "m", "n", "ŋ", "l", "ɹ", "j", "w", "tʃ", "dʒ", "ɾ", "ʔ", "q", "x", "r")
VOWELS = ("ə", "ɐ", "ɚ", "ᵻ", "ɪ", "i", "iː", "ɛ", "æ", "ʌ", "ɑː", "ɔ", "ɔː", "ʊ", "uː", "ɜː",
          "eɪ", "aɪ", "ɔɪ", "oʊ", "aʊ", "iə", "oː",
          "ɑːɹ", "ɔːɹ", "oːɹ", "ɪɹ", "ɛɹ", "ʊɹ", "aɪɚ", "aɪə", "əl", "n̩", "a", "e", "o", "u", "ɑ")
PHONES = frozenset(CONSONANTS + VOWELS)
SYMBOLS = SPECIALS + PUNCTUATION + CONSONANTS + VOWELS
ID = {s: i for i, s in enumerate(SYMBOLS)}
_IPA = {"a": "a", "A": "ɑ", "e": "e", "o": "o", "i": "i", "u": "u", "p": "p", "b": "b", "t": "t", "d": "d", "k": "k",
        "g": "ɡ", "q": "q", "?": "ʔ", "f": "f", "v": "v", "s": "s", "z": "z", "S": "ʃ", "Z": "ʒ", ";": "ʒ", "x": "x",
        "h": "h", "C": "tʃ", "j": "dʒ", "m": "m", "n": "n", "l": "l", "r": "r", "y": "j"}


class NothingToPronounce(ValueError):
    pass


def frontend_fingerprint():
    return "33d3291d78b2f29ff5fdde148df7a0732ca8642c1b9da7bc3954e3b62021863d"  # tiny-ava v2's, as published


# ---- the text in words -------------------------------------------------------------------------------------

_FOLD = {"ي": "ی", "ى": "ی", "ك": "ک", "ة": "ه", "ۀ": "ه", "أ": "ا", "إ": "ا", "ٱ": "ا", "\u00a0": " ", ",": "،", "?": "؟",
         ";": "؛", "–": "—", "―": "—", '"': "«", "\u0640": None, "\u200b": None, "\u200d": None, "\ufeff": None}
_FOLD = str.maketrans(_FOLD)
_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
_ONES = ["", "یک", "دو", "سه", "چهار", "پنج", "شش", "هفت", "هشت", "نه"]
_TEENS = ["ده", "یازده", "دوازده", "سیزده", "چهارده", "پانزده", "شانزده", "هفده", "هجده", "نوزده"]
_TENS = ["", "ده", "بیست", "سی", "چهل", "پنجاه", "شصت", "هفتاد", "هشتاد", "نود"]
_HUNDREDS = ["", "صد", "دویست", "سیصد", "چهارصد", "پانصد", "ششصد", "هفتصد", "هشتصد", "نهصد"]


def _one_by_one(digits):
    return " ".join(_ONES[int(d)] or "صفر" for d in digits)


def _below_thousand(n):
    parts = [_HUNDREDS[n // 100]] if n >= 100 else []
    n %= 100
    if 10 <= n <= 19:
        parts.append(_TEENS[n - 10])
    else:
        parts += [w for w in (_TENS[n // 10], _ONES[n % 10]) if w]
    return " و ".join(parts)


def number(n):
    if n == 0:
        return "صفر"
    if n >= 10 ** 12:
        return _one_by_one(str(n))
    parts, scale = [], 0
    while n:
        n, chunk = divmod(n, 1000)
        if chunk:
            name = ("", "هزار", "میلیون", "میلیارد")[scale]
            parts.append("هزار" if chunk == 1 and scale == 1 else f"{_below_thousand(chunk)} {name}".strip())
        scale += 1
    return " و ".join(reversed(parts))


def _clock(m):
    hour, minute = int(m[1]), int(m[2])
    if hour > 24 or minute > 59:
        return m[0]
    return number(hour) + (f" و {number(minute)} دقیقه" if minute else "")


def _percent(m):
    whole, _, part = re.sub("[٫/]", ".", m[1]).partition(".")
    return number(int(whole)) + (f" ممیز {number(int(part))}" if part else "") + " درصد"


def _numbers(text):
    text = text.translate(_DIGITS)
    text = re.sub(r"(?<=\d)[,٬](?=\d{3})", "", text)  # Tiny Voca Fast: 25,000 is one number
    text = re.sub(r"\b(\d{1,2}):(\d{2})\b", _clock, text)
    text = re.sub(r"(\d+(?:[./٫]\d+)?)\s*[%٪]", _percent, text)
    text = re.sub(r"\b(\d+)[.٫](\d+)\b", lambda m: f"{number(int(m[1]))} ممیز {number(int(m[2]))}", text)
    return re.sub(r"\d+", lambda m: number(int(m[0])) if len(m[0]) <= 12 else _one_by_one(m[0]), text)


def normalize(text):
    text = unicodedata.normalize("NFC", text)
    text = re.sub(r"\b[A-Za-z][A-Za-z0-9\-]*\b", lambda m: _TABLES["english"].get(m[0].lower(), m[0]), text)
    text = _numbers(text).translate(_FOLD)
    text = re.sub("[\u064b-\u064d\u0652-\u065f\u0670]", "", text)
    text = re.sub(r"\.{3,}", "…", text)
    text = re.sub(r"-{2,}|\s-\s", "—", text)
    text = re.sub("\u200c+", "\u200c", text)
    text = re.sub("\\s+\u200c|\u200c\\s+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


# ---- words to phones, by the model -------------------------------------------------------------------------

_encoder = _decoder = None
_said = OrderedDict()


def prepare(voices):
    global _encoder, _decoder
    from onnxruntime import InferenceSession
    _encoder = InferenceSession(str(voices / HELPER / "g2p_encoder.onnx"))
    _decoder = InferenceSession(str(voices / HELPER / "g2p_decoder.onnx"))


def _read(phrase):
    """The phrase in the model's Latin letters ("salAm-e man"): greedy decoding, byte by byte."""
    if phrase in _said:
        _said.move_to_end(phrase)
        return _said[phrase]
    import numpy as np
    ids = np.array([[b + 3 for b in phrase.encode("utf-8")] + [1]], dtype=np.int64)
    mask = np.ones_like(ids)
    hidden = _encoder.run(["encoder_hidden_states"], {"input_ids": ids, "attention_mask": mask})[0]
    out = [0]
    for _ in range(min(2 * ids.shape[1] + 16, 400)):
        logits = _decoder.run(["logits"], {"decoder_input_ids": np.array([out], dtype=np.int64),
                                           "encoder_hidden_states": hidden, "encoder_attention_mask": mask})[0]
        token = int(logits[0, -1].argmax())
        if token == 1:
            break
        out.append(token)
    said = bytes(t - 3 for t in out if 3 <= t <= 258).decode("utf-8", "ignore").strip()
    _said[phrase] = said
    if len(_said) > 500:
        _said.popitem(last=False)
    return said


def _words(latin):
    out = []
    for word in latin.split():
        ending = ""
        for mark in ("ye", "e"):  # the ezafe, a weak syllable of its own
            if word.endswith("-" + mark) and len(word) > len(mark) + 1:
                word, ending = word[:-len(mark) - 1], mark
                break
        word = word.replace("-", "")
        if len(word) >= 2 and word[0] == "?" and word[1] in "aAeoiu":
            word = word[1:]
        phones = [[_IPA[c], 0] for c in word.replace("zh", "Z") if c in _IPA]
        for phone in reversed(phones):
            if phone[0] in VOWELS:
                phone[1] = 1
                break
        phones += [[_IPA[c], 2 if _IPA[c] in VOWELS else 0] for c in ending]
        if phones:
            out.append(phones)
    return out


def _tokens(pieces):
    symbols, stress = ["<bos>"], [0]
    for mark, words in pieces:
        if mark:
            if symbols[-1] != mark:
                symbols.append(mark)
                stress.append(0)
            continue
        for word in words:
            if symbols[-1] in PHONES:
                symbols.append("<sp>")
                stress.append(0)
            symbols += [p for p, _ in word]
            stress += [s for _, s in word]
    if not any(s in PHONES for s in symbols):
        raise NothingToPronounce()
    return SimpleNamespace(ids=[ID[s] for s in symbols + ["<eos>"]], stress=stress + [0])


_FOLD_MARKS = str.maketrans("،؟؛«»", ',?;""')
_MARK = re.compile("([" + re.escape("".join(PUNCTUATION)) + "])")


def phonemize(text):
    text = re.sub("[A-Za-z]+", " ", normalize(text)).translate(_FOLD_MARKS)  # other Latin words: another voice's
    pieces = []
    for piece in _MARK.split(text):
        piece = piece.strip()
        if piece in PUNCTUATION:
            pieces.append((piece, None))
        elif re.search("[\u0600-\u06ff]", piece):
            pieces.append((None, _words(_read(piece))))
    return _tokens(pieces)


def spell(character):
    """The name of one letter or mark, or None."""
    said = _TABLES["letters"].get(character) or _TABLES["symbols"].get(character) or {"\u0654": "hamze", "\u0655": "hamze-ye pAyin"}.get(character)
    return _tokens([(None, _words(said))]) if said else None
