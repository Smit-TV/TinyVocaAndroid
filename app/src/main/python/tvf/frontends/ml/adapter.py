"""Malayalam text as the inputs of Cyrax321/tui-voice-mini-ml, written here from the model's own tables: vocab_plan.json (which of
eSpeak NG's Malayalam sounds has which number) and the symbols in its config.json. The model was trained without stress marks."""
import json
import re
import unicodedata
from pathlib import Path
from types import SimpleNamespace

from tvf.frontends import espeakcli

_plan = json.loads((Path(__file__).parent / "vocab_plan.json").read_text(encoding="utf-8"))
SYMBOLS = tuple(_plan["symbols"])
_IDS = {symbol: i for i, symbol in enumerate(SYMBOLS)}
_SOUNDS = {**_IDS, **_plan["mapping"]}
_BOS, _EOS, _SPACE = _IDS["<bos>"], _IDS["<eos>"], _IDS["<sp>"]
_FIRST_SOUND = _IDS["p"]
# sounds of the English words, which eSpeak reads with its English voice: the nearest the model learned
_NEAREST = {"əʊ": "oː", "oʊ": "oː", "eɪ": "eː", "ɔɪ": "o j", "w": "v", "θ": "t", "ð": "d", "z": "s", "ʒ": "ʃ", "æ": "ɛ", "ɑː": "aː", "ɑ": "aː",
            "ɔː": "oː", "ɔ": "o", "ʌ": "ɐ", "ʊ": "u", "ɚ": "ə r", "ɜː": "ə r", "ɜ": "ə", "ɹ": "r", "ʔ": "", "ᵻ": "ɪ", "a": "ɐ", "ʋ": "v",
            "iə": "i ə", "ɒ": "o", "n̩": "ə n", "əl": "ə l", "aɪə": "aɪ ə", "aɪɚ": "aɪ ə r", "ɑːɹ": "aː r", "ɔːɹ": "oː r", "oːɹ": "oː r",
            "ɪɹ": "ɪ r", "ɛɹ": "ɛ r", "ʊɹ": "u r", "ɐː": "aː", "ʰ": "", "x": "k"}
_PAUSES = {"।": ".", "…": ".", "॥": "."}
_CLAUSE = re.compile(r"(?<!\d)[.,;:?!]|[.,;:?!](?!\d)")
_LANGUAGE = re.compile(r"\((?:_?[a-z]_?){2,3}(?:-(?:_?[a-z0-9]_?)+)*\)")


class NothingToPronounce(ValueError):
    pass


def frontend_fingerprint():
    return "tui-voice-mini-ml"


def _sound(unit):
    """The numbers of one eSpeak sound."""
    if unit in _NEAREST:
        return [_SOUNDS[s] for s in _NEAREST[unit].split()]
    if unit in _SOUNDS:
        return [_SOUNDS[unit]]
    plain = re.sub("(.)\\1+", r"\1", re.sub("[ːʰʱʲ\u032a\u0329\u0303.]", "", unit))
    if plain in _NEAREST:
        return [_SOUNDS[s] for s in _NEAREST[plain].split()]
    if plain in _SOUNDS:
        return [_SOUNDS[plain]]
    return [i for c in plain for i in _sound(c)] if len(plain) > 1 else []


def _words(clause):
    for word in _LANGUAGE.sub("", espeakcli.ipa(clause, "ml")).split():
        units = [unit.strip("ˈˌ'ˑ.") for unit in re.sub(r"[()]", "", word).split("_")]
        yield [i for unit in units if unit for i in _sound(unit)]


def phonemize(text):
    text = unicodedata.normalize("NFC", text)
    text = re.sub("[\u200b\u200e\u200f\u2060\ufeff]", "", text)  # not the joiners: they choose the form of a letter
    text = "".join(_PAUSES.get(c, c) for c in text)
    text = re.sub(r"(?<=\d)\s?%", " ശതമാനം ", text)
    text = re.sub(r"(?<![\w-])[-−](?=\d)", " മൈനസ് ", text)
    text = re.sub(r"\s[-–—]+\s|—", " , ", text)
    text = re.sub(r"[^\w\s.,;:?!\u200c\u200d\u0d00-\u0d7f]|_", " ", text)
    ids, start = [_BOS], 0
    marks = [(m.start(), m.group()) for m in _CLAUSE.finditer(text)] + [(len(text), "")]
    for end, mark in marks:
        clause = text[start:end].strip()
        start = end + 1
        for word in _words(clause) if clause else ():
            if word:
                if ids[-1] >= _FIRST_SOUND:
                    ids.append(_SPACE)
                ids += word
        if mark and ids[-1] >= _FIRST_SOUND:
            ids.append(_IDS[mark])
    if not any(i >= _FIRST_SOUND for i in ids):
        raise NothingToPronounce(text)
    ids.append(_EOS)
    return SimpleNamespace(ids=ids, stress=[0] * len(ids))


LETTERS = {"ാ": "ആ ചിഹ്നം", "ി": "ഇ ചിഹ്നം", "ീ": "ഈ ചിഹ്നം", "ു": "ഉ ചിഹ്നം", "ൂ": "ഊ ചിഹ്നം", "ൃ": "ഋ ചിഹ്നം", "െ": "എ ചിഹ്നം", "േ": "ഏ ചിഹ്നം",
           "ൈ": "ഐ ചിഹ്നം", "ൊ": "ഒ ചിഹ്നം", "ോ": "ഓ ചിഹ്നം", "ൌ": "ഔ ചിഹ്നം", "ൗ": "ഔ ചിഹ്നം", "്": "ചന്ദ്രക്കല", "ം": "അനുസ്വാരം", "ഃ": "വിസർഗ്ഗം",
           "ൺ": "ണ ചില്ല്", "ൻ": "ന ചില്ല്", "ർ": "ര ചില്ല്", "ൽ": "ല ചില്ല്", "ൾ": "ള ചില്ല്", "ൿ": "ക ചില്ല്"}
