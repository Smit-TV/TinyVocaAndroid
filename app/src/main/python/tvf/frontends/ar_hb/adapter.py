"""Tiny Voca Fast for Android: what api.py needs of the Arabic voice learned from the Arabic Speech Corpus, whose published file
(arabic_text.py there, text.py here) is next to this one. It reads words that have all their vowel marks: these, and numbers, dates, signs
and Latin letters in words, come from the front end of another voice (../ar_ab)."""
import re
from types import SimpleNamespace

from tvf import arabic, frontends

from . import text as rules
from .text import NothingToPronounce, SYMBOLS, frontend_fingerprint  # noqa: F401

_other = frontends.load("ar_ab")
prepare, in_full = _other.prepare, _other.in_full
_AS = str.maketrans({"ٱ": "ا", "ک": "ك", "ی": "ي", "ھ": "ه", "ہ": "ه", "ە": "ه", "پ": "ب", "چ": "ش", "ژ": "ز", "ڤ": "ف", "گ": "ك", "ـ": None})
_WORD = re.compile("[ء-غف-ي][ء-غف-ي\u064b-\u0652\u0670]*")


def _read(said):
    ids, stress = [1], [0]
    for part in re.findall(f"{_WORD.pattern}|[{re.escape(''.join(rules.PUNCTUATION))}]", said.translate(_AS)):
        if part in rules.PUNCTUATION:
            if ids[-1] != rules.SYMBOL_TO_ID[part]:
                ids.append(rules.SYMBOL_TO_ID[part])
                stress.append(0)
            continue
        phones, _ = rules.word_to_phones(part)
        if phones and ids[-1] in rules.PHONE_IDS:
            ids.append(rules.SYMBOL_TO_ID[rules.SP])
            stress.append(0)
        ids += [rules.SYMBOL_TO_ID[p] for p, _ in phones]
        stress += [level for _, level in phones]
    if not any(i in rules.PHONE_IDS for i in ids):
        raise NothingToPronounce(said)
    return SimpleNamespace(ids=ids + [2], stress=stress + [0])


def phonemize(sentence):
    return _read(_other.rules.normalize_text(_other.with_marks(sentence)))


def spell(character):
    name = arabic.NAMES.get(character)
    return _read(name + ".") if name else None
