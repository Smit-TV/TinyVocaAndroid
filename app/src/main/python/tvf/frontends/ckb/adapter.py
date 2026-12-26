"""Tiny Voca Fast for Android: Sorani (Central Kurdish) for our own Tiny Voca voice. Numbers, addresses and signs in words are ../kurdish;
the sounds of a word are found by AsoSoft's converter (asosoft_g2p.py, MIT). The voice was trained from a Russian table of 61 symbols, in
which Kurdish sounds have the places of Russian ones: PLACE and the layout must not change without training it again."""
import functools
import re
from types import SimpleNamespace

from tiny_voca_ru.frontend.symbols import SYMBOLS  # noqa: F401
from tiny_voca_ru.frontend.tokenize import NothingToPronounce, tokenize  # noqa: F401
from tvf.frontends import kurdish

from . import asosoft_g2p

_words = kurdish.Words(kurdish.SORANI, lambda c: "\u0600" <= c <= "\u06ff" and c.isalpha())
LETTERS = {"ا": "ئەلف", "ئ": "هەمزە", "ب": "بێ", "پ": "پێ", "ت": "تێ", "ث": "سێ", "ج": "جیم", "چ": "چیم", "ح": "حێ", "خ": "خێ", "د": "داڵ", "ر": "ڕێ",
           "ڕ": "ڕێی گەورە", "ز": "زێ", "ژ": "ژێ", "س": "سین", "ش": "شین", "ص": "ساد", "ض": "زاد", "ط": "تا", "ظ": "زا", "ذ": "زاڵ", "ع": "عەین", "غ": "غەین", "ف": "فێ",
           "ڤ": "ڤێ", "ق": "قاف", "ک": "کاف", "ك": "کاف", "گ": "گاف", "ل": "لام", "ڵ": "لامی گەورە", "م": "میم", "ن": "نوون", "ه": "هێ", "و": "واو", "ۆ": "ئۆ",
           "ی": "یێ", "ي": "یێ", "ێ": "ئێ", "ە": "ئە"}

VOWELS = "aeêouûiî"
SOUND = {"ʔ": "ʔ", "b": "b", "p": "p", "t": "t", "c": "dʒ", "ç": "tʃ", "ḧ": "ħ", "x": "x", "d": "d", "r": "r", "ř": "rr", "z": "z", "j": "ʒ", "s": "s", "ş": "ʃ",
         "ƹ": "ʕ", "ẍ": "ɣ", "f": "f", "v": "v", "q": "q", "k": "k", "g": "ɡ", "l": "l", "ł": "ɫ", "m": "m", "n": "n", "w": "w", "u": "ʊ", "û": "uː", "o": "o",
         "h": "h", "y": "j", "a": "ɑː", "e": "a", "ê": "e", "i": "ɪ", "î": "iː"}
PLACE = {"ʔ": "pʲ", "dʒ": "ɡʲ", "tʃ": "tɕ", "ħ": "ɕ", "rr": "rʲ", "ʒ": "ʐ", "ʃ": "ʂ", "ʕ": "dʲ", "ɣ": "zʲ", "q": "kʲ", "ɫ": "lʲ", "w": "vʲ", "h": "xʲ", "ŋ": "nʲ",
         "ɑː": "a", "a": "ɐ", "iː": "i", "uː": "u", "ɪ": "ɨ", "ʊ": "ə"}
_VOWEL_SOUNDS = {SOUND[v] for v in VOWELS}
_UNSTRESSED = {"we", "le", "be", "ke", "bo", "û", "u"}
_LETTERS = str.maketrans({"ة": "ە", "ؤ": "ۆ", "ٱ": "ا", "ہ": "ه", "ۋ": "ڤ", "ڭ": "نگ"})  # of other keyboards
_TOKEN = re.compile(r"[^\W\d_]+|[,.?!;:\"()…—]")
_OPEN = re.compile("[^اەۆێ](?=[^اەۆێ])")  # two letters that a short i may stand between
_EITHER = re.compile("[وی]")  # a vowel or a consonant
_VOWEL_PAIR = re.compile("([اەۆێ])(?=[اەۆێ])")
_SAID = re.compile("[a-zêîûçşřłḧẍƹʔ]")


def frontend_fingerprint():
    return "sorani-tiny-voca/1"


def expand(on):
    """Settings > Reading text > Abbreviations: in full, or as written."""
    _words.full = on


@functools.lru_cache(maxsize=4096)
def _latin(word):
    """A word in AsoSoft's Latin letters. The converter tries every place for the unwritten short i and every reading of و and ی, so that
    its time doubles with each of them: what is no word (a long row of letters) goes through it in halves."""
    if len(word) > 5 and len(_OPEN.findall(word)) + len(_EITHER.findall(word)) > 14:
        half = len(word) // 2
        return _latin(word[:half]) + _latin(word[half:])
    if len(asosoft_g2p.history) > 4096:
        asosoft_g2p.history.clear()
    said = asosoft_g2p.word_G2P(word, True)
    if not _SAID.search(said):  # it has no answer to two vowels in a row, a typing mistake
        said = asosoft_g2p.word_G2P(_VOWEL_PAIR.sub(r"\1ئ", word), True)
    if not _SAID.search(said) and len(word) > 1:
        return "".join(map(_latin, word))
    said = re.sub(rf"uw(?=[ˈ.]?(?:[^{VOWELS}wy.ˈ]|$))", "û", said)  # بوون: bûn, not buwn
    return said.replace("ˈ", "").replace(".", "")


def _pieces(text, latin, unstressed):
    out, words = [], []
    for token in _TOKEN.findall(asosoft_g2p.G2P_normalize(text.translate(_LETTERS))):
        if not token[0].isalpha():
            if words:
                out.append((False, words))
                words = []
            out.append((True, token))
        elif token == "و" and words and words[-1]:  # "and" leans on the word before it
            words[-1].append(("w" if words[-1][-1][0] in _VOWEL_SOUNDS else "ʊ", 0))
        else:
            said = latin(token)
            sounds = [SOUND[c] for c in said if c in SOUND]
            sounds = ["ŋ" if a == "n" and b in ("k", "ɡ") else a for a, b in zip(sounds, sounds[1:] + [""])]
            last = max([i for i, s in enumerate(sounds) if s in _VOWEL_SOUNDS], default=-1)
            words.append([(s, int(i == last and said not in unstressed)) for i, s in enumerate(sounds)])
    if words:
        out.append((False, words))
    return [(mark, value if mark else [[(PLACE.get(s, s), level) for s, level in word] for word in value]) for mark, value in out]


def phonemize(text, words=_words, clean=str, latin=_latin, unstressed=_UNSTRESSED):
    """Also for ../ku, with its own numbers and sounds."""
    text = words("".join(map(kurdish.plain_latin, clean(text))))
    text = re.sub("[A-Za-z]+(?:['’][A-Za-z]+)?", lambda m: f" {kurdish.english(m.group())} ", text)
    phones = tokenize(_pieces(text, latin, unstressed))
    return SimpleNamespace(ids=list(phones.ids), stress=list(phones.stress))
