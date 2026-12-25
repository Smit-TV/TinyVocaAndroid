"""Russian for the voices of voca-ru (SuhEugene/voca-ru): the sounds of eSpeak NG, with the stress that the app's Russian front end finds.

The model learned from texts whose stress was marked before eSpeak read them. eSpeak finds no word with such a mark in its dictionary, so
here it reads the words without marks, and where it would stress another vowel, the stress is moved. Compared with the 53,710 readings
published with the model, 94 of 100 words are the same (most of the others have an "е" where "ё" is meant)."""
import functools
import re

from .frontends import espeakcli

SPECIALS = ("<pad>", "<bos>", "<eos>", "<sp>", "<unk>")
MARKS = (",", ".", "?", "!", ";", ":", '"', "'", "(", ")", "—", "…", "«", "»", "-", "–", "№", "%", "/", "[", "]", "{", "}")
SOUNDS = tuple("b bʲ v vʲ ɡ ɡʲ d dʲ ʒ z ʑ j k kʲ ɭ ɭʲ m mʲ n nʲ p pʲ r rʲ s sʲ t tʲ ts tʃʲ f fʲ x ʃ ɕ dʒ ʌ a ɑ ɪ i ɛ e ə o u y ɵ".split())
SYMBOLS = SPECIALS + MARKS + SOUNDS
_ID = {s: i for i, s in enumerate(SYMBOLS)}
_FIRST = _ID["b"]
_VOWELS = frozenset("ʌ a ɑ ɪ i ɛ e ə o u y ɵ".split())
_LETTERS = "аеёиоуыэюя"
#: a stressed vowel is a full one
_FULL = {("о", "ʌ"): "o", ("а", "ʌ"): "ɑ", ("а", "a"): "ɑ", ("я", "ʌ"): "a", ("е", "i"): "e", ("е", "ɪ"): "e", ("о", "ə"): "o", ("а", "ə"): "ɑ"}
_NEAREST = {"g": "ɡ", "l": "ɭ", "lʲ": "ɭʲ", "ɫ": "ɭ", "tʃ": "tʃʲ", "ʃʲ": "ɕ", "ɕː": "ɕ", "h": "x", "æ": "a", "ɔ": "o", "ʊ": "u", "ɨ": "y", "w": "v", "ʔ": "", "ɹ": "r", "ŋ": "n",
            "θ": "s", "ð": "z", "ɐ": "ʌ", "xʲ": "x", "tsʲ": "ts", "ʒʲ": "ʒ", "ʑʑ": "ʑ"}
_TOKEN = re.compile(r"[,.?!;:\"()—…]|[^\s,.?!;:\"()—…]+")


def _sound(unit):
    """The symbols of one sound of eSpeak's."""
    unit = re.sub('[ː:^"̪]', "", unit)
    unit = _NEAREST.get(unit, unit)
    if unit in _ID or not unit:
        return [unit] if unit else []
    if unit[0] == "j":  # "ja" is two here
        return ["j", *_sound(unit[1:])]
    if len(unit) == 1:
        return []
    return [s for c in re.findall(".ʲ?", unit) for s in ([c] if c in _ID else _sound(c) if c != unit else [])]


def _parse(spoken):
    sounds, level = [], 0
    for unit in spoken.split("_"):
        level = 1 if "ˈ" in unit else level
        for s in _sound(unit.replace("ˈ", "").replace("ˌ", "")):
            if s in _VOWELS:
                sounds.append([s, level])
                level = 0
            elif sounds and (sounds[-1][0], s) in (("t", "s"), ("t", "ʃ"), ("d", "ʒ")):  # "ts" and "dʒ" across a seam are one sound
                sounds[-1][0] = {"s": "ts", "ʃ": "tʃʲ", "ʒ": "dʒ"}[s]
            else:
                sounds.append([s, 0])
    return sounds


@functools.lru_cache(maxsize=4096)
def _phrase(words):
    """The words together, as they change each other ("в" before "доме"); one by one where eSpeak joins or splits them."""
    # an underscore stands between sounds, twice after some of them; spaces between words
    spoken = [w for w in re.sub("_{2,}", "_", espeakcli.ipa(" ".join(words), "ru")).split() if w.strip("_ˈˌ")]
    if len(spoken) != len(words):
        if len(words) == 1:
            return (_parse("_".join(spoken)),)
        return tuple(_phrase((w,))[0] for w in words)
    return tuple(map(_parse, spoken))


def _stressed(word):
    """(the word as it is written, which of its vowels is stressed or None)."""
    plain, place, vowels = "", None, 0
    for c in word:
        if c == "+":
            place = vowels
            continue
        if c.lower() in _LETTERS:
            if c in "ёЁ" and "+" not in word:
                place = vowels
            vowels += 1
        plain += c
    return plain, place


def _with_stress(sounds, word, place):
    vowels = [i for i, (s, _) in enumerate(sounds) if s in _VOWELS]
    written = [c for c in word.lower() if c in _LETTERS]
    sounds = [list(s) for s in sounds]
    if place is None or len(vowels) != len(written) or place >= len(vowels) or sounds[vowels[place]][1]:
        return sounds
    for n, i in enumerate(vowels):
        sounds[i][1] = int(n == place)
    s = sounds[vowels[place]]
    s[0] = _FULL.get((written[place], s[0]), s[0])
    return sounds


def phonemize(accented):
    """(ids, stress) of a normalized sentence with "+" before its stressed vowels."""
    ids, stress, words = [1], [0], []

    def said():
        if not words:
            return
        plain = [_stressed(w) for w in words]
        for (word, place), sounds in zip(plain, _phrase(tuple(w for w, _ in plain))):
            sounds = _with_stress(sounds, word, place)
            if sounds and ids[-1] >= _FIRST:
                ids.append(3)
                stress.append(0)
            ids.extend(_ID[s] for s, _ in sounds)
            stress.extend(level for _, level in sounds)
        words.clear()

    for token in _TOKEN.findall(re.sub(r"\s[-–]\s", " — ", accented.replace("«", '"').replace("»", '"'))):
        if token in _ID:
            said()
            if ids[-1] != _ID[token]:
                ids.append(_ID[token])
                stress.append(0)
        elif any(c.isalpha() for c in token):
            words.append(token)
    said()
    if not any(i >= _FIRST for i in ids):
        raise ValueError("nothing to pronounce")
    return [*ids, 2], [*stress, 0]
