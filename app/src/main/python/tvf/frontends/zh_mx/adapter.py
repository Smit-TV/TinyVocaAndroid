"""Tiny Voca Fast for Android: Chinese with English words for the voices of tiny-voca-mix. Of its published files zh_text.py (the sounds,
readings by context) and reading_rules.py (more readings) are next to this one; its own readings come from Misaki, spaCy and jieba, which are
too large for a phone: here ../zh_al finds the words, tones and tone changes of the Chinese (by the same rules of PaddleSpeech), and
the app's English front end reads the English."""
import re
from types import SimpleNamespace

from tvf import frontends

from . import reading_rules
from . import zh_text as zh
from .zh_text import NothingToPronounce  # noqa: F401

_CONSONANTS = ("p", "b", "t", "d", "k", "ɡ", "f", "v", "θ", "ð", "s", "z", "ʃ", "ʒ", "h", "m", "n", "ŋ", "l", "ɹ", "j", "w", "tʃ", "dʒ", "ɾ", "ʔ")
_VOWELS = ("ə", "ɐ", "ɚ", "ᵻ", "ɪ", "i", "iː", "ɛ", "æ", "ʌ", "ɑː", "ɔ", "ɔː", "ʊ", "uː", "ɜː", "eɪ", "aɪ", "ɔɪ", "oʊ", "aʊ", "iə", "oː",
           "ɑːɹ", "ɔːɹ", "oːɹ", "ɪɹ", "ɛɹ", "ʊɹ", "aɪɚ", "aɪə", "əl", "n̩")
SYMBOLS = zh.SPECIALS + zh.PUNCTUATION + tuple("zh/" + p for p in zh.PHONES) + tuple("en/" + p for p in _CONSONANTS + _VOWELS)
_ID = {s: i for i, s in enumerate(SYMBOLS)}
_SPACE, _FIRST_PHONE = _ID[zh.SP], len(zh.SPECIALS) + len(zh.PUNCTUATION)
_FIRST_VOWEL = _ID["en/ə"]
_HAN = re.compile("[\u3400-\u9fff]")
_MARKS = {"，": ",", "、": ",", "。": ".", "？": "?", "！": "!", "；": ";", "：": ":", "…": "…", "—": "—"}
# numbers with their units are Chinese; addresses and the other Latin words are English
_PARTS = re.compile(r"(\d[\d.,]*\s?(?:km/h|m/s|km|cm|mm|kg|mg|ml|mL|[KMGT]B|[kMG]?Hz|°C|°F|℃|[mgLlWV])(?![A-Za-z]))"
                    r"|((?:https?://|www\.)[!-~]+|[\w.+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+|[A-Za-z][A-Za-z0-9'’_+#&-]*(?:[ .][A-Za-z][A-Za-z0-9'’_+#&-]*)*)", re.ASCII)
_UNITS = {"km/h": "公里每小时", "m/s": "米每秒", "km": "公里", "cm": "厘米", "mm": "毫米", "kg": "公斤", "mg": "毫克", "ml": "毫升", "mL": "毫升", "KB": "千字节", "MB": "兆字节",
          "GB": "吉字节", "TB": "太字节", "Hz": "赫兹", "kHz": "千赫兹", "MHz": "兆赫兹", "GHz": "吉赫兹", "m": "米", "g": "克", "l": "升", "L": "升", "W": "瓦", "V": "伏"}
_UNIT = re.compile(r"(?<=\d)\s?(" + "|".join(sorted(_UNITS, key=len, reverse=True)) + r")(?![A-Za-z/])", re.ASCII)
_english = None


def use_english(frontend):
    global _english
    _english = frontend


def frontend_fingerprint():
    return "77649b2a1f6486ede7112e5093492888c15bb03177036778624af4b22378a953"


def _readings(characters):
    out = {}
    for word, reading in zh._NEUTRAL_WORDS.items():
        for m in re.finditer(word, characters):
            out[m.end() - 1] = reading
    out.update({**reading_rules.lexical_readings(characters), **out})
    for pattern, reading in zh._READING_RULES:
        for m in pattern.finditer(characters):
            out[m.start(1)] = reading
    for place in zh.fixed_one_positions(characters):
        out[place] = "yi1"
    return out


def _syllable(pinyin):
    rhotic = re.fullmatch(r"(.+)r([1-5])", pinyin) if not pinyin.startswith("er") else None
    parts = zh.split_pinyin(rhotic[1] + rhotic[2] if rhotic else {"n": "en", "ng": "eng", "m": "mu", "hm": "heng", "yo": "you"}.get(pinyin[:-1], pinyin[:-1]) + pinyin[-1])
    if parts is None:
        return []
    initial, final, tone = parts
    return [_ID["zh/" + p] for p in ([initial] if initial else []) + [f"{final}{tone}"] + (["r"] if rhotic else [])]


def _chinese(part, ids, stress):
    base = frontends.load("zh_al")
    try:
        said = frontends.load("zh").in_characters(part).replace(" ", "")
    except ValueError:  # marks only
        said = "".join(c for c in part.translate(str.maketrans(",.?!;:", "，。？！；：")) if c in _MARKS)
    said = base.tranditional_to_simplified(said)
    from importlib import import_module
    rules = import_module(base.__package__ + ".frontend")
    readings, fixed = rules.base_readings(said), _readings(said)
    several = rules.polyphonic_mask(said)
    for place, reading in fixed.items():
        readings[place], several[place] = reading, True
    surface, _ = base._frontend.rules.apply(said, readings, several)
    for place, reading in fixed.items():
        if reading == "yi1" and surface[place]:  # "第一": its tone does not change
            surface[place] = reading
    for c, pinyin in zip(said, surface):
        new = _syllable(pinyin) if pinyin else [_ID[_MARKS[c]]] if c in _MARKS and ids[-1] != _ID[_MARKS[c]] else []
        ids += new
        stress += [0] * len(new)


def _foreign(part, ids, stress):
    alone = part.strip(" .,!?;:")
    english, levels = _english.spell_letter(alone) if len(alone) == 1 else _english.encode(part)
    if ids[-1] >= _FIRST_PHONE:
        ids.append(_SPACE)
        stress.append(0)
    end = len(english) - 1
    if not _HAN.search(part):
        while end > 1 and english[end - 1] < _FIRST_PHONE:  # the full stop that the English front end adds
            end -= 1
    first = _ID["en/p"]
    for token, level in zip(english[1:end], levels[1:end]):
        token = token if token < _FIRST_PHONE else token - _FIRST_PHONE + first
        ids.append(token)
        stress.append(level if token >= _FIRST_VOWEL else 0)


def phonemize(sentence):
    ids, stress = [_ID[zh.BOS]], [0]
    sentence = _UNIT.sub(lambda m: _UNITS[m[1]], sentence) if _HAN.search(sentence) else sentence
    if re.search("[A-Za-z]", sentence) and not _HAN.search(sentence):
        _foreign(sentence, ids, stress)
        last = re.search(r"([.?!,…])[\"')\]\s]*$", sentence)
        if last:
            ids.append(_ID[last[1]])
            stress.append(0)
    else:
        at = 0
        for m in _PARTS.finditer(sentence):
            if m[2] is None:
                continue
            if sentence[at:m.start()].strip():
                _chinese(sentence[at:m.start()], ids, stress)
            _foreign(m[2], ids, stress)
            at = m.end()
        if sentence[at:].strip():
            _chinese(sentence[at:], ids, stress)
    if not any(i >= _FIRST_PHONE for i in ids):
        raise NothingToPronounce(sentence)
    return SimpleNamespace(ids=ids + [_ID[zh.EOS]], stress=stress + [0])
