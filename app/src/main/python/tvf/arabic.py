"""The names of Arabic letters and vowel marks, for typing and reading by character: the front end takes a lone letter for a
word and says its bare sound, and the program that adds the vowels gives it one at random. The names have their vowels here.
And the marks that are written in a text (written_marks): that program would throw them away and guess all of them."""
import re
import unicodedata

_HAMZA, _URDU, _PERSIAN = " هَمْزَة", " أُرْدِيَّة", " فَارِسِيَّة"
NAMES = {
    "ا": "أَلِف", "أ": "أَلِف" + _HAMZA, "إ": "أَلِف هَمْزَة تَحْت", "آ": "أَلِف مَدَّة", "ٱ": "أَلِف وَصْل", "ء": "هَمْزَة",
    "ؤ": "وَاو" + _HAMZA, "ئ": "يَاء" + _HAMZA, "ب": "بَاء", "ت": "تَاء", "ث": "ثَاء", "ج": "جِيم", "ح": "حَاء", "خ": "خَاء",
    "د": "دَال", "ذ": "ذَال", "ر": "رَاء", "ز": "زَاي", "س": "سِين", "ش": "شِين", "ص": "صَاد", "ض": "ضَاد", "ط": "طَاء",
    "ظ": "ظَاء", "ع": "عَيْن", "غ": "غَيْن", "ف": "فَاء", "ق": "قَاف", "ك": "كَاف", "ل": "لَام", "م": "مِيم", "ن": "نُون",
    "ه": "هَاء", "و": "وَاو", "ي": "يَاء", "ى": "أَلِف مَقْصُورَة", "ة": "تَاء مَرْبُوطَة",
    # letters of Persian and Urdu, which the front end leaves out
    "پ": "بَاء" + _PERSIAN, "چ": "جِيم" + _PERSIAN, "ژ": "زَاي" + _PERSIAN, "گ": "كَاف" + _PERSIAN, "ڤ": "فَاء ثَلَاث نُقَط",
    "ک": "كَاف", "ی": "يَاء", "ہ": "هَاء", "ھ": "هَاء", "ٹ": "تَاء" + _URDU, "ڈ": "دَال" + _URDU, "ڑ": "رَاء" + _URDU,
    "ں": "نُون" + _URDU, "ے": "يَاء" + _URDU,
    "\u064e": "فَتْحَة", "\u064f": "ضَمَّة", "\u0650": "كَسْرَة", "\u0651": "شَدَّة", "\u0652": "سُكُون",
    "\u064b": "تَنْوِين فَتْح", "\u064c": "تَنْوِين ضَمّ", "\u064d": "تَنْوِين كَسْر", "\u0670": "أَلِف صَغِيرَة",
    "\u0653": "مَدَّة", "\u0654": "هَمْزَة فَوْق", "\u0655": "هَمْزَة تَحْت", "\u0640": "تَطْوِيل",
}

# Urdu: eSpeak names the other letters itself
URDU = {
    "و": "واؤ", "آ": "الف مد", "أ": "الف ہمزہ", "إ": "الف ہمزہ", "ؤ": "واؤ ہمزہ", "\u064e": "زبر", "\u0650": "زیر", "\u064f": "پیش",
    "\u0651": "تشدید", "\u0652": "جزم", "\u064b": "دو زبر", "\u064d": "دو زیر", "\u064c": "دو پیش", "\u0670": "کھڑا زبر", "\u0653": "مد",
    "\u0654": "ہمزہ", "\u0655": "نیچے ہمزہ",
}


def speller(text):
    """`spell(character)` for the Arabic front end `text`: the name as it is written above, not given vowels again."""
    def spell(character):
        name = NAMES.get(character)
        if name is None:
            return None
        text._diacritized([])  # its cache exists now
        if len(text._cache) > 400:  # it is emptied at 500, which must not happen between these lines
            text._cache.clear()
        for phrase, _ in text.af.split_phrases(name):
            text._cache[phrase] = phrase
        return text.phonemize(name)
    return spell


FATHA, SHADDA, SUKUN, FATHATAN, DAGGER = "\u064e", "\u0651", "\u0652", "\u064b", "\u0670"
_VOWELS = "\u064e\u064f\u0650\u064b\u064c\u064d\u0652"
_MARKS = {*_VOWELS, SHADDA, DAGGER}
# marks of the Koran's spelling: its sukun, and tanwin written open
_SAME = str.maketrans({"\u0671": "ا", "\u06e1": SUKUN, "\u08f0": FATHATAN, "\u08f1": "\u064c", "\u08f2": "\u064d", "\u0640": None})
_LETTER = re.compile("[\u0621-\u063a\u0641-\u064a]")
_LONG = "اويى"


def _words(phrase):
    """[[letter, marks written on it], ...] for each word of `phrase`; the other signs are left out."""
    words = [[]]
    for c in unicodedata.normalize("NFC", phrase.translate(_SAME)):
        if _LETTER.match(c):
            words[-1].append([c, set()])
        elif c in _MARKS:
            if words[-1]:
                words[-1][-1][1].add(c)
        elif not unicodedata.combining(c) and unicodedata.category(c) != "Cf":
            words.append([])
    for word in words:
        for before, (letter, marks) in zip(word, word[1:]):
            if letter in "اى" and FATHATAN in marks:  # "شكراً" is "شكرًا"
                marks.discard(FATHATAN)
                before[1].add(FATHATAN)
        for i, (letter, marks) in enumerate(word):
            if i and letter in "وي" and marks == {DAGGER}:  # "صلوٰة" is said "صلاة"
                word[i] = ["ا", set()]
    return [word for word in words if word]


def _choices(word, kinds):
    """For each letter of `word`, which of `kinds` (sets of marks) it can have, or None if any."""
    marked = [bool(marks) for _, marks in word]
    # every short letter has its marks: a long one without is long, and not one whose mark was forgotten
    full = any(marked) and all(m or letter in _LONG for (letter, _), m in zip(word[:-1], marked))
    for i, (letter, marks) in enumerate(word):
        if DAGGER in marks:
            yield [k == marks - {DAGGER} | {FATHA} for k in kinds]
        elif marks == {SHADDA}:
            yield [k is not None and marks < k for k in kinds]
        elif marks:
            yield [k == marks for k in kinds]
        elif full and letter in _LONG and i:
            yield [k == set() for k in kinds]
        elif i + 1 < len(word) and SHADDA in word[i + 1][1] and letter not in _LONG + "ل":
            yield [bool(k) and SUKUN not in k and SHADDA not in k for k in kinds]  # a doubled letter follows a vowel
        else:
            yield None


def written_marks(catt, guess):
    """diacritize(phrases) for the Arabic front end: the marks that are written stay, and only the missing ones are guessed,
    by a program (`catt`) that takes the written ones into account. `guess` does phrases without any mark."""
    import numpy as np
    tokenizer = catt.tokenizer
    kinds = []
    for tag in tokenizer.tashkeel_list:
        signs = {"<NT>": "", "<SD>": "~u", "<SDD>": "~N", "<SF>": "~a", "<SFF>": "~F", "<SK>": "~i", "<SKK>": "~K"}.get(tag, tag)
        kinds.append(None if tag in ("<PAD>", "<BOS>", "<EOS>") else {NAMED[c] for c in signs})

    def one(phrase):
        words = _words(phrase)
        letters = [None, *(x for word in words for x in [*word, None])]  # None: the start, a space, the end
        allowed = np.ones((len(letters), len(kinds)), dtype=bool)
        at = 1
        for word in words:
            for choice in _choices(word, kinds):
                if choice is not None and any(choice):  # else marks that do not go together
                    allowed[at] = choice
                at += 1
            at += 1
        source = catt._prepare_batch_input([" ".join("".join(letter for letter, _ in word) for word in words)])
        found = catt._marks(source, allowed)[0]
        out = []
        for word_letter, mark in zip(letters[1:-1], found[1:]):
            if word_letter is None:
                out.append(" ")
                continue
            letter, marks = word_letter
            said = kinds[mark] or set()
            if DAGGER in marks:
                said = said - {FATHA} | {DAGGER}
            out.append(letter + "".join(sorted(said, key=lambda c: c != SHADDA)))
        # the front end says "لكن" by heart, without the doubled n of "لكنّ"
        return re.sub(f"(?<![^ ])ل{FATHA}?(ك[^ء-ي ]*ن{SHADDA})", f"ل{FATHA}ا\\1", "".join(out))

    def diacritize(phrases):
        out = {p: one(p) for p in phrases if any(c in _MARKS or ord(c) in _SAME for c in p) and _words(p)}
        rest = [p for p in phrases if p not in out]
        out.update(zip(rest, guess(rest) if rest else ()))
        return [out[p] for p in phrases]
    return diacritize


NAMED = {"~": SHADDA, "a": FATHA, "u": "\u064f", "i": "\u0650", "o": SUKUN, "F": FATHATAN, "N": "\u064c", "K": "\u064d"}  # Buckwalter's
