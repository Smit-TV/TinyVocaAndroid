"""Kazakh text front end: the phones the Kazakh tiny-voca voices were trained with (do not change word_phones
without retraining them). Uses tiny_voca_ru only for its symbols and token layout.

Kazakh is written with the 61-symbol Russian inventory so that a Russian tiny-voca model can be fine-tuned
without changing its embedding table:
  * vowel harmony is carried by consonant softness, as Russian palatalization does: a consonant before a
    front vowel is soft (бір -> bʲ i r, күн -> kʲ u nʲ), one before a back vowel is hard (бұл -> b u l);
  * the Kazakh-only sounds take symbols that Kazakh does not otherwise need:
      ә -> ɐ (æ),  ө -> ə (ø),  ң -> ɕ (ŋ),  ғ -> ɡ (ʁ, always hard),  қ -> k (q, always hard);
      к, г -> soft kʲ, ɡʲ in front words; ү and ұ are both u, told apart by the soft or hard consonants;
  * stress falls on the last vowel of a word (the regular Kazakh pattern).
"""

from __future__ import annotations

import re

from tiny_voca_ru.frontend.tokenize import tokenize
from tiny_voca_ru.frontend.symbols import PUNCTUATION, SYMBOLS

BACK = set("аоұыяё")
FRONT = set("әеөүіэ")
VOWEL_LETTERS = BACK | FRONT | set("иую")
SOFTENABLE = {"б": "b", "п": "p", "т": "t", "д": "d", "ф": "f", "в": "v", "с": "s", "з": "z",
              "х": "x", "һ": "x", "м": "m", "н": "n", "л": "l", "р": "r"}
FIXED = {"қ": "k", "ғ": "ɡ", "ң": "ɕ", "ж": "ʐ", "ш": "ʂ", "щ": "ʂ", "ц": "ts", "ч": "tɕ", "й": "j"}
VOWEL = {"а": "a", "ә": "ɐ", "е": "e", "э": "e", "і": "i", "ы": "ɨ", "о": "o", "ө": "ə", "ұ": "u", "ү": "u"}
LATIN = dict(zip("abcdefghijklmnopqrstuvwxyz",
                 ["а", "б", "к", "д", "е", "ф", "г", "х", "и", "ж", "к", "л", "м", "н", "о", "п", "қ", "р",
                  "с", "т", "у", "в", "у", "кс", "ы", "з"]))
KAZAKH_LETTERS = "аәбвгғдеёжзийкқлмнңоөпрстуұүфхһцчшщъыіьэюя"


def _front_word(word: str) -> bool:
    letters = set(word)
    if letters & FRONT and not letters & BACK:
        return True
    # only и as a vowel and no back-only consonant: ми, би, бип
    return not letters & (BACK | FRONT) and "и" in word and not letters & set("қғу")


def word_phones(word: str) -> list[tuple[str, int]]:
    """Phones of one lowercase Kazakh word, each with a stress level (1 on the last vowel)."""
    word = "".join(LATIN.get(ch, ch) for ch in word)
    word = "".join(ch for ch in word if ch in KAZAKH_LETTERS)
    if not word:
        return []
    front_word = _front_word(word)
    # 1. letters -> (sound, frontness of a vowel or None for a consonant)
    units: list[tuple[str, bool | None]] = []
    n = len(word)
    for i, ch in enumerate(word):
        prev = word[i - 1] if i else ""
        nxt = word[i + 1] if i + 1 < n else ""
        after_vowel = prev in VOWEL_LETTERS
        if ch in VOWEL:
            if ch == "е" and (i == 0 or after_vowel or prev in "ьъ"):
                units.append(("j", None))
            units.append((VOWEL[ch], ch in FRONT))
        elif ch == "и":
            if after_vowel:
                units.append(("j", None))
            elif nxt and nxt not in VOWEL_LETTERS and nxt not in "ьъ":
                units.append(("i", True))  # loanwords: президент, кино
            else:
                units.append(("i" if front_word else "ɨ", front_word))
                units.append(("j", None))
        elif ch == "у":
            units.append(("u", front_word))
        elif ch in "юяё":
            units.append(("j", None))
            units.append(({"ю": "u", "я": "a", "ё": "o"}[ch], front_word if ch == "ю" else False))
        elif ch in "кг":
            units.append((ch, None))  # resolved below
        elif ch in SOFTENABLE or ch in FIXED:
            units.append((ch, None))
        # ь ъ: no sound
    # 2. consonant softness from the next vowel in the word (or the previous one at the end)
    vowel_front = [f for _, f in units]
    out: list[tuple[str, int]] = []
    for i, (sound, front) in enumerate(units):
        if front is not None or sound in ("j",):
            out.append((sound, 0))
            continue
        soft = next((f for f in vowel_front[i + 1:] if f is not None), None)
        if soft is None:
            soft = next((f for f in reversed(vowel_front[:i]) if f is not None), front_word)
        if sound in FIXED:
            out.append((FIXED[sound], 0))
        elif sound == "к":
            out.append(("kʲ" if soft else "k", 0))
        elif sound == "г":
            out.append(("ɡʲ" if soft else "ɡ", 0))
        else:
            base = SOFTENABLE[sound]
            out.append((base + "ʲ" if soft else base, 0))
    # 3. stress on the last vowel
    for i in range(len(out) - 1, -1, -1):
        if units[i][1] is not None:
            out[i] = (out[i][0], 1)
            break
    # merge j j
    merged: list[tuple[str, int]] = []
    for p in out:
        if merged and p[0] == "j" and merged[-1][0] == "j":
            continue
        merged.append(p)
    return merged


# ---- numbers -------------------------------------------------------------------------------------
ONES = ["", "бір", "екі", "үш", "төрт", "бес", "алты", "жеті", "сегіз", "тоғыз"]
TENS = ["", "он", "жиырма", "отыз", "қырық", "елу", "алпыс", "жетпіс", "сексен", "тоқсан"]
SCALES = [(10 ** 12, "триллион"), (10 ** 9, "миллиард"), (10 ** 6, "миллион"), (1000, "мың")]


def _under_thousand(n: int) -> list[str]:
    words: list[str] = []
    h, rest = divmod(n, 100)
    if h:
        words += ([ONES[h]] if h > 1 else ["бір"]) + ["жүз"]
    t, o = divmod(rest, 10)
    if t:
        words.append(TENS[t])
    if o:
        words.append(ONES[o])
    return words


def number_words(n: int) -> str:
    if n == 0:
        return "нөл"
    words: list[str] = []
    for value, name in SCALES:
        q, n = divmod(n, value)
        if q:
            words += _under_thousand(q) + [name]
    words += _under_thousand(n)
    return " ".join(words)


_PUNCT_MAP = {"«": '"', "»": '"', "“": '"', "”": '"', "„": '"', "–": "—", "‐": "-", "...": "…"}


def _digits(run: str, plus: bool = False) -> str:
    """A run of digits as a number, or digit by digit when it is none (007, card numbers, phone numbers after "+").
    The app itself sets the digits of long numbers apart when that is chosen in its settings."""
    if len(run) > (9 if plus else 15) or (run[0] == "0" and len(run) > 1):
        return " ".join(ONES[int(d)] or "нөл" for d in run)
    return number_words(int(run))


def normalize(text: str) -> str:
    text = text.lower()
    for a, b in _PUNCT_MAP.items():
        text = text.replace(a, b)
    text = re.sub(r"(?<![0-9])[0-9]{1,3}(?:[ \u00a0\u202f][0-9]{3})+(?![0-9])", lambda m: re.sub(r"\D", "", m.group()), text)
    text = re.sub(r"([0-9])[.,:](?=[0-9])", r"\1 ", text)  # 12:30, 3,5: no pause inside a number
    text = re.sub(r"([0-9])\s*%", lambda m: m.group(1) + " пайыз", text)
    text = re.sub(r"[0-9]+", lambda m: " " + _digits(m.group(), text[m.start() - 1:m.start()] == "+") + " ", text)
    text = re.sub(r"(?<=\w)-(?=\w)", " ", text)  # hyphenated pairs: ата-ана -> ата ана
    text = text.replace("-", " ")
    return re.sub(r"\s+", " ", text).strip()


_TOKEN = re.compile(r"[\w]+|[" + re.escape("".join(PUNCTUATION)) + "]")


def pieces(text: str):
    out = []
    words: list[list[tuple[str, int]]] = []
    for token in _TOKEN.findall(normalize(text)):
        if token in PUNCTUATION:
            if words:
                out.append((False, words))
                words = []
            out.append((True, token))
        else:
            ph = word_phones(token)
            if ph:
                words.append(ph)
    if words:
        out.append((False, words))
    return out


def phonemize(text: str, **_ignored):
    """Kazakh text -> tiny_voca_ru PhoneSequence (same token layout as Russian)."""
    return tokenize(pieces(text))


# ---- letters and sentences -----------------------------------------------------------------------
LETTER_NAMES = {
    "а": "а", "ә": "ә", "б": "бэ", "в": "вэ", "г": "гэ", "ғ": "ғы", "д": "дэ", "е": "е", "ё": "ё", "ж": "жэ",
    "з": "зэ", "и": "и", "й": "қысқа и", "к": "кә", "қ": "қы", "л": "эл", "м": "эм", "н": "эн", "ң": "ың",
    "о": "о", "ө": "ө", "п": "пэ", "р": "эр", "с": "эс", "т": "тэ", "у": "у", "ұ": "ұ", "ү": "ү", "ф": "эф",
    "х": "ха", "һ": "һа", "ц": "цэ", "ч": "че", "ш": "ша", "щ": "ща", "ъ": "айыру белгісі", "ы": "ы", "і": "і",
    "ь": "жіңішкелік белгісі", "э": "э", "ю": "ю", "я": "я",
}


def finish(text: str) -> str:
    """With an end mark: without one the last word is cut short."""
    text = text.strip()
    return text if text[-1:] in tuple(".!?…,;:") else text + "."
