"""Tiny Voca Fast for Android: Kurdish text for the front ends in ckb (Sorani), kmr and ku (Kurmanji): numbers, addresses and signs in
words, and Kurmanji's Latin letters as the Arabic ones that the model of ckb and kmr reads. All of it is our own."""
import functools
import re
import unicodedata

from tvf.frontends import espeakcli


class NothingToPronounce(ValueError):
    pass


SORANI = dict(
    ones="سفر یەک دوو سێ چوار پێنج شەش حەوت هەشت نۆ دە یازدە دوازدە سێزدە چواردە پازدە شازدە حەڤدە هەژدە نۆزدە".split(),
    tens="- - بیست سی چل پەنجا شەست حەفتا هەشتا نەوەد".split(),
    hundred="سەد", sizes=((10 ** 9, "ملیار"), (10 ** 6, "ملیۆن"), (1000, "هەزار")), join=" و ", glue="", point="پۆینت", minus="سالب", percent="لە سەدا",
    percent_first=True,
    signs={".": "خاڵ", "/": "سلاش", "@": "ئەت", "-": "داش", "_": "ژێرهێڵ", ":": "دوو خاڵ", "?": "نیشانەی پرسیار", "=": "یەکسانە", "&": "و",
           "%": "لە سەدا", "#": "هاشتاگ", "+": "کۆ", "~": "تیلدە"},
    money={"$": "دۆلار", "€": "یۆرۆ", "£": "پاوەند"},
    units={"km": "کیلۆمەتر", "kg": "کیلۆگرام", "cm": "سانتیمەتر", "mm": "میلیمەتر"})
KURMANJI = dict(
    ones="sifir yek du sê çar pênc şeş heft heşt neh deh yanzdeh dwanzdeh sêzdeh çardeh panzdeh şanzdeh hevdeh hejdeh nozdeh".split(),
    tens="- - bîst sî çil pêncî şêst heftê heştê nod".split(),
    hundred="sed", sizes=((10 ** 9, "milyar"), (10 ** 6, "milyon"), (1000, "hezar")), join=" û ", glue="", point="xal", minus="kêm", percent="ji sedî",
    percent_first=True,
    signs={".": "xal", "/": "slaş", "@": "et", "-": "xêzik", "_": "binxêz", ":": "du xal", "?": "nîşana pirsê", "=": "wekhev", "&": "û",
           "%": "ji sedî", "#": "haştag", "+": "zêde", "~": "tîlda"},
    money={"$": "dolar", "€": "ewro", "£": "pawnd"},
    units={"km": "kîlometre", "kg": "kîlogram", "cm": "santîmetre", "mm": "mîlîmetre"})

_ADDRESS = re.compile(r"(?<![\w@.])(?:https?://\S+|www\.\S+|[\w.+-]+@[\w-]+(?:\.[\w-]+)+|[a-z][\w-]*(?:\.[\w-]+)*\.(?:krd|iq|tr|com|org|net|info|io|app|dev|tv|co|edu|gov)\b(?:/\S*)?)",
                      re.IGNORECASE | re.ASCII)
_NUMBER = r"\d+(?:,\d{3})*(?:\.\d+)?"
_PLAIN = {"ł": "l", "đ": "d", "ø": "o", "æ": "e", "œ": "o", "ß": "ss", "ı": "i", "ð": "d", "þ": "t", "ə": "e"}


class Words:
    """What is not a word, in words of one of the two languages."""

    def __init__(self, table, own):
        self._t, self._own, self.full = table, own, True

    def number(self, n):
        t, parts = self._t, []
        for size, name in t["sizes"]:
            head, n = divmod(n, size)
            if head:
                parts.append(name if head == 1 and size == 1000 else f"{self.number(head)} {name}")
        head, n = divmod(n, 100)
        if head:
            parts.append(t["hundred"] if head == 1 else f"{t['ones'][head]} {t['hundred']}")
        if n >= 20:
            parts.append(t["tens"][n // 10])
            n %= 10
            if not n:
                return t["join"].join(parts)
        if n or not parts:
            parts.append(t["ones"][n])
        return t["join"].join(parts)

    def _digits(self, digits):
        return " ".join(self._t["ones"][int(d)] for d in digits)

    def _whole(self, digits):
        return self._digits(digits) if len(digits) > 12 or digits[0] == "0" and len(digits) > 1 else self.number(int(digits))

    def _amount(self, written):
        whole, _, rest = written.replace(",", "").partition(".")
        return f"{self._whole(whole)} {self._t['point']} {self._digits(rest)}" if rest else self._whole(whole)

    def _beside(self, match, said):
        """An ending written on the number stays on it."""
        after = match.string[match.end():match.end() + 1]
        return f" {said}" + ("" if after and self._own(after) else " ")

    def _address(self, match):
        address = match.group()
        end = re.search(r"[.,;:!?)\"']*$", address).group()
        return " " + " ".join(self._t["signs"].get(p, p) for p in re.findall(r"[^\W\d_]+|\d+|.", address[:len(address) - len(end)])) + " " + end

    def __call__(self, text):
        t = self._t
        text = "".join(str(unicodedata.digit(c)) if c.isdigit() and not c.isascii() and unicodedata.category(c) == "Nd" else c for c in text)
        text = re.sub(r"(?<=\d)٫(?=\d)", ".", re.sub(r"(?<=\d)٬(?=\d{3})", ",", text)).replace("٪", "%")
        text = _ADDRESS.sub(self._address, text)
        text = re.sub(rf"([$€£])\s?({_NUMBER})(?![\d.,]*\d)", lambda m: f"{m.group(2)} {t['money'][m.group(1)]} ", text)
        text = re.sub(rf"({_NUMBER})\s?([$€£])", lambda m: f"{m.group(1)} {t['money'][m.group(2)]} ", text)
        text = re.sub(r"(?<![\d:])(\d{1,2}):00(?![\d:])", r"\1", text)
        text = re.sub(r"(?<=\d)[:/](?=\d)", " ", text)
        if self.full:
            text = re.sub(r"(\d)\s?(km|kg|cm|mm)(?![^\W_])", lambda m: f"{m.group(1)} {t['units'][m.group(2).lower()]} ", text, flags=re.IGNORECASE)
        text = re.sub(rf"(?<![\d.,])%\s?({_NUMBER})|({_NUMBER})\s?%", lambda m: f" {t['percent']} {m.group(1) or m.group(2)} ", text)
        text = re.sub(r"(?<![\w.,)-])[-−](?=\d)", f"{t['minus']} ", text)
        text = re.sub(r"(?<![\d.,])(\d+(?:\.\d+){2,})(?![\d,])", lambda m: f" {t['point']} ".join(m.group().split(".")), text)
        text = re.sub(rf"(?<![\d.,]){_NUMBER}(?![\d]|[.,]\d)", lambda m: self._beside(m, self._amount(m.group())), text)
        text = re.sub(r"\d+", lambda m: self._beside(m, self._whole(m.group())), text)
        return re.sub("[@%&=+#~/_]", lambda m: f" {t['signs'][m.group()]} ", text)


def plain_latin(c, keep=""):
    """A Latin letter without the accent that Kurdish does not have."""
    if c.isascii() or not c.isalpha() or c.lower() in keep or ord(c) > 0x24F and not 0x1E00 <= ord(c) <= 0x1EFF:
        return c
    return "".join(b for b in unicodedata.normalize("NFKD", c) if b.isascii()) or _PLAIN.get(c.lower(), "")


# ---- the letters of the model: 1 is the space, 43 the blank between all of them (its published tokens.txt) ----

SYMBOLS = " .،؟!:ئابتثجحخدرزسشصظعغفقلمنهوپچڕژڤکگڵۆیێە"
_ID = {c: i for i, c in enumerate(SYMBOLS, 1)}
_BLANK = 43
_MARKS = {",": "،", "?": "؟", ";": "،", "؛": "،", "…": ".", "۔": ".", "–": "،", "—": "،", "\n": "."}
_LETTERS = {"ي": "ی", "ى": "ی", "ك": "ک", "ة": "ە", "ھ": "ه", "ہ": "ه", "ض": "ز", "ذ": "ز", "ط": "ت", "أ": "ئە", "إ": "ئی", "آ": "ئا", "ؤ": "ۆ", "ٱ": "ا",
            "ۊ": "وو", "ێ": "ێ", "ڎ": "د", "ۋ": "ڤ", "ڭ": "نگ"}


def arabic_ids(text):
    """The model's input for text in Kurdish's Arabic letters."""
    text = re.sub("ه\u200c", "ە", unicodedata.normalize("NFC", text))
    ids = []
    for c in text:
        for c in _LETTERS.get(c, _MARKS.get(c, " " if c.isspace() or c == "-" else c)):
            i = _ID.get(c)
            if i and not (i == 1 and (not ids or ids[-1] == 1)):
                if 2 <= i <= 6 and ids and ids[-1] == 1:
                    ids.pop()  # no space before a mark
                ids.append(i)
    while ids and ids[-1] == 1:
        ids.pop()
    if not any(i > 6 for i in ids):
        raise NothingToPronounce(text)
    out = [_BLANK]
    for i in ids:
        out += [i, _BLANK]
    return out


_HAWAR = {**dict(zip("abcçdfghjklmnopqrsştvwxyz", "ابجچدفگهژکلمنۆپقرسشتڤوخیز")), "e": "ە", "ê": "ێ", "i": "", "î": "ی", "u": "و", "û": "وو"}


def _hawar_word(word):
    word = word.lower()
    if word == "û":
        return "و"  # and
    out = "ئ" if word[0] in "aeêiîouû" else ""
    for i, c in enumerate(word):
        out += "ڕ" if c == "r" and i == 0 else _HAWAR.get(c, "")
        if c in "aeêîoûu" and word[i + 1:i + 2] and word[i + 1] in "aeêîoûu":
            out += "ئ"  # two vowels
    return out


def hawar(text):
    """Kurmanji's Latin letters as Arabic ones: the short i is not written there."""
    return re.sub("[a-zçêîşû]+", lambda m: _hawar_word(m.group()), text, flags=re.IGNORECASE)


_ENGLISH = {"aɪɚ": "ایەر", "aɪə": "ایە", "tʃ": "چ", "dʒ": "ج", "aɪ": "ای", "aʊ": "او", "ɔɪ": "ۆی", "eɪ": "ەی", "oʊ": "ۆ", "əʊ": "ۆ", "iː": "ی", "uː": "وو", "ɑː": "ا", "ɔː": "ۆ",
            "ɜː": "ێر", "oː": "ۆ", "əl": "ڵ", "ɚ": "ەر", "ɝ": "ێر", "ɐ": "ە", "ə": "ە", "ʌ": "ە", "æ": "ا", "ɑ": "ا", "ɒ": "ۆ", "ɔ": "ۆ", "ɛ": "ێ", "e": "ێ", "ɪ": "ی", "i": "ی",
            "ᵻ": "ی", "ʊ": "و", "u": "و", "o": "ۆ", "a": "ا", "p": "پ", "b": "ب", "t": "ت", "ɾ": "ت", "d": "د", "k": "ک", "ɡ": "گ", "f": "ف", "v": "ڤ", "θ": "س",
            "ð": "ز", "s": "س", "z": "ز", "ʃ": "ش", "ʒ": "ژ", "h": "ه", "m": "م", "n": "ن", "ŋ": "نگ", "l": "ل", "ɫ": "ڵ", "ɹ": "ر", "r": "ر", "w": "و", "j": "ی", "x": "خ"}
_SOUND = re.compile("|".join(sorted(_ENGLISH, key=len, reverse=True)))
_SWITCH = re.compile(r"\((?:_?[a-z]_?){2,3}(?:-(?:_?[a-z0-9]_?)+)*\)")


@functools.lru_cache(maxsize=2048)
def english(word):
    """An English word as Kurdish would write it."""
    out = []
    for said in _SWITCH.sub(" ", espeakcli.ipa(word, "en-us")).split():
        said = re.sub("[_ˈˌ̩ʲʔ]", "", unicodedata.normalize("NFC", said))
        letters = "".join(_ENGLISH[s] for s in _SOUND.findall(said))
        if letters:
            out.append(("ئ" if said[0] in "aɑæɐəʌɒɔɛeɪiᵻʊuoɜɚɝ" else "") + letters)
    return " ".join(out)
