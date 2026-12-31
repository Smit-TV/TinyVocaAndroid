"""Tiny Voca Fast for Android: text -> model input, for the app's Kotlin engine.

The front ends are those of the Tiny Voca Fast add-on (engine.py), unchanged in what they produce:
dizione for English, tiny-voca-ru for Russian, Tiny Vanya's own, and the model projects' own text.py
for the other languages (tvf/frontends). The Kotlin side runs the ONNX model and shapes the audio.

kind: "en", "ru", "kk", "vanya" or "fork:<folder>"; config: the package's model.json (or None)."""
from __future__ import annotations

import functools
import json
import re
import threading
import unicodedata
from pathlib import Path

from . import formulas, lexicon, math_words, respell

MAX_TOKENS = 500  # the models take 512 tokens with the start and end tokens; keep a margin
_SENTENCE = re.compile(r"(?<=[.!?…؟।॥۔])\s+|(?<=[。！？])\s*(?=[^\s。！？”’」』）)])")
_CLAUSE = re.compile(r"(?<=[,;:—،؛])\s+|(?<=[，；：、])\s*(?=\S)")
_TERMINAL = ".!?…,;:؟،؛।॥۔。！？，；：、"
_lock = threading.Lock()
_frontends: dict[str, object] = {}
_dictionary: Path | None = None
_voices: Path | None = None  # the installed packages (for the Arabic diacritizer)
# Settings > Pronunciation dictionaries: language -> [(path of the .tvd file, kind, prefer it to the built-in one)], the default one first
_dictionary_choice: dict[str, list[tuple[str, str, bool]]] = {}
_spellers: dict[str, respell.Speller] = {}
_open_dictionaries: dict[str, lexicon.Dictionary] = {}

RUSSIAN_LETTER_NAMES = {
    "а": "а", "б": "бэ", "в": "вэ", "г": "гэ", "д": "дэ", "е": "е", "ё": "ё", "ж": "жэ", "з": "зэ",
    "и": "и", "й": "и кр+аткое", "к": "ка", "л": "эль", "м": "эм", "н": "эн", "о": "о", "п": "пэ",
    "р": "эр", "с": "эс", "т": "тэ", "у": "у", "ф": "эф", "х": "ха", "ц": "цэ", "ч": "че", "ш": "ша",
    "щ": "ща", "ъ": "твёрдый знак", "ы": "ы", "ь": "м+ягкий знак", "э": "э", "ю": "ю", "я": "я",
}


class NothingToSay(Exception):
    pass


def split_sentences(text: str) -> list[str]:
    return [s for s in _SENTENCE.split(" ".join(text.split())) if s.strip()]


def _halves(text: str) -> list[str]:
    parts = _CLAUSE.split(text)
    if len(parts) > 1:
        return parts
    words = text.split()
    if len(words) < 2:
        # written without spaces, or one very long "word": cut in the middle rather than left out
        return [text[:len(text) // 2], text[len(text) // 2:]] if len(text) > 1 else []
    middle = (len(words) + 1) // 2
    return [" ".join(words[:middle]), " ".join(words[middle:])]


# Letters of other Cyrillic alphabets, which the Russian front ends leave out of a word: the nearest Russian ones.
_RUSSIAN_NEAREST = {"ә": "э", "ғ": "г", "қ": "к", "ң": "н", "ө": "о", "ұ": "у", "ү": "у", "һ": "х", "і": "и", "ї": "йи",
                    "є": "е", "ґ": "г", "ў": "у", "љ": "ль", "њ": "нь", "ђ": "дж", "ћ": "ч", "џ": "дж", "ј": "й",
                    "ѓ": "г", "ќ": "к", "ѕ": "дз", "ѣ": "е", "ѳ": "ф", "ѵ": "и"}
_RUSSIAN_NEAREST.update({a.upper(): b.capitalize() for a, b in list(_RUSSIAN_NEAREST.items())})
_RUSSIAN_NEAREST = str.maketrans(_RUSSIAN_NEAREST)


def _finish(text: str) -> str:
    text = text.strip()
    return text if text[-1] in _TERMINAL else text + "."  # without it the last word is cut short


def _finish_english(text: str) -> str:
    """As _finish, but the stop is set apart: dizione reads a word written with a stop as an
    abbreviation ("Max." is "maximum"), and this stop was not written."""
    text = _DAY_COMMA.sub(r"\1 ", _DATE_COMMA.sub(r"\1 , ", text.strip()))
    return text if text[-1] in _TERMINAL else text + " ."


_MONTH = (r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sept?|Oct|Nov|Dec|January|February|March|April|June|July|August"
          r"|September|October|November|December)\b\.?")
# "Jan 5, 2027": dizione leaves the comma out before the year, and "fifth twenty twenty seven" is then said in one
# breath on one note, like a robot. A comma that is set apart it reads as the pause that was written.
_DATE_COMMA = re.compile(r"\b(" + _MONTH + r"\s+\d{1,2}(?:st|nd|rd|th)?),\s+(?=(?:1[1-9]|2\d)\d\d(?![\d:]))")
# "Tuesday, Jan 5": before a comma some voices drop the end of a short word by an octave and hold it on one low note.
# People say the day and the date together.
_DAY_COMMA = re.compile(r"\b((?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day),\s+(?=(?:the\s+)?(?:" + _MONTH
                        + r"\s+\d{1,2}(?:st|nd|rd|th)?|\d{1,2}(?:st|nd|rd|th)?\s+" + _MONTH + r")(?!\w))")


_SCHEME = re.compile(r"(https?)://")


def _say_scheme(normalizer) -> None:
    """dizione leaves "https://" and "www." out of a web address; here they are read: "HTTPS colon slash slash"."""
    if "_address" in vars(normalizer):  # done already: the Tiny Vanya voices share one normalizer
        return
    from dizione.normalize import _spelled
    address = normalizer._address

    def with_scheme(match):
        scheme = _SCHEME.match(match.group(0))
        start = f" {_spelled(scheme.group(1))} colon slash slash " if scheme else ""
        if re.match(r"(?:https?://)?www\.\w", match.group(0)):
            start += f" {_spelled('www')} dot "
        return start + address(match)

    normalizer._address = with_scheme


#: words that say the number after them is a reference, besides those dizione knows
_REFERENCES = frozenset("isbn issn ean upc gtin imei imsi iccid vin sku iban ssn ein tin pmid".split())


def _say_numbers(normalizer) -> None:
    """dizione reads a bare number of 7 digits or more digit by digit, as a reference; here it is an amount:
    1234567890 is "one billion two hundred ...". Still digit by digit: after words such as "call", "PIN",
    "account" or "ISBN", after a plus sign, with a zero in front, and from 16 digits on (card numbers)."""
    if "_number" in vars(normalizer):
        return
    from dizione.normalize import _before, _identifier, cardinal
    number = normalizer._number

    def amount(match, text):
        value = match.group(0)
        plain = value.replace(",", "")
        if "." not in plain and not plain.startswith("0"):
            if "," in value:
                big = 18 < len(plain) <= 21  # dizione stops at 18, though it has the names up to here
            else:
                big = 7 <= len(plain) <= 15 and _identifier(text, match.start()) is None \
                    and not _REFERENCES.intersection(_before(text, match.start(), 2)) \
                    and not re.search(r"(?:\+|\bplus)\s*$", text[:match.start()])
            if big:
                return f" {cardinal(int(plain))} "
        return number(match, text)

    normalizer._number = amount


#: "Rooms115", "115rooms": a word and a number of three digits or more with no space between, not a code (B737, SHA256, x1000)
_JOINED = re.compile(r"(?<![\w'’./:@-])(?:([^\W\d_]{2,})(\d{3,}(?:,\d{3})*)|(\d{3,})([^\W\d_]{4,}))(?![\w@:/-]|[.,]\w)")
_FUNCTIONS = frozenset("sin cos tan log lg ln exp sha md aes rsa utf win".split())


#: "720p60": lines and frames of a video, not pence
_VIDEO = re.compile(r"\b(\d{3,4}[pi])(?=\d{2,3}\b)")
_ANY_SCHEME = re.compile(r"(?<![^\W_])([A-Za-z]{2,10})://(\S?)")


def _schemes(text: str) -> str:
    """dizione knows only "http://" and "https://" in small letters and with an address after them. "Https://a.com",
    "ftp://a.com" and "https://" alone lost their signs, and the first also its points."""
    def spoken(match):
        scheme, after = match[1].lower(), match[2]
        if scheme in ("http", "https") and after not in ("", "<", ">", '"', "'"):
            return f"{scheme}://{after}"
        return f"{match[1]} colon slash slash {after}"
    return _VIDEO.sub(r"\1 ", _ANY_SCHEME.sub(spoken, text))


#: also with the signs already in words, "https colon slash slash", as the levels of the symbols write them
_QUOTED_ADDRESS = re.compile(r"""(?<=\w )["“”„«»]((?:https?|ftps?|www)\b[^\n"“”„«»]{0,200}|[A-Za-z]{2,10}://[^\s"“”„«»]*"""
                             r"""|[\w.+-]*\w[.@]\w[^\s"“”„«»]*)["“”„«»](?![^\s.,;:!?)])""")


def _apart(text: str, is_word=None) -> str:
    """The number is then an amount, as with a space; dizione reads the digits of a code one by one."""
    def space(match):
        word = match[1] or match[4]
        known = is_word is not None and word.lower() not in _FUNCTIONS and is_word(word.lower())
        if word.isupper() or not (known or len(word) > 3):
            return match[0]
        return f"{match[1]} {match[2]}" if match[1] else f"{match[3]} {match[4]}"
    return _JOINED.sub(space, text)


def _say_formulas(normalizer) -> None:
    """dizione reads "7x" as "seven times" and leaves most signs of a formula out (tvf/formulas.py)."""
    from dizione.normalize import _END, _SPELL
    if "rewrite" in vars(normalizer):  # done already
        return
    formulas.install(normalizer, lambda letter: f"{_SPELL}{letter.upper()}{_END}")
    rewrite = normalizer.rewrite
    normalizer.rewrite = lambda text: rewrite(_apart(_schemes(text), normalizer.is_word))


#: a sound held on, in either alphabet: "brrrr", "тссс"
_DRAWN_OUT = re.compile(r"([fhlmnrszвжзлмнрсфхшщ])\1\1")
#: words without a vowel that are sounds, not letters
_SOUNDS = frozenset("""бр брр гм гр грр дзз кс кш кхм мм пс псс псст пст пф пфф пфт тпр трр тс тсс тц тш тшш фр фрр хм хмм хр хрр чш шш
    br brr grr hm hmm mm pff pfft pst psst sh shh tsk""".split())
_NO_VOWELS = re.compile(r"(?<![\w'’+-])[бвгджзйклмнпрстфхцчшщъь]{2,}(?![\w'’+-])", re.IGNORECASE)
_NO_VOWELS_LATIN = re.compile(r"(?<![\w'’-])(?<!\d\s)[b-df-hj-np-tv-xz]{2,}(?![\w'’-])", re.IGNORECASE)


def _is_sound(word: str) -> bool:
    word = word.lower()
    return word in _SOUNDS or (word != "ссср" and bool(_DRAWN_OUT.search(word)))


def _russian_letters(match) -> str:
    """A normalized Russian word without a vowel ("гкчп", "спб") as the names of its letters."""
    word = match.group()
    return word if _is_sound(word) else " ".join(RUSSIAN_LETTER_NAMES[c] for c in word.lower())


#: the English normalizers in use, each with its own list of chat spellings ("np": no problem)
_chats: list = []
#: of that list, what is read the same with abbreviations "as written": words, not shortened ones
_CHAT_WORDS = frozenset("ok haha hahaha hahahaha hehe pic pics".split())
#: shortened, but pronounced as written: left to the dictionary and the guess
_CHAT_SPELLINGS = frozenset("tho thru cuz coz".split())


def _chat_as_set() -> None:
    """Chat spellings follow Settings > Reading text > Abbreviations: with "as written", "np" and "btw" are letters."""
    for normalizer, full in _chats:
        if _expand_abbreviations:
            chat = full
        else:  # those with a digit or a slash (b4, w/o) are read as any such text
            chat = {key: said if key in _CHAT_WORDS else "*" + key.upper() for key, said in full.items()
                    if key.isalpha() and key not in _CHAT_SPELLINGS}
        normalizer.chat = dict(chat)


def _name_letters(phonemizer) -> None:
    """dizione guesses the sounds of a word it does not know, and names its letters only when it guessed no vowel:
    "xt" was "x t", but "bcdfg" could get a vowel nobody wrote. Here an unknown word written without a vowel is always spelled.
    Drawn-out sounds ("brrrr", "hmmmm") are left to dizione."""
    if "guess" in vars(phonemizer):
        return
    guess = phonemizer.guess

    def spelled_or_guessed(word):
        letters = unicodedata.normalize("NFKD", word.lower())
        if re.fullmatch(r"[b-df-hj-np-tv-xz]{2,}", letters) and not _DRAWN_OUT.search(letters):
            return phonemizer.spell(letters)
        return guess(word)

    phonemizer.guess = spelled_or_guessed

    # not the plural of "http" ("http's") and "ftp"
    phonemizer.normalizer.chat.update((name, f"*{name.upper()}") for name in ("https", "ftps"))
    phonemizer.normalizer.chat["kk"] = "*KK"  # the letters (Kazakh is "kk" too), not "okay"
    _chats.append((phonemizer.normalizer, dict(phonemizer.normalizer.chat)))
    _chat_as_set()

    # dizione takes a letter typed three times for one drawn out, "www" for "w"
    unstretched = phonemizer.normalizer._unstretched
    phonemizer.normalizer._unstretched = lambda word: (
        [] if re.fullmatch(r"([b-df-hj-np-tv-xz])\1+", word) and not _DRAWN_OUT.search(word) else unstretched(word))


# Settings > Reading text > Abbreviations: False reads them as written.
_expand_abbreviations = True


class _English:
    def __init__(self, directory: Path):
        from dizione.symbols import tokenize
        self._phonemizer = lexicon.english_phonemizer(directory)
        self._tokenize = tokenize
        self.use_dictionary(*_extra("en"))
        normalizer = self._phonemizer.normalizer
        expand, dotted = normalizer._abbreviation, normalizer._dotted

        # With the setting "as written", the words dizione writes out for abbreviations (max. -> maximum,
        # e.g. -> for example) are left as they are; titles (Mr, Dr) and "No. 5" have no other reading.
        def abbreviation(match, text):
            when = normalizer.abbreviations.get(match.group(1).lower(), ("",))[0]
            if not _expand_abbreviations and when in ("always", "small"):
                return match.group(0)
            token = match.group(1)
            if token.lower() in ("max", "min") and token[0].isupper():
                # "I met Max." is the name: "Max." is the abbreviation only before a number or a small word
                following = re.match(r"\s*([A-Za-z]+|\d)", text[match.end():])
                if not following or following.group(1)[0].isupper():
                    return match.group(0)
            return expand(match, text)

        def letters(match, text):
            if not _expand_abbreviations and match.group(0).replace(".", "").lower() in ("eg", "ie"):
                return f" {match.group(0).replace('.', ' ')} "
            return dotted(match, text)

        normalizer._abbreviation, normalizer._dotted = abbreviation, letters
        _say_scheme(normalizer)
        _say_numbers(normalizer)
        _say_formulas(normalizer)
        _name_letters(self._phonemizer)

    def use_dictionary(self, dictionary, prefer):
        lexicon.use_english(self._phonemizer, dictionary, prefer)

    def sentences(self, text):
        return split_sentences(text)

    def spell_letter(self, letter):
        phones = self._tokenize([(False, [list(self._phonemizer.spell(letter))]), (True, ".")])
        return list(phones.ids), list(phones.stress)

    def encode(self, sentence):
        try:
            if not _expand_abbreviations:  # dizione always reads it "not applicable"
                sentence = re.sub(r"\b[Nn]/[Aa]\b", "N A", sentence)
            phones = self._tokenize(self._phonemizer.pieces(_finish_english(sentence)))
        except ValueError as error:
            raise NothingToSay() from error
        if not any(phones.ids[1:-1]):
            raise NothingToSay()
        return list(phones.ids), list(phones.stress)


class _Russian:
    def __init__(self):
        from tiny_voca_ru.frontend import (NothingToPronounce, ensure_terminal_punctuation, normalize, phonemize,
                                           split_sentences as split)
        self._nothing, self._finish, self._normalize, self._phonemize, self._split = (
            NothingToPronounce, ensure_terminal_punctuation, normalize, phonemize, split)
        import sys
        self._rules = sys.modules["tiny_voca_ru.frontend.normalize"]
        _russian_abbreviations(self._rules)
        self._stress = lexicon.russian_stress()
        self.use_dictionary(*_extra("ru"))

    def _latin_letters(self, match):
        """A Latin word without a vowel in capitals, which the Russian front end spells: "xt" is "икс ти", not "кст".
        Words it knows ("km", "www") stay."""
        word = match.group()
        if _is_sound(word) or re.search("[аеёиоуыэюя]", self._normalize(word)):
            return word
        return " ".join(word[i:i + 5].upper() for i in range(0, len(word), 5))  # it spells no more than six at once

    def use_dictionary(self, dictionary, prefer):
        lexicon.use_russian(self._stress, dictionary, prefer)

    def sentences(self, text):
        from . import russian_written
        out = []
        goes_on = text.rstrip().endswith(russian_written.GOES_ON)
        text = russian_written.beside_digits(russian_written.tidy(text.replace(russian_written.GOES_ON, ""), _expand_abbreviations))
        if not _expand_abbreviations:
            text = russian_written.written(text, self._rules.romans)
        parts = self._split(self._finish(text))
        for n, raw in enumerate(parts, 1):
            try:
                normalized = self._normalize(_NO_VOWELS_LATIN.sub(self._latin_letters, raw))
            except Exception:
                normalized = raw
            out.extend(self._split(russian_written.lone_letters(_NO_VOWELS.sub(_russian_letters, normalized), goes_on and n == len(parts))))
        return [s for s in out if s.strip()]

    def encode(self, sentence):
        try:
            phones = self._phonemize(sentence, stress=self._stress, normalize="none")
        except (self._nothing, ValueError) as error:
            raise NothingToSay() from error
        return list(phones.ids), list(phones.stress)


class _RussianVoca(_Russian):
    """The same for the voices of voca-ru, which have the sounds of eSpeak NG (voca_ru.py)."""
    def encode(self, sentence):
        from tiny_voca_ru.frontend import accentuate
        from . import voca_ru
        try:
            ids, stress = voca_ru.phonemize(accentuate(sentence, self._stress, "none"))
        except (self._nothing, ValueError) as error:
            raise NothingToSay() from error
        return ids, stress


class _RussianSmall(_Russian):
    """The same for the voices of small_tts (small_ru.py)."""
    def encode(self, sentence):
        from tiny_voca_ru.frontend import accentuate
        from . import small_ru
        try:
            ids, stress = small_ru.phonemize(accentuate(sentence, self._stress, "none"))
        except (self._nothing, ValueError) as error:
            raise NothingToSay() from error
        return ids, stress


class _Kazakh:
    """Kazakh voices use the 61 symbols of tiny-voca-ru with phones of their own (kazakh.py)."""
    def __init__(self):
        from . import kazakh
        self._kazakh = kazakh

    def sentences(self, text):
        return split_sentences(text)

    def spell_letter(self, letter):
        return self.encode(self._kazakh.LETTER_NAMES[letter])

    def encode(self, sentence):
        try:
            phones = self._kazakh.phonemize(self._kazakh.finish(sentence))
        except ValueError as error:  # tiny_voca_ru's NothingToPronounce
            raise NothingToSay() from error
        return list(phones.ids), list(phones.stress)


class _Vanya:
    def __init__(self, config: Path):
        from tiny_vanya.segments import shorter, utterances
        from tiny_vanya.text import BILINGUAL_FRONTEND, NothingToPronounce, frontend_fingerprint, phonemize
        data = json.loads(config.read_text(encoding="utf-8"))
        self._pronunciations = data.get("pronunciations")
        self._name = data["frontend"]
        if data["frontend_fingerprint"] != frontend_fingerprint(self._pronunciations, self._name):
            raise RuntimeError("Tiny Vanya: the text front end does not match the model")
        if self._name == BILINGUAL_FRONTEND:  # its English is read by a dizione of its own
            from tiny_vanya.bilingual import _english_backend
            _say_scheme(_english_backend()[0].normalizer)
            _say_numbers(_english_backend()[0].normalizer)
            _say_formulas(_english_backend()[0].normalizer)
            _name_letters(_english_backend()[0])
        self._nothing, self._phonemize, self._utterances, self.shorter = (
            NothingToPronounce, phonemize, utterances, shorter)
        import sys
        from tiny_voca_ru.frontend import normalize, split_sentences as split
        self._normalize, self._split = normalize, split
        _russian_abbreviations(sys.modules["tiny_voca_ru.frontend.normalize"])

    def sentences(self, text):
        from . import russian_written
        text = russian_written.tidy(text, _expand_abbreviations)
        if not _expand_abbreviations:
            text = russian_written.written(text)
        # "+" before a letter marks its stress here; before a number it is a word
        text = re.sub(r"\+(?=\d)", "плюс ", text)
        if re.search(r"\d", text) and not re.search("[A-Za-z]", text):
            # this front end reads "5-й" as "пять и краткое" and "5 000" as "пять ноль ноль ноль"; that of tiny-voca-ru knows them
            text = " ".join(self._numbers(part) if re.search(r"\d", part) else part for part in self._split(text))
        return self._utterances(text)

    def _numbers(self, text):
        try:
            return self._normalize(text)
        except Exception:
            return text

    def encode(self, sentence):
        try:
            phones = self._phonemize(sentence, pronunciations=self._pronunciations, frontend_name=self._name)
        except (self._nothing, ValueError) as error:
            raise NothingToSay() from error
        # phones.unknown: sounds the model has no symbol for; only they are left out, not the sentence
        return list(phones.ids), list(phones.stress)


class _Fork:
    def __init__(self, folder: str, config: Path | None):
        from . import frontends
        text = frontends.load(folder)
        fingerprint, module = _fork_inventory(folder, text)
        data = json.loads(config.read_text(encoding="utf-8")) if config and config.exists() else {}
        if not _fits(folder, text, fingerprint, module, data):
            raise RuntimeError(f"the {folder} text front end does not match its model")
        if hasattr(text, "prepare"):  # its reading model, from the package that comes with the voice
            text.prepare(_voices)
        if hasattr(text, "use_english"):  # it reads English words with the English front end
            text.use_english(_frontend("en", None))
        if hasattr(text, "expand"):
            text.expand(_expand_abbreviations)
        self.letters = getattr(text, "LETTERS", {})
        self._spell = getattr(text, "spell", None)
        self._in_full = getattr(text, "in_full", None)
        self._sentences = getattr(text, "sentences", None)
        self.most = getattr(text, "MOST", MAX_TOKENS)
        if hasattr(text, "shorter"):
            self.shorter = text.shorter
        if folder in ("ur", "ur_v2"):
            from . import arabic
            self.letters = arabic.URDU
        self._phonemize = module.phonemize
        self._nothing = text.NothingToPronounce
        self._finish = _finish_english if FORK_LANGUAGES[folder] == "en" else str.strip if folder == "th" else _finish
        if data.get("spoken"):  # the voice learned other spellings of some words
            self._finish = lambda s: text.spoken(s.strip())
        if folder in ("ar", "ar_sa", "ar_lv", "ar_cs"):
            # The diacritizer's models come with the ar-diacritizer package (never downloaded by CATT itself).
            from catt_tashkeel import CATTEncoderDecoder
            models = _voices / "ar-diacritizer"
            text.af._diacritizer = CATTEncoderDecoder(encoder_path=str(models / "encoder.onnx"),
                                                      decoder_path=str(models / "decoder.onnx"))
            # As the model card says: phonemize(expand_numbers(text)); Arabic marks its own ends (؟ ،).
            import importlib
            numbers = importlib.import_module(text.__package__ + ".numbers")
            self._finish = lambda s: numbers.expand_numbers(s.strip())
            if folder != "ar":  # these write numbers out themselves, but for those of English names, and read English words
                self._finish = str.strip
                english = _frontend("en", None)._phonemizer
                text._dizione = lambda: english
            from . import arabic
            catt = text.af._diacritizer
            guess = getattr(text.af.diacritize, "guess", text.af.diacritize)
            text.af.diacritize = arabic.written_marks(catt, guess)
            text.af.diacritize.guess = guess  # the module is shared by the Arabic voices
            self._spell = arabic.speller(text)

    def sentences(self, text):
        if self._sentences:
            return self._sentences(text)
        # Belarusian: "г. Мінск" in full first, or its stop would end a sentence
        return split_sentences(self._in_full(text) if self._in_full else text)

    def spell_character(self, character):
        """[ids, stress] of the character's name where the front end knows it, else None (read as text)."""
        if self._spell is not None:
            phones = self._spell(character)
            return phones and [list(phones.ids), list(phones.stress)]
        name = self.letters.get(character.lower())
        return name and list(self.encode(name))

    def encode(self, sentence):
        try:
            phones = self._phonemize(self._finish(sentence))
        except (self._nothing, ValueError, KeyError) as error:
            raise NothingToSay() from error
        return list(phones.ids), list(phones.stress)


def _fork_inventory(folder, text):
    if folder == "nl":  # the Dutch front end keeps its inventory in a module of its own
        return text.frontend_fingerprint("nl-NL"), text.inventory("nl-NL")
    return text.frontend_fingerprint(), text


def _fits(folder, text, fingerprint, module, data) -> bool:
    """Is `data` (a model.json) of a model for this front end? Where the project publishes no fingerprint
    (Swahili, Vietnamese, Korean, Japanese, Malayalam, Clarvia, Kartoffel), or that of an older version (tiny-broca), the symbols decide; the catalog pins those files by SHA-256 anyway."""
    own = data.get("frontend")
    known = data.get("frontend_fingerprint") or (own.get("fingerprint") if isinstance(own, dict) else None)
    if known and known != fingerprint and known not in getattr(text, "ACCEPTED", ()):
        return False
    if not known and folder not in ("ne", "ne_bi", "sw", "vi", "ko", "ja", "ja_ms", "ml", "tr_cl", "pt_bc", "de_kf", "de_er", "zh_po", "en_au", "en_em", "es_au", "pt_au"):
        return False
    symbols = _symbols(data)
    return symbols is None or list(module.SYMBOLS) == symbols


def _symbols(data) -> list | None:
    """The symbols a model.json names, in their order: a list of its own, that of its front end, or the vocabulary."""
    frontend = data.get("frontend")
    symbols = data.get("symbols") or (frontend.get("symbols") if isinstance(frontend, dict) else None) or data.get("vocab")
    return list(symbols) if symbols else None


def set_dictionary(directory: str) -> None:
    """Where the English pronunciation dictionary (package en-phonemizer) is."""
    global _dictionary, _voices
    _dictionary = Path(directory)
    _voices = Path(directory).parent.parent


def _extra(language: str):
    """(the extra dictionaries chosen for `language` with pronunciations for its front end, as one, or None; prefer them)."""
    choice = [(path, prefer) for path, kind, prefer in _dictionary_choice.get(language, ()) if not kind]
    if not choice:
        return None, False
    found = [_opened(path) for path, _ in choice]
    return found[0] if len(found) == 1 else lexicon.Several(found), choice[0][1]


def _opened(path: str) -> lexicon.Dictionary:
    dictionary = _open_dictionaries.get(path)
    if dictionary is None:
        dictionary = _open_dictionaries[path] = lexicon.Dictionary(path)
    return dictionary


def _respelled(text: str, language: str, kind: str) -> str:
    """`text` with the words that the respelling dictionaries of the language have (respell.py)."""
    if not any(how == "respell" for _, how, _ in _dictionary_choice.get(language, ())):
        return text
    speller = _spellers.get(language)
    if speller is None:
        speller = _spellers[language] = respell.Speller([_opened(path) for path, how, _ in _dictionary_choice[language] if how == "respell"])
    return speller.spell(text, kind.removeprefix("fork:"))


def set_abbreviations(expand: bool) -> None:
    """Settings > Reading text > Abbreviations: read them in full (True) or as written (False).
    English: dizione's abbreviation list; Russian: tiny-voca-ru's (т.е., и т.д., проф.)."""
    global _expand_abbreviations
    with _lock:
        if bool(expand) == _expand_abbreviations:
            return
        _expand_abbreviations = bool(expand)
        import sys
        russian = sys.modules.get("tiny_voca_ru.frontend.normalize")
        if russian is not None:
            _russian_abbreviations(russian)
        _chat_as_set()
        from . import frontends
        for module in frontends.loaded():
            if hasattr(module, "expand"):
                module.expand(_expand_abbreviations)
        for key in ("en",):
            frontend = _frontends.get(key)
            if frontend is not None:
                frontend._phonemizer._cache = {}


def _russian_abbreviations(module) -> None:
    """tiny-voca-ru runs its passes by name, with tables of its own: "as written" swaps those for abbreviations."""
    from . import russian_written
    russian_written.install(module, _expand_abbreviations)


def set_formulas(on: bool) -> None:
    """Settings > Reading text > Improved math reading: formulas as they are said, or as dizione reads them."""
    with _lock:
        formulas.on = bool(on)


def say_formulas(text: str, language: str = "en") -> str:
    say = formulas.said if language == "en" else lambda line: math_words.said(line, language)
    # "x =" and "+ y", whose numbers are read by another voice: a formula only with a number in their place
    power = _POWER.search(text) if language in _TO_THE_POWER else None
    if power:
        squared, words = _TO_THE_POWER[language]
        return say(text[:power.start(1)] + "^2").rstrip().removesuffix(squared).rstrip() + " " + words
    first, last = _SIGN_FIRST.match(text), _SIGN_LAST.search(text)
    if not first and not last:
        return say(text)
    if last:
        text = text.rstrip()
        text = f"{text[:-1].rstrip()} {text[-1]}"
    said = say(("1 " if first else "") + text.strip() + (" 1" if last else "")).strip()
    if first and not said.startswith("1 ") or last and not said.endswith(" 1"):
        return say(text)
    return said[2 if first else 0:len(said) - 2 if last else None].strip()


_TERM = r"(?<![^\W_])[A-Za-zхуХУ][²³⁴ⁿ)]*"
_POWER = re.compile(_TERM + r"(\^)\s*$")
_TO_THE_POWER = {"en": ("squared", "to the power of"), "ru": ("в квадрате", "в степени")}
_SIGN_FIRST = re.compile(r"\s*(?:[+−*/=<>≤≥≠≈×÷]|-(?=\s*[xyzхуn]))\s*[(]*[A-Za-zхуХУ](?![^\W\d_])")
_SIGN_LAST = re.compile(_TERM + r"\s*(?:[+−*/=<>≤≥≠≈×÷]|(?<=[a-zху²³⁴ⁿ)])-|(?<=\s)-)\s*$")


def set_dictionaries(choices: str) -> None:
    """The extra pronunciation dictionaries, as JSON: {"en": [{"path": ..., "kind": "", "prefer": false}, ...], "ru": ...}, the
    default one of a language first, the others for the words it lacks; a language left out (or the setting off) reads with its built-in dictionary only."""
    global _dictionary_choice
    data = json.loads(choices)
    wanted = {lang: [(str(c["path"]), str(c.get("kind") or ""), bool(c.get("prefer"))) for c in of] for lang, of in data.items() if of}
    with _lock:
        if wanted == _dictionary_choice:
            return
        _dictionary_choice = wanted
        _spellers.clear()
        used = {c[0] for of in wanted.values() for c in of}
        for path in [p for p in _open_dictionaries if p not in used]:
            _open_dictionaries.pop(path).close()
        for key, language in (("en", "en"), ("ru", "ru"), ("ru-voca", "ru"), ("ru-small", "ru")):
            frontend = _frontends.get(key)
            if frontend is not None:
                frontend.use_dictionary(*_extra(language))


def _frontend(kind: str, config: str | None):
    key = kind if kind in ("en", "ru", "kk") else f"{kind}|{config}"
    if kind == "ru" and _voca_sounds(config):
        key = "ru-voca"
    if kind == "ru" and _small_sounds(config):
        key = "ru-small"
    frontend = _frontends.get(key)
    if frontend is None:
        if kind == "en":
            frontend = _English(_dictionary)
        elif kind == "ru":
            frontend = {"ru-voca": _RussianVoca, "ru-small": _RussianSmall}.get(key, _Russian)()
        elif kind == "kk":
            frontend = _Kazakh()
        elif kind == "vanya":
            frontend = _Vanya(Path(config))
        elif kind.startswith("fork:"):
            frontend = _Fork(kind[5:], Path(config) if config else None)
        else:
            raise ValueError(f"unknown front end {kind}")
        _frontends[key] = frontend
    return frontend


def load(kind: str, config: str | None = None) -> None:
    with _lock:
        _frontend(kind, config)


def sentences(kind: str, config: str | None, text: str) -> list[str]:
    """The front end's own sentences of `text` (Russian: also with numbers etc. written out)."""
    with _lock:
        return _frontend(kind, config).sentences(text)


#: the digits a language's front end knows besides 0-9; those of other scripts are left out by most front ends
_OWN_DIGITS = {"ar": "٠۰", "fa": "٠۰", "ur": "٠۰", "hi": "०", "gu": "૦", "te": "౦", "bn": "০", "ml": "൦", "ne": "०"}
#: the longest number a front end has words for; a longer one gives no sound at all
_LONGEST_NUMBER = {"tr": 15, "ur": 13}


def _plain_digits(text: str, language: str) -> str:
    """Digits of other scripts as 0-9, and numbers too long for the front end digit by digit."""
    if not text.isascii():
        own = [ord(zero) for zero in _OWN_DIGITS.get(language, "")]
        text = re.sub(r"[^\W\D]", lambda m: m.group() if m.group().isascii() or any(0 <= ord(m.group()) - z < 10 for z in own)
                      else str(int(m.group())), text)
    longest = _LONGEST_NUMBER.get(language)
    if longest:
        text = re.sub(r"\d{%d,}" % (longest + 1), lambda m: " ".join(m.group()), text)
    return text


def encode(kind: str, config: str | None, text: str, language: str, whole: bool,
           character_mode: bool = False) -> list:
    """`text` as model inputs: a list of [ids, stress] pairs, each short enough for the model.
    whole=False: one or more per sentence; whole=True: the sentences are joined first, so the text is
    read in as few pieces as the model allows."""
    units = _encode(kind, config, text, language, whole, character_mode)
    if kind == "en" and _own_sounds(config):
        from . import pocket
        units = [pocket.convert(*unit) for unit in units]
    if kind == "en" and _swallows(config):
        stripped = text.strip().rstrip(".")
        units = [_in_company(*unit, len(stripped) == 1 and stripped.isalpha()) for unit in units]
    return units


@functools.lru_cache(maxsize=None)
def _swallows(config: str | None) -> bool:
    """Is it the English voice of Sakhiya, which swallows the beginning of what it says?"""
    return bool(config) and json.loads(Path(config).read_text(encoding="utf-8")).get("arch") == "sakhiya-laya-en"


@functools.lru_cache(maxsize=None)
def _company(words: str) -> tuple:
    with _lock:
        ids, stress = _frontend("en", None).encode(words)
    return tuple(ids[1:-1]), tuple(level + 4 for level in stress[1:-1])


def _in_company(ids, stress, letter: bool) -> list:
    """The same with words before it that are made and cut away, as the author's program does it. See frontends/ne/adapter.py for the marks."""
    space, stop, last = 3, 6, 16
    few = ids.count(space) < 2
    before, levels = _company("the letter." if letter else "the word." if few else "the word,")
    end = ([stop], [4]) if few and not 5 <= ids[-2] <= last else ([], [])
    return [[ids[0], *before, *ids[1:-1], *end[0], ids[-1]], [0, *levels, *(level + 8 * letter for level in stress[1:-1]), *end[1], 0]]


def _encode(kind, config, text, language, whole, character_mode) -> list:
    with _lock:
        frontend = _frontend(kind, config)
        text = _plain_digits(text, language)
        goes_on = text.rstrip().endswith("\u2060")
        if not (language == "ru" and isinstance(frontend, _Russian)):  # only its lone letters need to know that another voice goes on
            text = text.replace("\u2060", "")
        stripped = text.replace("\u2060", "").strip()
        # 'the "https://" part': some voices stop before the quoted address, as if a new sentence began there
        text = _QUOTED_ADDRESS.sub(r"\1", text)
        if len(stripped) > 1 and not character_mode:
            text = _respelled(text, language, kind)
        if language != "en":  # user_name: read as two words; most front ends leave the whole word out
            text = re.sub(r"_+", " ", text)
            if language not in ("zh", "ja", "th"):  # written without spaces
                text = _apart(text)
        # "С." and "б)" too, as pieces of their own: the bare consonant is a click that nobody hears
        alone = stripped.rstrip(".)").lower()
        if language == "ru":
            text = text.translate(_RUSSIAN_NEAREST)
            text = text if goes_on else RUSSIAN_LETTER_NAMES.get(alone, text)
        if kind == "kk" and alone in frontend._kazakh.LETTER_NAMES:
            return [list(frontend.spell_letter(alone))]
        if (len(stripped) == 1 or language == "ar" and len(alone) == 1) and isinstance(frontend, _Fork):
            named = frontend.spell_character(stripped if len(stripped) == 1 else alone)
            if named:
                return [named]
        if language in ("ar", "fa", "ur") and isinstance(frontend, _Fork) and _MARKED.fullmatch(stripped):
            # a letter with its vowel marks, or marks alone
            return [unit for c in stripped for unit in [frontend.spell_character(c) or _bare(frontend, c)] if unit]
        letter = stripped.rstrip(".")
        if (kind == "en" and len(letter) == 1 and letter.isascii() and letter.isalpha()
                and (character_mode or letter.lower() not in ("a", "i"))):
            return [list(frontend.spell_letter(letter))]
        parts = frontend.sentences(text)
        if whole and len(parts) > 1:
            parts = [" ".join(parts)]
        if language == "ar":
            parts = [short for part in parts for short in _short(part)]
        units = []
        for part in parts:
            units.extend(_fitting(frontend, part))
        return [_plain_marks(*unit) for unit in units] if kind == "en" and _knows_few_marks(config) else units


@functools.lru_cache(maxsize=None)
def _knows_few_marks(config: str | None) -> bool:
    """Was the English model trained without quotation marks, brackets, dashes and ellipses (Fraunhofer's)?"""
    return bool(config) and json.loads(Path(config).read_text(encoding="utf-8")).get("marks") == ",.?!;:"


@functools.lru_cache(maxsize=None)
def _voca_sounds(config: str | None) -> bool:
    """Has the Russian model the sounds of tvf/voca_ru.py?"""
    return bool(config) and json.loads(Path(config).read_text(encoding="utf-8")).get("frontend") == "voca-ru-text"


@functools.lru_cache(maxsize=None)
def _small_sounds(config: str | None) -> bool:
    """Is it the model of small_tts (tvf/small_ru.py)?"""
    return bool(config) and json.loads(Path(config).read_text(encoding="utf-8")).get("frontend") == "small_tts"


@functools.lru_cache(maxsize=None)
def _own_sounds(config: str | None) -> bool:
    """Has the English model the sounds of tvf/pocket.py?"""
    return bool(config) and json.loads(Path(config).read_text(encoding="utf-8")).get("sounds") == "pocket"


def _plain_marks(ids, stress) -> list:
    """English inputs with the first six marks only: a bracket or a dash is a comma, an ellipsis a full stop, quotation marks are nothing."""
    space, comma, stop, last = 3, 5, 6, 10  # places in the 76 symbols: marks are 5-16, sounds follow
    out = [(ids[0], 0)]
    for token, level in zip(ids[1:], stress[1:]):
        before = out[-1][0]
        if last < token < 17:
            token = {13: comma, 14: comma, 15: comma, 16: stop}.get(token, space)
            if len(out) == 1 or before <= last and (token != stop or before not in (space, comma)):
                continue  # nothing was said yet, or there is a mark
        if token == space and before <= last:
            continue
        if before == space and token <= last or before == comma and comma < token <= last:
            out.pop()
        out.append((token, level))
    return [[token for token, _ in out], [level for _, level in out]]


_MARKED = re.compile("[\u0621-\u064a\u066e-\u06d3]?[\u064b-\u0655\u0670]{1,4}")


def _bare(frontend, character: str):
    try:
        return list(frontend.encode(character))
    except NothingToSay:
        return None


def _short(text: str, most: int = 400) -> list[str]:
    """`text` in parts of at most `most` letters. More never fits the model, and the program that adds the
    Arabic vowels takes many times longer over it, only for the result to be thrown away."""
    if len(text) <= most:
        return [text]
    return [short for part in _halves(text) for short in _short(part, most)]


def _fitting(frontend, text: str) -> list:
    """Model inputs for all of `text`. Where the front end cannot read it, it is read in smaller parts, so
    that at most a word it has no sounds for is left out, never the sentence around it."""
    try:
        ids, stress = frontend.encode(text)
    except NothingToSay:
        return _parts(frontend, text) if _sayable(text) else []
    except Exception:  # a front end that stumbles over one word
        units = _parts(frontend, text)
        if not units:
            raise
        return units
    if len(ids) <= getattr(frontend, "most", MAX_TOKENS):
        return [[ids, stress]]
    out, parts = [], frontend.shorter(text) if hasattr(frontend, "shorter") else None
    if not parts and len(ids) <= MAX_TOKENS:
        return [[ids, stress]]
    for part in parts or _halves(text):
        out.extend(_fitting(frontend, part))
    return out


def _sayable(text: str) -> bool:
    return any(c.isalnum() for c in text)


def _parts(frontend, text: str) -> list:
    """`text` again, word by word where needed; a word that gives no sound ("xD") letter by letter."""
    words = text.split()
    halves = None
    if len(words) > 1:
        middle = len(words) // 2
        halves = (" ".join(words[:middle]), " ".join(words[middle:]))
    elif len(text) > 40:  # one "word" of hundreds of digits or letters is more than some programs can take
        halves = (text[:len(text) // 2], text[len(text) // 2:])
    if halves:
        out, failure = [], None
        for part in halves:
            try:
                out.extend(_fitting(frontend, part))
            except Exception as error:
                failure = error
        if failure is not None and not out:
            raise failure
        return out
    letters = [c for c in text if c.isalnum()]
    if 1 < len(letters) <= 12:
        try:
            ids, stress = frontend.encode(" ".join(letters))
            return [[ids, stress]] if len(ids) <= MAX_TOKENS else []
        except Exception:
            pass
    return []


def unread(kind: str, config: str | None, words: list, language: str) -> list:
    """Those of `words` (of another alphabet than the voice's) that the front end has no sounds for."""
    with _lock:
        frontend = _frontend(kind, config)
        out = []
        for word in words:
            word = _respelled(asked := str(word), language, kind)
            try:
                ids, _ = frontend.encode(word.translate(_RUSSIAN_NEAREST) if language == "ru" else word)
                silent = not any(ids[1:-1])
            except Exception:
                silent = True
            if silent:
                out.append(asked)
        return out


def detect(config: str) -> str | None:
    """The front end a model (its model.json) was trained with, or None if the app has none for it:
    "en" (dizione), "kk" (named in model.json: its symbols are the Russian ones), "ru" (tiny-voca-ru: 61 symbols,
    no front end named), or "fork:<folder>"."""
    data = json.loads(Path(config).read_text(encoding="utf-8"))
    if data.get("frontend") == "dizione":
        return "en"
    if str(data.get("arch", "")).startswith("sakhiya-laya"):  # these name no front end, and two of them have 61 symbols too
        from . import frontends
        symbols = list(data.get("symbols", []))
        if data["arch"] == "sakhiya-laya-en":  # not _swallows: every zip is unpacked to the same place
            from dizione.symbols import SYMBOLS
            return "en" if symbols == list(SYMBOLS) else None
        return next(("fork:" + folder for folder in ("ne", "ne_bi") if list(frontends.load(folder).SYMBOLS) == symbols), None)
    if data.get("frontend") == "voca-ru-text":
        from .voca_ru import SYMBOLS
        return "ru" if list(data.get("symbols", [])) == list(SYMBOLS) else None
    if data.get("frontend") == "kk":
        from .kazakh import SYMBOLS
        return "kk" if list(data.get("symbols", [])) == list(SYMBOLS) else None
    fingerprint = data.get("frontend_fingerprint")
    if fingerprint:
        from . import frontends
        for folder in frontends.FORKS:
            try:
                with _lock:
                    text = frontends.load(folder)
                    known, module = _fork_inventory(folder, text)
                if ((known == fingerprint or fingerprint in getattr(text, "ACCEPTED", ()))
                        and list(module.SYMBOLS) == _symbols(data)):
                    return "fork:" + folder
            except Exception:
                continue
    if not fingerprint and len(data.get("symbols", [])) == 61:
        return "ru"
    return None


FORK_LANGUAGES = {"ne": "ne", "ne_bi": "ne", "zh_mi": "zh", "ml_ja": "ml", "id": "id", "th": "th", "zh_cz": "zh", "uz_ga": "uz", "sr": "sr", "es_sm": "es", "fr_sm": "fr", "de_sm": "de", "ar_sm": "ar", "zh_sm": "zh", "en_au": "en", "en_em": "en", "es_au": "es", "pt_au": "pt", "ar_hd": "ar", "es_mx": "es", "zh_yq": "zh", "es_la": "es", "es_lt": "es", "bn_sh": "bn", "zh_mx": "zh", "ar_hb": "ar", "bn_ha": "bn", "gu_ha": "gu", "hi_ha": "hi", "ml_ha": "ml", "bg": "bg", "fi": "fi", "ar_jt": "ar", "zh_fx": "zh", "zh_po": "zh", "ur_ro": "ur", "ur_v2": "ur", "nl_dm": "nl", "da": "da", "arz": "ar", "ja_ga": "ja", "ja_ms": "ja", "ja_ch": "ja", "ar_cs": "ar", "es_al": "es", "zh_so": "zh", "zh_wa": "zh", "zh_al": "zh",
                  "ar_ab": "ar", "de_er": "de", "tr_ze": "tr", "it_lc": "it", "de_ap": "de", "de_at": "de", "de_fr": "de", "ckb": "ckb", "ku": "ku", "fr": "fr", "es": "es", "nl": "nl", "tr": "tr", "si": "si", "lg": "lg", "ar": "ar",
                  "ar_sa": "ar", "ar_lv": "ar", "es_mv": "es", "fr_ym": "fr", "tr_cl": "tr", "pt_br": "pt", "pt_bc": "pt", "pt_sf": "pt", "pt_pt": "pt", "de_kf": "de", "fa_od": "fa", "uz_na": "uz",
                  **{x: x for x in ("de", "it", "gu", "mg", "he", "zh", "sw", "fa", "vi", "ko", "ja", "uz",
                                                                  "ur", "el", "hi", "te", "pl", "bn", "sa", "ml", "be", "ta", "kn", "mr", "pa", "or", "sd", "mni")}}
