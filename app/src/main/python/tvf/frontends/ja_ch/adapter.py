"""Tiny Voca Fast for Android: what api.py needs of the voices of chibi-tts, a Japanese model whose code continues tiny-voca's.
text.py is chibi-tts's own file, yomi.py and words.py are chibi-yomi's (text.py and words.py there), which gives a sentence its
reading and accents; reader.py runs it, from the package ja-yomi. That model learned from sentences and guesses at long numbers,
so numbers, addresses, units and spelled words are written out here."""
import hashlib
import json
import re
from types import SimpleNamespace

from . import text as published
from . import yomi
from .words import UNITS

PACKAGE = "ja-yomi"
SYMBOLS = published.SYMBOLS
_LONGEST = 200  # characters read at once: the reading model takes 512, numbers and signs in words
_reader = None


class NothingToPronounce(ValueError):
    pass


def frontend_fingerprint():
    return hashlib.sha256(json.dumps(published.identity(), ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def prepare(voices):
    global _reader
    if _reader is None:
        from .reader import Reader
        _reader = Reader(voices / PACKAGE)


#: the numerals whose sounds change
_SOUNDS = {"三百": "サンビャク", "六百": "ロッピャク", "八百": "ハッピャク", "三千": "サンゼン", "八千": "ハッセン"}
_DIGITS = "〇一二三四五六七八九"
_KANA = ("", "イチ", "ニ", "サン", "ヨン", "ゴ", "ロク", "ナナ", "ハチ", "キュウ")
_numerals = {}  # of the sentence being read
_SPOKEN = ("ゼロ", *_DIGITS[1:])
_LETTERS = dict(zip("abcdefghijklmnopqrstuvwxyz", (
    "エー ビー シー ディー イー エフ ジー エイチ アイ ジェー ケー エル エム エヌ オー ピー キュー アール エス ティー ユー ブイ ダブリュー エックス ワイ ゼット").split()))
_SIGNS = {":": "コロン", "/": "スラッシュ", ".": "ドット", "@": "アット", "-": "ハイフン", "_": "アンダーバー", "?": "はてな", "=": "イコール", "&": "アンド",
          "%": "パーセント", "#": "シャープ", "+": "プラス", "~": "チルダ"}
_ADDRESS = re.compile(r"(?<![\w@.])(?:https?://[!-~]+|www\.[!-~]+|[A-Za-z0-9_.+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+"
                      r"|[A-Za-z][A-Za-z0-9-]*(?:\.[A-Za-z0-9-]+)*\.(?:jp|com|org|net|info|io|app|dev|tv|ai|kz|ru|su|co)(?![A-Za-z0-9])(?:/[!-~]*)?)", re.IGNORECASE)
_UNITS = {**UNITS, "km": "キロメートル", "m": "メートル", "cm": "センチメートル", "mm": "ミリメートル", "kg": "キログラム", "g": "グラム", "mg": "ミリグラム",
          "l": "リットル", "L": "リットル", "ml": "ミリリットル", "mL": "ミリリットル", "km/h": "キロメートル毎時", "m/s": "メートル毎秒", "KB": "キロバイト",
          "MB": "メガバイト", "GB": "ギガバイト", "TB": "テラバイト", "Hz": "ヘルツ", "kHz": "キロヘルツ", "MHz": "メガヘルツ", "GHz": "ギガヘルツ", "W": "ワット",
          "kW": "キロワット", "V": "ボルト", "A": "アンペア", "°C": "度", "°F": "度", "°": "度", "%": "パーセント", "‰": "パーミル"}
_UNIT = re.compile(r"(?<=\d)\s?(" + "|".join(sorted(map(re.escape, _UNITS), key=len, reverse=True)) + r")(?![\w/])", re.ASCII)
_MONEY = {"$": "ドル", "€": "ユーロ", "£": "ポンド", "¥": "円", "₸": "テンゲ", "₽": "ルーブル"}
_NUMBER = re.compile(r"(?<![\d.,])(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)*(?![\d])")
LETTERS = {"は": "ハ", "へ": "ヘ", "ー": "ちょうおん", "っ": "ちいさい つ", "ッ": "ちいさい つ", "ゃ": "ちいさい や", "ゅ": "ちいさい ゆ", "ょ": "ちいさい よ",
           "ャ": "ちいさい や", "ュ": "ちいさい ゆ", "ョ": "ちいさい よ", "ぁ": "ちいさい あ", "ぃ": "ちいさい い", "ぅ": "ちいさい う", "ぇ": "ちいさい え", "ぉ": "ちいさい お",
           "ァ": "ちいさい あ", "ィ": "ちいさい い", "ゥ": "ちいさい う", "ェ": "ちいさい え", "ォ": "ちいさい お"}


def _thousands(n):
    """1 to 9999 in characters and in kana."""
    said = kana = ""
    for value, unit, sound in ((1000, "千", "セン"), (100, "百", "ヒャク"), (10, "十", "ジュウ"), (1, "", "")):
        digit = n // value % 10
        if digit:
            written = (_DIGITS[digit] if digit > 1 or value == 1 else "") + unit
            said += written
            kana += _SOUNDS.get(written) or (_KANA[digit] if digit > 1 or value == 1 else "") + sound
    return said, kana


def number(digits, alone=False):
    """What the model reads right: numbers of up to four digits as they are, and the higher part of longer ones in characters
    ("1234567" -> 百二十三万4567), with its kana in _numerals; one that starts with a zero, or is too long for a name, digit by digit."""
    if len(digits) > 1 and digits[0] == "0" or len(digits) > 20:
        return " ".join(_SPOKEN[int(d)] for d in digits)
    n, last = divmod(int(digits), 10000)
    if alone and last > 99:  # nothing after it changes its sounds, as 本 would
        _numerals[str(last)] = _thousands(last)[1]
    if not n:
        return str(last) if last else "ゼロ"
    said = kana = ""
    for unit, sound in (("万", "マン"), ("億", "オク"), ("兆", "チョウ"), ("京", "ケイ")):
        n, group = divmod(n, 10000)
        if group:
            characters, sounds = _thousands(group)
            if group % 10000 == 1000:
                characters, sounds = "一千", "イッセン"
            if unit in "兆京":  # イッチョウ, ハッチョウ, ジュッチョウ
                sounds = re.sub("(イ|ハ)チ$", r"\1ッ", sounds)
                sounds = re.sub("ジュウ$", "ジュッ", sounds)
            said, kana = characters + unit + said, sounds + sound + kana
    _numerals[said] = kana
    return said + (str(last) if last else "")


def _written(match):
    whole, *fraction = match.group(0).replace(",", "").split(".")
    if len(fraction) == 1:
        return number(whole) + "点" + "".join(_SPOKEN[int(d)] for d in fraction[0])
    if not fraction:
        return number(whole, alone=not match.string[match.end():match.end() + 1].isalnum())
    return "点".join(map(number, (whole, *fraction)))  # a version: 1.5.3


def _address(match):
    address = match.group(0)
    end = re.search(r"[.,;:!?)\"']*$", address).group(0)
    parts = re.findall(r"[A-Za-z]+|\d+|.", address[:len(address) - len(end)])
    return " " + " ".join(_SIGNS.get(p, p) for p in parts) + " " + end


def _spelled(match):
    word = match.group(0)
    if len(word) == 1 or not re.search("[aeiouy]", word, re.IGNORECASE):
        return "".join(_LETTERS[c] for c in word.lower())
    return word


def _written_out(sentence):
    said = yomi.normalize(sentence).replace("−", "-").replace("℃", "度").replace("(株)", "株式会社").replace("(有)", "有限会社")
    said = _ADDRESS.sub(_address, said)
    said = re.sub(r"([$€£¥₸₽])\s?(\d[\d.,]*\d|\d)", lambda m: m.group(2) + _MONEY[m.group(1)], said)
    said = re.sub(r"(?<=\d):(?=\d)", " ", said)
    said = _UNIT.sub(lambda m: _UNITS[m.group(1)], said)
    said = re.sub(r"(?<![\w)])-(?=\d)", "マイナス", said)
    said = re.sub(r"\+(?=\d)", "プラス", said)
    said = _NUMBER.sub(_written, said)
    said = re.sub(r"(?<![A-Za-z])[A-Za-z]+(?![A-Za-z])", _spelled, said)
    return "".join(c if _reader.knows(c) else " " for c in said)


def read(sentence):
    """The reading of a sentence, layer 1: (symbols, pitch). For ../ja_ga too."""
    _numerals.clear()
    said = _written_out(sentence).strip()
    if not any(c.isalnum() for c in said):
        raise NothingToPronounce(sentence)
    said = re.sub(r"[.\s]+$", "", said)
    return _reader.read(published.finished(said), _numerals.items())


def phonemize(sentence):
    if len(sentence) > _LONGEST:
        return SimpleNamespace(ids=[0] * 513, stress=[0] * 513)  # more than a voice takes: api.py cuts it
    try:
        _, ids, pitch = published.model_input(*read(sentence))
    except ValueError as error:  # yomi.NothingToRead too
        raise NothingToPronounce(sentence) from error
    if [published.SYMBOLS[i] for i in ids if published.SYMBOLS[i] not in ("<bos>", "<eos>", "_", "?", "!")] == ["s", "U"]:
        at = next(k for k, i in enumerate(ids) if published.SYMBOLS[i] == "U")  # す alone, read letter by letter: a whisper otherwise
        ids, pitch = list(ids), list(pitch)
        ids[at], pitch[at - 1:at + 1] = published.SYMBOLS.index("u"), [3, 3]
    return SimpleNamespace(ids=ids, stress=pitch)
