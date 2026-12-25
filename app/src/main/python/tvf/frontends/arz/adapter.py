"""Tiny Voca Fast for Android: what api.py needs of oddadmix's Egyptian Arabic with English words, whose published files are next to this
one. What its phonemizer reads words with (its eSpeak NG voice and lexicon) comes as the package arz-g2p, one compressed file that is
unpacked once; its English words are read by the app's own English front end."""
import re
import shutil
import tarfile
import unicodedata

from tvf import arabic

from . import text as rules
from .arz_frontend import EgyptianG2P, lexicon, phonemize as espeak
from .text import NothingToPronounce, Phonemized, SYMBOLS, SYMBOL_TO_ID, frontend_fingerprint  # noqa: F401

PACKAGE = "arz-g2p"
_PLAIN = {ord(c): str(i % 10) for i, c in enumerate("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹")} | str.maketrans("٪٫٬پچگڤکیہھ", "%.,بججفكيهه")


def _unpacked(package):
    """The folder with the unpacked data. It gets its name last, so a stopped unpacking is not taken for a whole one."""
    folder, part = package / "data", package / "data.part"
    if not folder.is_dir():
        shutil.rmtree(part, ignore_errors=True)
        with tarfile.open(package / "data.tar.xz", "r:xz") as tar:
            for entry in tar:
                target = part / entry.name
                if not entry.isfile() or part not in target.parents or ".." in target.parts:
                    raise ValueError(entry.name)
                target.parent.mkdir(parents=True, exist_ok=True)
                with tar.extractfile(entry) as source, open(target, "wb") as out:
                    shutil.copyfileobj(source, out, 1 << 20)
        part.rename(folder)
    return folder


def prepare(voices):
    if rules._g2p is not None:
        return
    from tvf import api
    english = api._frontend("en", None)._phonemizer
    rules._dizione = lambda: english
    data = _unpacked(voices / PACKAGE)
    espeak.start(data)
    rules._g2p = EgyptianG2P(lexicon.Lexicon(data))


# The published code leaves out what is neither a word nor a bare number ("25%", "$100", "-5", "x86_64"): it is written out here.
_AR = "ء-غف-ي"
_TITLES = {"د": "دكتور", "أ": "أستاذ", "م": "مهندس"}
_SIGNS = {"%": "في المية", "‰": "في الألف", "$": "دولار", "€": "يورو", "£": "جنيه", "₽": "روبل", "°": "درجة", "@": "آت", "/": "سلاش", "\\": "باك سلاش",
          "_": "أندر سكور", "#": "هاشتاج", "=": "يساوي", "<": "أصغر من", ">": "أكبر من", "~": "تيلدا", "*": "نجمة", "×": "في", "÷": "على", "+": "زائد",
          "|": "خط", "^": "أس"}
_ENGLISH_SIGNS = {"/": "slash", "_": "underscore", "@": "at", ".": "dot", ":": "colon", "-": "dash", "=": "equals", "?": "question mark", "&": "and",
                  "#": "hash", "%": "percent", "+": "plus", "~": "tilde"}
_ADDRESS = re.compile(r"(?<![\w@.])(?:[a-z]+://\S+|www\.\S+|[\w.+-]+@[\w-]+(?:\.[\w-]+)+)(?<![.,;:!?،؛؟])", re.IGNORECASE | re.ASCII)
_UNITS = {"km/h": "كيلومتر في الساعة", "km": "كيلومتر", "kg": "كيلوجرام", "cm": "سنتيمتر", "mm": "مليمتر", "m": "متر", "g": "جرام", "GB": "جيجابايت", "MB": "ميجابايت",
          "كم/س": "كيلومتر في الساعة", "كجم": "كيلوجرام", "كغ": "كيلوجرام", "سم": "سنتيمتر", "مم": "مليمتر"}
_UNIT = re.compile(rf"(?<=\d) ?({'|'.join(sorted(_UNITS, key=len, reverse=True))})(?![\w/])")


def _address(match):
    return " " + re.sub(r"[^\w']|_", lambda m: f" {_ENGLISH_SIGNS.get(m.group(0), '')} ", match.group(0)) + " "


def _clock(match):
    """"15:04" with both of its numbers: the published code says it as "3 and 4 minutes"."""
    hour, minute = int(match.group(1)), match.group(2)
    if 0 < hour < 13 and minute != "00" or hour > 23:
        return match.group(0)
    return f"{hour} و {int(minute)}" if int(minute) else f"{hour}"


def in_full(text):
    """"د. أحمد" in words, so that the text is not split after the stop."""
    return re.sub(rf"(?<![\w.])([دأم])\.\s*(?=[{_AR}]{{2}})", lambda m: _TITLES[m.group(1)] + " ", text)


def phonemize(text):
    text = unicodedata.normalize("NFKC", text).translate(_PLAIN)
    text = _ADDRESS.sub(_address, in_full(text))
    text = re.sub(r"(?<![\d:.])([01]?\d|2[0-3]):([0-5]\d)(?![\d:]|\.\d)", _clock, text)
    text = re.sub(r"(?<![\d/])(\d{1,2})/(\d{1,2})/(\d{4}|\d\d)(?![\d/])", r"\1 \2 \3", text)  # a date
    text = re.sub(r"(?<=\d)/(?=\d)", " على ", text)
    text = re.sub(r"(?<![\d.])\d+(?:\.\d+){2,}(?![\d.]*\d)", lambda m: m.group(0).replace(".", " نقطة "), text)  # a version
    text = re.sub(r"° ?C\b", " درجة مئوية", text)
    text = re.sub(r"([$€£₽])\s?(\d[\d.,]*\d|\d)", lambda m: f"{m.group(2)} {_SIGNS[m.group(1)]}", text)
    text = _UNIT.sub(lambda m: f" {_UNITS[m.group(1)]}", text)
    text = re.sub(r"(?<![\w.,:/)-])[-−](?=\d)", " ناقص ", text)
    # a bare long number is an amount; one with a zero in front is read by its digits
    text = re.sub(r"(?<![\w.,:/+#*-])[1-9]\d{6,11}(?![\w/:-]|[.,]\d)", lambda m: f"{int(m.group(0)):,}", text)
    text = re.sub(r"(?<=[A-Za-z0-9])_(?=[A-Za-z0-9])", " underscore ", text)
    text = re.sub(r"(?<=[A-Za-z])/(?=[A-Za-z])", " slash ", text)
    text = re.sub(r"\+(?=\d)", " زائد ", text)
    text = re.sub(r"[%‰$€£₽°@/\\_#=<>~*×÷|^]|(?<![A-Za-z0-9+])\+(?![+])", lambda m: f" {_SIGNS[m.group(0)]} ", text)
    return rules.phonemize(text)


# The names of letters and marks are written with their vowels (arabic.NAMES), which the voice would guess anew: here they are
# said as written, with the sounds of Cairo (ج is g, ث and ذ are s and z).
_SOUNDS = dict(zip("بتثجحخدذرزسشصضطظعغفقكلمنهويأإؤئء", "btsɡħxdzrzsʃsdtzʕɣfqklmnhwjʔʔʔʔʔ"))
_SHORT = {"\u064e": "a", "\u064f": "u", "\u0650": "i"}


def _named(word):
    """[(phone, stress)] of a vowelled word."""
    sounds, back = [], bool(re.search("[صضطظق]", word))
    word = re.sub("\u064b|\u064c|\u064d", "", word).replace("آ", "أ\u064eا")
    word = re.sub("([\u064e-\u0650])\u0651", "\u0651\\1", word)
    if word.endswith("ة") or word.endswith("\u064eة"):
        word = word.rstrip("ة").rstrip("\u064e") + "\u064e"
    for i, c in enumerate(word):
        if c in _SHORT:
            sounds.append(_SHORT[c])
        elif c == "\u0651":  # after its letter
            sounds.append(sounds[-1])
        elif (c, sounds[-1:]) in (("ا", ["a"]), ("و", ["u"]), ("ي", ["i"])) and word[i + 1:i + 2] not in (*_SHORT, "\u0651"):
            sounds[-1] += "ː"
        elif c in "وي" and sounds[-1:] == ["a"] and word[i + 1:i + 2] == "\u0652":
            sounds[-1] = "oː" if c == "و" else "eː"
        elif c in _SOUNDS:
            sounds.append(_SOUNDS[c])
    if back:
        sounds = [{"a": "ɑ", "aː": "ɑː"}.get(s, s) for s in sounds]
    vowels = [i for i, s in enumerate(sounds) if s in rules.VOWEL_SET]
    stressed = next((i for i in vowels if sounds[i].endswith("ː")), vowels[0] if vowels else -1)
    return [(s, int(i == stressed)) for i, s in enumerate(sounds)]


def spell(character):
    name = arabic.NAMES.get(character)
    if name is None:
        return None
    phones = [("<bos>", 0)]
    for i, word in enumerate(name.replace("أَلِف وَصْل", "أَلِف وَصْلَة").split()):
        phones += [("<sp>", 0)] * (i > 0) + _named(word)
    phones += [(".", 0), ("<eos>", 0)]
    return Phonemized(tuple(p for p, _ in phones), tuple(SYMBOL_TO_ID[p] for p, _ in phones), tuple(s for _, s in phones), ())
