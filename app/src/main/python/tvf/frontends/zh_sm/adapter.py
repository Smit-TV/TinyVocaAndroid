"""Tiny Voca Fast for Android: Mandarin for the voices of small_tts: characters read as for chibi-cn-tts (../zh_yq), with the sounds of its model:
tones on the sounds of a syllable's final, and the words of a clause without spaces between them."""
import re

from tvf import frontends
from tvf.frontends.small import SYMBOLS, frontend_fingerprint, inputs  # noqa: F401

_chinese = frontends.load("zh_yq")
NothingToPronounce = _chinese.NothingToPronounce
_INITIALS = dict(zip("b p m f d t n l g k h j q x zh ch sh r z c s".split(), "p pʰ m f t tʰ n l k kʰ x tɕ tɕʰ ɕ ʈʂ ʈʂʰ ʂ ɻ ts tsʰ s".split()))
_FINALS = {final: sounds.split() for final, sounds in (item.split("=") for item in (
    "a=a|o=o|e=ɤ|eh=ie|ai=ai|ei=ei|ao=au|ou=ou|an=a n|en=ɤ n|ang=a ŋ|eng=ɤ ŋ|er=ɚ|ii=ɨ|iii=ɨ|i=i|ia=ia|io=iou|ie=ie|iao=i au|iou=iou|ian=ie n|in=i n|"
    "iang=ia ŋ|ing=i ŋ|u=u|ua=ua|uo=uo|uai=uai|uei=uei|uan=ua n|uen=uə n|uang=ua ŋ|ueng=uə ŋ|ong=uŋ|v=y|ve=ye|van=ye n|vn=y n|iong=y uŋ|rr=ɚ").split("|"))}
_MARKS = {"，": ",", "、": ",", "。": ".", "！": "!", "？": "?", "；": ";", "：": ":", "（": "(", "）": ")", "“": '"', "”": '"', "《": '"', "》": '"', "…": "…", "—": "—",
          ",": ",", ".": ".", "!": "!", "?": "?", ";": ";", ":": ":"}


def _clause(said):
    phones = _chinese.phonemize(said)
    out = []
    for symbol, tone in zip((_chinese.SYMBOLS[i] for i in phones.ids), phones.stress):
        if symbol in _INITIALS:
            out.append((_INITIALS[symbol], 0))
        elif symbol in _FINALS:
            out += [(sound, tone + 2 if tone else 0) for sound in _FINALS[symbol]]
    return out


def phonemize(text):
    said = frontends.load("zh").in_characters(text)
    parts = []
    for piece in re.split("([" + re.escape("".join(_MARKS)) + "])", said):
        if piece in _MARKS:
            parts.append(_MARKS[piece])
        elif piece.strip():
            try:
                parts.append(_clause(piece))
            except NothingToPronounce:
                pass
    words = [part for part in parts if not isinstance(part, str)]
    if len(words) == 1 and all(level in (0, 7) for _, level in words[0]):  # "啊" alone, in the neutral tone, is hardly heard
        words[0][:] = [(sound, level and 3) for sound, level in words[0]]
    phones = inputs(parts)
    if phones is None:
        raise NothingToPronounce(text)
    return phones
