"""Arabic phonemes for reviewed, vocalized Arabic text.

The phoneme names follow the Arabic CTC aligner. Number expansion and contextual
vocalization happen before this step.
"""

import re
import unicodedata

LETTERS = {
    "ء": "<", "أ": "<", "إ": "<", "ؤ": "<", "ئ": "<",
    "ب": "b", "ت": "t", "ث": "^", "ج": "j", "ح": "H", "خ": "x",
    "د": "d", "ذ": "*", "ر": "r", "ز": "z", "س": "s", "ش": "$",
    "ص": "S", "ض": "D", "ط": "T", "ظ": "Z", "ع": "E", "غ": "g",
    "ف": "f", "ق": "q", "ك": "k", "ل": "l", "م": "m", "ن": "n",
    "ه": "h", "و": "w", "ي": "y", "پ": "p",
}
SHORT = {"َ": "a", "ِ": "i", "ُ": "u"}
TANWIN = {"ً": "a", "ٍ": "i", "ٌ": "u"}
ALIFS = frozenset("اٱ")
ALIF_TAIL = frozenset("اى")
SUN = frozenset("تثدذرزسشصضطظلن")
BOUNDARIES = str.maketrans({"،": ",", "؛": ";", "؟": "?", "ـ": None})
WORD = re.compile(r"(?:[ء-غف-يپٱ][ً-ْٰ]*)+")
CONSONANTS = tuple(sorted(set(LETTERS.values())))
GEMINATES = tuple(phone * 2 for phone in CONSONANTS)
VOWELS = ("a", "i", "u", "aa", "ii", "uu")
VOICELESS = frozenset(("t", "^", "H", "x", "s", "$", "S", "T", "f", "q", "k", "<", "p"))


def normalize_punctuation(text):
    text = unicodedata.normalize("NFKC", text)
    return "".join(c for c in text.translate(BOUNDARIES) if unicodedata.category(c) != "Cf")


def clusters(word):
    letters = []
    for char in word:
        if unicodedata.combining(char):
            letters[-1][1].add(char)
        else:
            letters.append((char, set()))
    # In أَهْلًا the alif writes the ending without adding another vowel.
    if len(letters) > 1 and letters[-1][0] in ALIF_TAIL:
        if "ً" in letters[-1][1]:
            letters[-2][1].add("ً")
        if "ً" in letters[-2][1]:
            letters.pop()
    return letters


def word_phones(word, linked, pause):
    glyphs = clusters(word)
    phones = []
    consumed = 0
    force_geminate = -1
    article = next((i for i in range(min(3, len(glyphs) - 2))
                    if glyphs[i][0] in ALIFS and glyphs[i + 1][0] == "ل"
                    and all(c in "وفبك" and marks & SHORT.keys() for c, marks in glyphs[:i])), -1)
    contracted = (len(glyphs) >= 3 and glyphs[0] == ("ل", {"ِ"})
                  and glyphs[1][0] == "ل")
    for index, (letter, marks) in enumerate(glyphs):
        if index < consumed:
            continue
        if index == article or (contracted and index == 1):
            following = index + (1 if contracted else 2)
            if index == 0 and not linked:
                phones.extend(("<", "a"))
            if glyphs[following][0] in SUN:
                force_geminate = following
            else:
                phones.append("l")
            consumed = following
            continue
        final = index == len(glyphs) - 1
        next_letter, next_marks = glyphs[index + 1] if not final else ("", set())
        short = next((v for m, v in SHORT.items() if m in marks), "")
        tanwin = next((v for m, v in TANWIN.items() if m in marks), "")
        if letter == "آ":
            phones.extend(("<", "aa"))
            continue
        if letter in ALIFS:
            if short and index == 0 and not linked:
                phones.extend(("<", short))
            elif not short and letter == "ا":
                phones.append("aa")
            continue
        if letter == "ى":
            phones.append("aa")
            continue
        if letter == "ة":
            phone = "h" if pause and final else "t"
        else:
            phone = LETTERS[letter]
        if "ّ" in marks or index == force_geminate:
            phone *= 2
        phones.append(phone)
        if "ٰ" in marks or (word in {"هَذَا", "هَذِهِ"} and index == 0):
            phones.append("aa")
        elif tanwin:
            if pause and final:
                if tanwin == "a" and letter != "ة":
                    phones.append("aa")
            else:
                phones.extend((tanwin, "n"))
        elif short:
            long_carrier = {"a": "اى", "i": "ي", "u": "و"}[short]
            if next_letter in long_carrier and next_letter and next_marks <= {"ْ"} and index + 1 != article:
                phones.append(short * 2)
                consumed = index + 2
            elif not (pause and final):
                phones.append(short)
    return phones


def words(piece, pause=True):
    """Return aligner phonemes for each word. A clause break resets liaison."""
    fields = piece.split()
    if not fields or any(not WORD.fullmatch(word) for word in fields):
        raise ValueError("Arabic front end expects Arabic words with spoken numbers and entities")
    if not any(mark in piece for mark in "ًٌٍَُِّْٰ"):
        raise ValueError("Arabic front end expects vocalized (diacritized) text")
    result = []
    linked = False
    for index, word in enumerate(fields):
        phones = word_phones(word, linked, pause and index == len(fields) - 1)
        result.append([(phone, 0) for phone in phones])
        linked = bool(phones and phones[-1] in VOWELS)
    return result
