"""Tiny Voca Fast for Android: what api.py needs of the Korean front end, which is JavaScript (assets/js/ko, run by tvf/js.py)."""
from types import SimpleNamespace

from tvf import js

SYMBOLS = ("<pad>", "<bos>", "<eos>", "<sp>", ",", ".", "?", "!", ";", ":", "—", "p", "t", "k", "tɕ", "p͈",
           "t͈", "k͈", "tɕ͈", "pʰ", "tʰ", "kʰ", "tɕʰ", "s", "s͈", "h", "m", "n", "ŋ", "l", "p̚", "t̚",
           "k̚", "i", "e", "ɛ", "a", "ʌ", "o", "u", "ɯ", "j", "w", "ɰ", "<r00>", "<r01>", "<r02>", "<r03>",
           "<r04>", "<r05>", "<r06>", "<r07>", "<r08>", "<r09>", "<r10>", "<r11>", "<r12>", "<r13>", "<r14>", "<r15>",)
_FIRST_PHONE = 11


class NothingToPronounce(ValueError):
    pass


def frontend_fingerprint():
    return "pocket-voices-ko"


def phonemize(text):
    ids, packed = js.tokens("ko", text)
    if all(i < _FIRST_PHONE for i in ids):
        raise NothingToPronounce(text)
    return SimpleNamespace(ids=ids, stress=packed)


# the letters of the alphabet by themselves
LETTERS = dict(zip("ㄱㄴㄷㄹㅁㅂㅅㅇㅈㅊㅋㅌㅍㅎㄲㄸㅃㅆㅉㅏㅑㅓㅕㅗㅛㅜㅠㅡㅣㅐㅒㅔㅖㅘㅙㅚㅝㅞㅟㅢ",
                   "기역 니은 디귿 리을 미음 비읍 시옷 이응 지읒 치읓 키읔 티읕 피읖 히읗 쌍기역 쌍디귿 쌍비읍 쌍시옷 쌍지읒 "
                   "아 야 어 여 오 요 우 유 으 이 애 얘 에 예 와 왜 외 워 웨 위 의".split()))
