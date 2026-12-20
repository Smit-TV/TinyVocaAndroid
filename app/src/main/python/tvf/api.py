"""Tiny Voca Fast for Android: text -> model input, for the app's Kotlin engine.

The front ends are those of the Tiny Voca Fast add-on (engine.py), unchanged in what they produce:
dizione for English, tiny-voca-ru for Russian, Tiny Vanya's own, and the model projects' own text.py
for the other languages (tvf/frontends). The Kotlin side runs the ONNX model and shapes the audio.

kind: "en", "ru", "vanya" or "fork:<folder>"; config: the package's model.json (or None)."""
from __future__ import annotations

import json
import re
import threading
from pathlib import Path

from . import lexicon

MAX_TOKENS = 500  # the models take 512 tokens with the start and end tokens; keep a margin
_SENTENCE = re.compile(r"(?<=[.!?…؟])\s+")
_CLAUSE = re.compile(r"(?<=[,;:—])\s+")
_TERMINAL = ".!?…,;:"
_lock = threading.Lock()
_frontends: dict[str, object] = {}
_dictionary: Path | None = None
_voices: Path | None = None  # the installed packages (for the Arabic diacritizer)
# Settings > Pronunciation dictionaries: language -> (path of the .tvd file, prefer it to the built-in one)
_dictionary_choice: dict[str, tuple[str, bool]] = {}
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
        return []
    middle = (len(words) + 1) // 2
    return [" ".join(words[:middle]), " ".join(words[middle:])]


def _finish(text: str) -> str:
    text = text.strip()
    return text if text[-1] in _TERMINAL else text + "."  # without it the last word is cut short


def _finish_english(text: str) -> str:
    """As _finish, but the stop is set apart: dizione reads a word written with a stop as an
    abbreviation ("Max." is "maximum"), and this stop was not written."""
    text = text.strip()
    return text if text[-1] in _TERMINAL else text + " ."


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

    def use_dictionary(self, dictionary, prefer):
        lexicon.use_english(self._phonemizer, dictionary, prefer)

    def sentences(self, text):
        return split_sentences(text)

    def spell_letter(self, letter):
        phones = self._tokenize([(False, [list(self._phonemizer.spell(letter))]), (True, ".")])
        return list(phones.ids), list(phones.stress)

    def encode(self, sentence):
        try:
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
        _russian_abbreviations(sys.modules["tiny_voca_ru.frontend.normalize"])
        self._stress = lexicon.russian_stress()
        self.use_dictionary(*_extra("ru"))

    def use_dictionary(self, dictionary, prefer):
        lexicon.use_russian(self._stress, dictionary, prefer)

    def sentences(self, text):
        out = []
        for raw in self._split(self._finish(text)):
            try:
                normalized = self._normalize(raw)
            except Exception:
                normalized = raw
            out.extend(self._split(normalized))
        return [s for s in out if s.strip()]

    def encode(self, sentence):
        try:
            phones = self._phonemize(sentence, stress=self._stress, normalize="none")
        except (self._nothing, ValueError) as error:
            raise NothingToSay() from error
        return list(phones.ids), list(phones.stress)


class _Vanya:
    def __init__(self, config: Path):
        from tiny_vanya.segments import shorter, utterances
        from tiny_vanya.text import NothingToPronounce, frontend_fingerprint, phonemize
        data = json.loads(config.read_text(encoding="utf-8"))
        self._pronunciations = data.get("pronunciations")
        self._name = data["frontend"]
        if data["frontend_fingerprint"] != frontend_fingerprint(self._pronunciations, self._name):
            raise RuntimeError("Tiny Vanya: the text front end does not match the model")
        self._nothing, self._phonemize, self._utterances, self.shorter = (
            NothingToPronounce, phonemize, utterances, shorter)

    def sentences(self, text):
        return self._utterances(text)

    def encode(self, sentence):
        try:
            phones = self._phonemize(sentence, pronunciations=self._pronunciations, frontend_name=self._name)
        except (self._nothing, ValueError) as error:
            raise NothingToSay() from error
        if phones.unknown:
            raise NothingToSay()
        return list(phones.ids), list(phones.stress)


class _Fork:
    def __init__(self, folder: str, config: Path):
        from . import frontends
        text = frontends.load(folder)
        fingerprint, module = _fork_inventory(folder, text)
        data = json.loads(config.read_text(encoding="utf-8"))
        if data.get("frontend_fingerprint") != fingerprint or list(module.SYMBOLS) != list(data["symbols"]):
            raise RuntimeError(f"the {folder} text front end does not match its model")
        self._phonemize = module.phonemize
        self._nothing = text.NothingToPronounce
        self._finish = _finish
        if folder == "ar":
            # The diacritizer's models come with the ar-diacritizer package (never downloaded by CATT itself).
            from catt_tashkeel import CATTEncoderDecoder
            models = _voices / "ar-diacritizer"
            text.af._diacritizer = CATTEncoderDecoder(encoder_path=str(models / "encoder.onnx"),
                                                      decoder_path=str(models / "decoder.onnx"))
            # As the model card says: phonemize(expand_numbers(text)); Arabic marks its own ends (؟ ،).
            import importlib
            numbers = importlib.import_module(text.__package__ + ".numbers")
            self._finish = lambda s: numbers.expand_numbers(s.strip())

    def sentences(self, text):
        return split_sentences(text)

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


def set_dictionary(directory: str) -> None:
    """Where the English pronunciation dictionary (package en-phonemizer) is."""
    global _dictionary, _voices
    _dictionary = Path(directory)
    _voices = Path(directory).parent.parent


def _extra(language: str):
    """(the extra dictionary chosen for `language` or None, prefer it)."""
    choice = _dictionary_choice.get(language)
    if not choice:
        return None, False
    path, prefer = choice
    dictionary = _open_dictionaries.get(path)
    if dictionary is None:
        dictionary = _open_dictionaries[path] = lexicon.Dictionary(path)
    return dictionary, prefer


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
        for key in ("en",):
            frontend = _frontends.get(key)
            if frontend is not None:
                frontend._phonemizer._cache = {}


def _russian_abbreviations(module) -> None:
    """tiny-voca-ru runs its passes by name: "as written" swaps its abbreviation pass for none."""
    if not hasattr(module, "_tvf_abbreviations"):
        module._tvf_abbreviations = module.abbreviations
    module.abbreviations = module._tvf_abbreviations if _expand_abbreviations else (lambda text: text)


def set_dictionaries(choices: str) -> None:
    """The extra pronunciation dictionaries, as JSON: {"en": {"path": ..., "prefer": false}, "ru": ...};
    a language left out (or the setting off) reads with its built-in dictionary only."""
    global _dictionary_choice
    data = json.loads(choices)
    wanted = {lang: (str(c["path"]), bool(c.get("prefer"))) for lang, c in data.items() if c and c.get("path")}
    with _lock:
        if wanted == _dictionary_choice:
            return
        _dictionary_choice = wanted
        for path in [p for p in _open_dictionaries if p not in {c[0] for c in wanted.values()}]:
            _open_dictionaries.pop(path).close()
        for key, language in (("en", "en"), ("ru", "ru")):
            frontend = _frontends.get(key)
            if frontend is not None:
                frontend.use_dictionary(*_extra(language))


def _frontend(kind: str, config: str | None):
    key = kind if kind in ("en", "ru") else f"{kind}|{config}"
    frontend = _frontends.get(key)
    if frontend is None:
        if kind == "en":
            frontend = _English(_dictionary)
        elif kind == "ru":
            frontend = _Russian()
        elif kind == "vanya":
            frontend = _Vanya(Path(config))
        elif kind.startswith("fork:"):
            frontend = _Fork(kind[5:], Path(config))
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


def encode(kind: str, config: str | None, text: str, language: str, whole: bool,
           character_mode: bool = False) -> list:
    """`text` as model inputs: a list of [ids, stress] pairs, each short enough for the model.
    whole=False: one or more per sentence; whole=True: the sentences are joined first, so the text is
    read in as few pieces as the model allows."""
    with _lock:
        frontend = _frontend(kind, config)
        stripped = text.strip()
        if language == "ru" and len(stripped) == 1:
            text = RUSSIAN_LETTER_NAMES.get(stripped.lower(), text)
        letter = stripped.rstrip(".")
        if (kind == "en" and len(letter) == 1 and letter.isascii() and letter.isalpha()
                and (character_mode or letter.lower() not in ("a", "i"))):
            return [list(frontend.spell_letter(letter))]
        parts = frontend.sentences(text)
        if whole and len(parts) > 1:
            parts = [" ".join(parts)]
        units = []
        for part in parts:
            units.extend(_fitting(frontend, part))
        return units


def _fitting(frontend, text: str) -> list:
    try:
        ids, stress = frontend.encode(text)
    except NothingToSay:
        return []
    if len(ids) <= MAX_TOKENS:
        return [[ids, stress]]
    out = []
    for part in getattr(frontend, "shorter", _halves)(text):
        out.extend(_fitting(frontend, part))
    return out


def detect(config: str) -> str | None:
    """The front end a model (its model.json) was trained with, or None if the app has none for it:
    "en" (dizione), "ru" (tiny-voca-ru: 61 symbols, no front end named), or "fork:<folder>"."""
    data = json.loads(Path(config).read_text(encoding="utf-8"))
    if data.get("frontend") == "dizione":
        return "en"
    fingerprint = data.get("frontend_fingerprint")
    if fingerprint:
        from . import frontends
        for folder in frontends.FORKS:
            try:
                with _lock:
                    text = frontends.load(folder)
                    known, module = _fork_inventory(folder, text)
                if known == fingerprint and list(module.SYMBOLS) == list(data.get("symbols", [])):
                    return "fork:" + folder
            except Exception:
                continue
    if not fingerprint and len(data.get("symbols", [])) == 61:
        return "ru"
    return None


FORK_LANGUAGES = {"fr": "fr", "es": "es", "nl": "nl", "tr": "tr", "si": "si", "lg": "lg", "ar": "ar"}
