"""Russian for the voices of small_tts, written for this app: its model has hard and soft consonants, and full and weak vowels. The stress
comes from the app's Russian front end, as a "+" before the vowel."""
import re

from .frontends.small import MARKS, SYMBOLS, inputs  # noqa: F401

_HARD = dict(zip("бвгджзйклмнпрстфхцчшщ", "b v ɡ d ʐ z j k l m n p r s t f x ts tɕ ʂ ɕ".split()))
_SOFT = {"l": "ʎ", "n": "ɲ", **{c: c + "ʲ" for c in "b v ɡ d z k m p r s t f x".split()}}
_VOICELESS = {"b": "p", "v": "f", "ɡ": "k", "d": "t", "ʐ": "ʂ", "z": "s"}
_VOICELESS.update({_SOFT[a]: _SOFT[b] for a, b in list(_VOICELESS.items()) if a in _SOFT})
_VOICED = {b: a for a, b in _VOICELESS.items()}
_DEAF = {*_VOICED, "x", "xʲ", "ts", "tɕ", "ɕ"}
_FULL = dict(zip("аоуэыиеёюя", "a o u e ɨ i e o u a".split()))
#: written one way and said another
_SAID = [(re.compile(pattern), sounds) for pattern, sounds in (
    ("^(ни)?что(?=$|б)", r"\1што"), ("^конечн", "конешн"), ("^скучн", "скушн"), ("^нарочн", "нарошн"), (r"гк(?=[аеиоя])", "хк"), ("^бог$", "бох"),
    ("^сегодня", "севодня"), ("вств", "ств"), ("лнц", "нц"), ("рдц", "рц"), ("^пожалуйста", "пожалуста"), ("^сч", "щ"), ("жч", "щ"), ("зч|сч(?=[её]т)", "щ"),
    ("стн", "сн"), ("здн", "зн"), ("ть?ся$", "ца"))]
_WITH_G = frozenset("ого лого много намного немного дорого недорого строго нестрого убого полого".split())


def _said(word):
    """The word as it is said, with as many vowels as it is written with."""
    if len(word) > 2 and word not in _WITH_G:
        word = re.sub("(?<=[ое])го$", "во", word)
    for pattern, sounds in _SAID:
        word = pattern.sub(sounds, word, count=1)
    return word


def word_sounds(word):
    """[(sound, stressed)] of a word in small letters with "+" before its stressed vowel."""
    said = _said(word.replace("+", ""))
    vowels = [i for i, c in enumerate(said) if c in _FULL]
    nth = sum(c in _FULL for c in word.partition("+")[0]) if "+" in word else len(vowels)
    place = vowels[nth] if nth < len(vowels) else said.find("ё") if "ё" in said else vowels[0] if len(vowels) == 1 else None
    out = []
    for i, c in enumerate(said):
        before, after = said[i - 1:i], said[i + 1:i + 2]
        if c in _HARD:
            sound = _HARD[c]
            out.append((_SOFT.get(sound, sound) if after and after in "еёюяиь" else sound, 0))
        elif c in _FULL:
            opens = not before or before in _FULL or before in "ьъ"
            if opens and (c in "еёюя" or c == "и" and before == "ь"):
                out.append(("j", 0))
            soft = c in "еёюяи" and before not in ("ж", "ш", "ц") or before and before in "чщй"
            sound = "ɨ" if c == "и" and before and before in "жшц" else _FULL[c]
            if i != place:
                if c in "ао" and not soft:
                    sound = "ɐ" if i == 0 or place in vowels[vowels.index(i) + 1:][:1] else "ə"
                elif c in "еэяа":
                    sound = "ɨ" if c in "еэ" and before and before in "жшц" else "ə" if c == "я" and i == len(said) - 1 else "ɪ"
            out.append((sound, int(i == place)))
    for i in range(len(out) - 1, -1, -1):  # voice, from the end
        sound, following = out[i][0], out[i + 1][0] if i + 1 < len(out) else None
        if sound in _VOICELESS and (following is None or following in _DEAF):
            out[i] = _VOICELESS[sound], 0
        elif sound in _VOICED and following in _VOICELESS and following not in ("v", "vʲ"):
            out[i] = _VOICED[sound], 0
    return out


def phonemize(accented):
    """(ids, stress) of a normalized sentence with "+" before its stressed vowels."""
    text = re.sub(r"\s[-–]\s", " — ", accented.lower().replace("«", '"').replace("»", '"'))
    parts = [part if part in MARKS else word_sounds(part) for part in re.findall("[" + re.escape("".join(MARKS)) + "]|[а-яё+]+", text)]
    phones = inputs(parts)
    if phones is None:
        raise ValueError("nothing to pronounce")
    return phones.ids, phones.stress
