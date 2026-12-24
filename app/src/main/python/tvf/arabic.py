"""The names of Arabic letters and vowel marks, for typing and reading by character: the front end takes a lone letter for a
word and says its bare sound, and the program that adds the vowels gives it one at random. The names have their vowels here."""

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
    "\u0653": "مَدَّة", "\u0640": "تَطْوِيل",
}

# Urdu: eSpeak names the other letters itself
URDU = {
    "و": "واؤ", "آ": "الف مد", "أ": "الف ہمزہ", "إ": "الف ہمزہ", "ؤ": "واؤ ہمزہ", "\u064e": "زبر", "\u0650": "زیر", "\u064f": "پیش",
    "\u0651": "تشدید", "\u0652": "جزم", "\u064b": "دو زبر", "\u064d": "دو زیر", "\u064c": "دو پیش", "\u0670": "کھڑا زبر", "\u0653": "مد",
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
