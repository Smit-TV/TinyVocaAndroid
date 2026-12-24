"""Belarusian text as the inputs of archivartaunik's voices (SmallBE TTS). Numbers, stress marks and sounds come from the front end
published with SmallBE_TTS_Advanced (BelVoice and BelG2P, LGPL-3.0; be_ipa_map.py, MIT):

1. numbers and signs in words (src/number-words.js, data/normalization.json);
2. the stress of each word: the only о or ё, the dictionary, the common homographs (stresses_stat.json), else the model StressML
   (src/stress-pipeline.js, src/stress-ml.js);
3. BelG2P, which is JavaScript (assets/js/be, run by tvf/js.py), gives the sounds. It asks a dictionary of 1.9 million words where
   their prefixes end; here the entries of the words of the text are sent along with it;
4. the sounds as the model's symbols (be_ipa_map.py).

1, 2 and 4 are written here in Python after those files. The dictionaries (as .tvd files, tvf/lexicon.py; scripts/make_be.py) and
StressML come with the voices, in the package be-g2p."""
import json
import re
import unicodedata
from collections import OrderedDict
from pathlib import Path
from types import SimpleNamespace

from tvf import js, lexicon

HELPER = "be-g2p"
ACCEPTED = ("6a42a9cab48e93f51470c0a3b2745413f2e357b2141fe7e6579468856b4e5256",  # tiny-voca-be-multi7
            "f658f08b9166cce58a9d3fd66c5b2b0ebf8c2ccb95e33e0029c11aabed3bbb2f")  # SmallBE_TTS_Advanced

# ---- the model's symbols (be_ipa_map.py)

_SINGLE = "p pʲ b bʲ t tʲ d dʲ k kʲ ɡ ɡʲ f fʲ v vʲ s sʲ z zʲ ʂ ʐ x xʲ ɣ ɣʲ t͡s t͡sʲ d͡z d͡zʲ t͡ʂ d͡ʐ m mʲ ɱ n nʲ ɫ lʲ r j w β βʲ".split()
_LONG = [c + "ː" for c in "p pʲ b bʲ t tʲ d dʲ k kʲ ɡ f fʲ v vʲ s sʲ z zʲ ʂ ʐ x ɣ t͡s t͡sʲ d͡z d͡zʲ t͡ʂ d͡ʐ m mʲ n nʲ ɫ lʲ r".split()]
_VOWEL_SOUNDS = tuple("aɐɛiɔuɨəɪ")
_MARKS = (",", ".", "?", "!", ";", ":", '"', "'", "(", ")", "—", "…")
SYMBOLS = ("<pad>", "<bos>", "<eos>", "<sp>", "<unk>", *_MARKS, *_SINGLE, *_LONG, *_VOWEL_SOUNDS)
_IDS = {symbol: i for i, symbol in enumerate(SYMBOLS)}
_FIRST_SOUND = _IDS["p"]
# BelG2P's signs that differ from the model's
_SOUNDS = {**{c: c for c in (*_SINGLE, *_VOWEL_SOUNDS)},
           "ʋ": "v", "ʋʲ": "vʲ", "β\u031e": "β", "β\u031eʲ": "βʲ", "u\u032f": "w", "t\u032a": "t", "t\u032aʲ": "tʲ", "d\u032a": "d", "d\u032aʲ": "dʲ",
           "s\u032a": "s", "s\u0331ʲ": "sʲ", "z\u032a": "z", "z\u0331ʲ": "zʲ", "n\u032a": "n", "t͡s\u032a": "t͡s", "t͡\u035fsʲ": "t͡sʲ",
           "d͡z\u032a": "d͡z", "d͡\u035fzʲ": "d͡zʲ", "ʃ": "ʂ", "ʒ": "ʐ", "t͡ʃ": "t͡ʂ", "d͡ʒ": "d͡ʐ", "g": "ɡ", "gʲ": "ɡʲ", "ɦ": "ɣ", "ɦʲ": "ɣʲ"}
_SOUNDS = {unicodedata.normalize("NFC", sign): symbol for sign, symbol in _SOUNDS.items()}
_SOUNDS.update({sign + "ː": symbol + "ː" if symbol + "ː" in _IDS else symbol for sign, symbol in list(_SOUNDS.items())})
_UNIT = re.compile("|".join(map(re.escape, sorted(_SOUNDS, key=len, reverse=True))) + "|.", re.DOTALL)
_QUOTES = str.maketrans("‘’‚‛`´“”„‟«»–―[{]}", "''''''" + '""""""' + "——(())")


class NothingToPronounce(ValueError):
    pass


def frontend_fingerprint():
    return ACCEPTED[0]


def _tokens(ipa):
    ipa = unicodedata.normalize("NFC", ipa).translate(_QUOTES)
    ipa = re.sub(r"-{2,}|\s-\s", "—", re.sub(r"\.{3,}", "…", ipa)).replace("-", " ")
    ids, stress, stressed, space = [_IDS["<bos>"]], [0], 0, False
    for unit in _UNIT.findall(ipa):
        if unit in "ˈˌ":
            stressed = stressed or "ˈˌ".index(unit) + 1
        elif unit.isspace():
            space = True
        elif unit in _MARKS:
            space, stressed = False, 0
            if ids[-1] != _IDS[unit]:
                ids.append(_IDS[unit])
                stress.append(0)
        elif unit in _SOUNDS:  # anything else has no sound
            if space and ids[-1] >= _FIRST_SOUND:
                ids.append(_IDS["<sp>"])
                stress.append(0)
            space = False
            ids.append(_IDS[_SOUNDS[unit]])
            vowel = _SOUNDS[unit] in _VOWEL_SOUNDS
            stress.append(stressed if vowel else 0)
            if vowel:
                stressed = 0
    ids.append(_IDS["<eos>"])
    stress.append(0)
    return ids, stress


# ---- numbers and signs in words (number-words.js, normalization.json)

_UNITS = "нуль адзін два тры чатыры пяць шэсць сем восем дзевяць".split()
_TEENS = "дзесяць адзінаццаць дванаццаць трынаццаць чатырнаццаць пятнаццаць шаснаццаць сямнаццаць васямнаццаць дзевятнаццаць".split()
_TENS = "- - дваццаць трыццаць сорак пяцьдзясят шэсцьдзясят семдзесят восемдзесят дзевяноста".split()
_HUNDREDS = "- сто дзвесце трыста чатырыста пяцьсот шэсцьсот семсот восемсот дзевяцьсот".split()
_SCALES = ((), ("тысяча", "тысячы", "тысяч"), ("мільён", "мільёны", "мільёнаў"), ("мільярд", "мільярды", "мільярдаў"),
           ("трыльён", "трыльёны", "трыльёнаў"), ("квадрыльён", "квадрыльёны", "квадрыльёнаў"))
_SIGNS = {"@": " слімак ", "%": " працэнт ", "+": " плюс ", "=": " роўна ", "€": " еўра ", "$": " долар ", "#": " рашотка ", "&": " амперсанд ",
          "<": " менш ", ">": " больш ", "И": "і", "и": "і", "Щ": "шч", "щ": "шч",
          # letters of other Cyrillic alphabets: the nearest Belarusian ones
          "ъ": "ʼ", "Ъ": "ʼ", "ї": "і", "Ї": "І", "є": "е", "Є": "Е", "ә": "э", "ғ": "г", "қ": "к", "ң": "н", "ө": "о", "ұ": "у", "ү": "у", "һ": "х"}
_LATIN = dict(zip("abcdefghijklmnopqrstuvwxyz", "эй|бі|сі|дзі|і|эф|джы|эйч|ай|джэй|кей|эл|эм|эн|оў|пі|кʼю|ар|эс|ці|ю|ві|даблʼю|экс|уай|зэд".split("|")))
_SIGNS.update({c: f" {name} " for letter, name in _LATIN.items() for c in (letter, letter.upper())})
_SIGNS = str.maketrans(_SIGNS)
_GROUPED = re.compile(r"[0-9]{1,3}(?:[ \u00a0\u202f][0-9]{3}(?![0-9]))+")
_NUMBER = re.compile(r"((?<![\w\-−])[-−](?=[0-9]))?([0-9]+)(?:([.,])([0-9]+)(?![.,]?[0-9]))?")


def cardinal(digits):
    if len(digits) > 18 or len(digits) > 1 and digits[0] == "0":
        return " ".join(_UNITS[int(d)] for d in digits)
    if digits == "0":
        return _UNITS[0]
    words = []
    for scale in range((len(digits) - 1) // 3, -1, -1):
        value = int(digits[max(0, len(digits) - 3 * scale - 3):len(digits) - 3 * scale])
        if not value:
            continue
        rest = value % 100
        if value >= 100:
            words.append(_HUNDREDS[value // 100])
        if 10 <= rest < 20:
            words.append(_TEENS[rest - 10])
        else:
            if rest >= 20:
                words.append(_TENS[rest // 10])
            if rest % 10:
                words.append({1: "адна", 2: "дзве"}.get(rest % 10, _UNITS[rest % 10]) if scale == 1 else _UNITS[rest % 10])
        if scale:
            words.append(_SCALES[scale][2 if 11 <= rest <= 14 else 0 if rest % 10 == 1 else 1 if 2 <= rest % 10 <= 4 else 2])
    return " ".join(words)


def _number(match):
    minus, whole, point, fraction = match.groups()
    said = (" мінус " if minus else " ") + cardinal(whole)
    if fraction:
        said += {".": " кропка ", ",": " коска "}[point] + cardinal(fraction)
    return said + " "


# "г. Мінск", "5 кг": the author's front end reads these as they are written, a click or a word without a vowel
_SHORT = {"вул": "вуліца", "праспр": "праспект", "просп": "праспект", "пр-т": "праспект", "зав": "завулак", "пл": "плошча", "кв": "кватэра", "корп": "корпус",
          "вобл": "вобласць", "обл": "вобласць", "тэл": "тэлефон", "стар": "старонка", "інш": "іншае", "гл": "глядзі", "напр": "напрыклад", "руб": "рублёў"}
_SHORT = [(re.compile(rf"(?<![\w-]){short}\.(?=\s|$|\d)", re.IGNORECASE), full) for short, full in _SHORT.items()] + [
    (re.compile(r"(?<=\d)\s?гг?\.(?!\w)"), " года"), (re.compile(r"(?<![\w-])г\.(?=\s?[А-ЯЁІЎ])"), "горад"), (re.compile(r"(?<![\w-])д\.(?=\s?\d)"), "дом"),
    (re.compile(r"(?<![\w-])і г\.\s?д\."), "і гэтак далей"), (re.compile(r"(?<![\w-])г\.\s?зн\."), "гэта значыць")]
_MEASURES = {"кг": ("кілаграм", "кілаграмы", "кілаграмаў"), "г": ("грам", "грамы", "грамаў"), "мг": ("міліграм", "міліграмы", "міліграмаў"),
             "км": ("кіламетр", "кіламетры", "кіламетраў"), "м": ("метр", "метры", "метраў"), "см": ("сантыметр", "сантыметры", "сантыметраў"),
             "мм": ("міліметр", "міліметры", "міліметраў"), "л": ("літр", "літры", "літраў"), "мл": ("мілілітр", "мілілітры", "мілілітраў"),
             "гадз": ("гадзіна", "гадзіны", "гадзін"), "хв": ("хвіліна", "хвіліны", "хвілін"), "с": ("секунда", "секунды", "секунд"),
             "млн": ("мільён", "мільёны", "мільёнаў"), "млрд": ("мільярд", "мільярды", "мільярдаў"), "тыс": ("тысяча", "тысячы", "тысяч"),
             "%": ("працэнт", "працэнты", "працэнтаў")}
_MEASURE = re.compile(r"(\d+(?:[.,]\d+)?)\s?(?:(км/г)|(" + "|".join(sorted(_MEASURES, key=len, reverse=True)) + r"))(?!\w)\.?(?=\s*(\S?))")
_SOUND = re.compile(r"(.)\1\1|^(?:[гхм]+м+|б+р+|т?с+|п?с+т|ш+|т?ш+|ц+)$", re.IGNORECASE)
_BARE = re.compile(r"(?<![\w\u0301ʼ’'-])[бвгґджзйклмнпрстўфхцчшь]{2,}(?![\w\u0301ʼ’'-])", re.IGNORECASE)


def _form(number):
    """Which of (one, two to four, many) goes with a number."""
    if not number.isdigit():
        return 2
    return 2 if 11 <= int(number[-2:]) <= 14 else 0 if number[-1] == "1" else 1 if number[-1] in "234" else 2


def _measure(match):
    number, speed, unit, following = match.groups()
    said = _MEASURES["км"][_form(number)] + " у гадзіну" if speed else _MEASURES[unit][_form(number)]
    ends = match.group().endswith(".") and (not following or following.isupper())  # that stop also ends the sentence
    return f"{number} {said}" + ("." if ends else "")


def _spelled(match):
    """A word without a vowel ("СССР") as the names of its letters; a sound ("хм") as it is."""
    word = match.group()
    return word if _SOUND.search(word) and word.lower() != "ссср" else " ".join(LETTERS[c] for c in word.lower())


def in_full(text):
    """`text` with its abbreviations written out. api.py asks for it before it looks for the ends of sentences."""
    for short, full in _SHORT:
        text = short.sub(full, text)
    return _MEASURE.sub(_measure, text)


# abbreviations that have a vowel and are said letter by letter all the same: universities, "higher school"
_LETTER_BY_LETTER = re.compile(r"\b(?:БДУ|БНТУ|БДТУ|БДЭУ|БДМУ|БДПУ|ГДУ|ВДУ|МДУ|ПДУ|ВНУ)\b")


def _words(text):
    text = in_full(text)
    text = re.sub(r"(?<![\w-])ЗША(?![\w-])", "зэ ша а", text)
    text = _LETTER_BY_LETTER.sub(lambda m: " ".join(LETTERS[c] for c in m.group().lower()), text)
    text = _BARE.sub(_spelled, text)
    text = _GROUPED.sub(lambda m: re.sub(r"\D", "", m.group()), text)
    text = re.sub(r"(?<=\d):(?=\d)", " ", text)
    return _NUMBER.sub(_number, text).translate(_SIGNS)


# ---- stress (frontend.js, stress-pipeline.js, stress-ml.js)

_ACCENT, _APOSTROPHE = "\u0301", "\u02bc"
_WORD = re.compile("[ёйцукенгшўзхфывапролджэячсмітьбю\\-ʼ\u0301]+", re.IGNORECASE)
_VOWEL = re.compile("[аеёіоуыэюя]", re.IGNORECASE)
_LETTERS_OF_MODEL = {c: i for i, c in enumerate("ʼабвгдежзйклмнопрстуфхцчшыьэюяёіў", 2)}
_LONGEST = 48
_STAT = json.loads((Path(__file__).parent / "stresses_stat.json").read_text(encoding="utf-8"))
_STAT["вітаю"] = "віта́ю"  # src/model-stress.js
_stress = _grammar = _model = None
_guessed: OrderedDict = OrderedDict()


def prepare(voices):
    """The dictionaries and StressML, from their package."""
    global _stress, _grammar, _model
    from onnxruntime import InferenceSession
    folder = Path(voices) / HELPER
    _stress, _grammar = lexicon.Dictionary(folder / "stress.tvd"), lexicon.Dictionary(folder / "grammar.tvd")
    _model = InferenceSession(str(folder / "stress-ml.onnx"), providers=["CPUExecutionProvider"])


def _accented(word, position):
    return word[:position + 1] + _ACCENT + word[position + 1:]


def _known(word):
    """`word` with the stress the dictionaries give it, else None."""
    place = _stress.get(word) or _stress.get(word.lower())
    if place is not None:
        vowels = [m.start() for m in _VOWEL.finditer(word)]
        return _accented(word, vowels[int(place)]) if int(place) < len(vowels) else word
    said = _STAT.get(word.lower())
    if said is None or said.replace(_ACCENT, "") != word.lower():
        return None
    return _accented(word, said.index(_ACCENT) - 1) if _ACCENT in said else word


def _guess(word):
    """The place of the stressed vowel, from StressML."""
    key = word.lower()
    place = _guessed.get(key)
    if place is None:
        import numpy as np
        end = key[-_LONGEST:]
        pad = _LONGEST - len(end)
        vowels = np.array([[False] * pad + [bool(_VOWEL.match(c)) for c in end]])
        if not vowels.any():
            return None
        ids = np.array([[0] * pad + [_LETTERS_OF_MODEL.get(c, 1) for c in end]], dtype=np.int64)
        padding = np.array([[True] * pad + [False] * len(end)])
        logits = np.asarray(_model.run(["logits"], {"ids": ids, "pad_mask": padding, "vowel_mask": vowels})[0]).reshape(-1)
        place = int(np.where(vowels[0], logits, -np.inf).argmax()) - pad + len(key) - len(end)
        _guessed[key] = place
        if len(_guessed) > 2000:
            _guessed.popitem(last=False)
    return place


def _with_stress(match):
    word = match.group()
    if _ACCENT in word:
        return word
    only = [m.start() for m in re.finditer("[оё]", word, re.IGNORECASE)]
    if len(only) == 1:
        return _accented(word, only[0])
    known = _known(word)
    if known is not None:
        return known
    if len(_VOWEL.findall(word)) < 2:
        return word
    parts = []
    for part in word.split("-"):
        vowels = [m.start() for m in _VOWEL.finditer(part)]
        if _known(part) is None and vowels:  # a part the dictionary knows is left as it is, as in stress-ml.js
            place = vowels[0] if len(vowels) == 1 else _guess(part)
            part = part if place is None else _accented(part, place)
        parts.append(part)
    return "-".join(parts)


# ---- all of it

_BETWEEN = "(?<=[а-яёўіґ\u0301])['’‘ʼ](?=[а-яёўіґ])"
_ASKED = re.compile("[ёйцукенгшўзхфывапролджэячсмітьбюґ|\\-ʼ\u0301]+", re.IGNORECASE)


def _entries(text):
    """What BelG2P's dictionary says about the words of `text`: table -> word -> entry."""
    tables = {"prystauki": {}, "zmienyFanietyki": {}, "fanietyka": {}, "ka": {}}
    for word in set(_ASKED.findall(text)):
        for form in {word, *word.split("-")}:
            entry = _grammar.get(form)
            if entry is not None:
                prefix, change, sounds, ka = entry.split("\t")
                for table, value in (("prystauki", prefix), ("zmienyFanietyki", change), ("fanietyka", sounds)):
                    if value != "-":  # "=": it has an entry, which is empty (scripts/make_be.py)
                        tables[table][form] = value if value != "=" else ""
                if ka == "1":
                    tables["ka"][form] = ""
    return tables


def prepared(text):
    """`text` in words, with stress marks: what BelG2P reads."""
    text = _words(text).replace("´", _ACCENT)
    text = re.sub(_BETWEEN, _APOSTROPHE, text, flags=re.IGNORECASE).replace("'", '"')
    return _WORD.sub(_with_stress, text)


def phonemize(text):
    # a Latin word alone is left to the app, which writes it in Cyrillic by its sound; in a sentence its letters are named
    if len(text.strip(" .")) > 1 and re.fullmatch(r"(?=.*[aeiouy])[a-z.]+", text.strip(), re.IGNORECASE):
        raise NothingToPronounce(text)
    text = prepared(text)
    ipa = json.loads(js.run("be", json.dumps({"text": text, "grammar": _entries(text)}, ensure_ascii=False)))["ipa"]
    ids, stress = _tokens(ipa)
    if not any(i >= _FIRST_SOUND for i in ids):
        raise NothingToPronounce(text)
    return SimpleNamespace(ids=ids, stress=stress)


LETTERS = dict(zip("абвгґдеёжзійклмнопрстуўфхцчшыьэюя",
                   "а|бэ|вэ|гэ|ґэ|дэ|е|ё|жэ|зэ|і|і нескладо́вае|ка|эл|эм|эн|о|пэ|эр|эс|тэ|у|у нескладо́вае|эф|ха|цэ|чэ|ша|ы|мя́ккі знак|э|ю|я".split("|")))
LETTERS.update({"ʼ": "апостраф", "’": "апостраф", "'": "апостраф"})
