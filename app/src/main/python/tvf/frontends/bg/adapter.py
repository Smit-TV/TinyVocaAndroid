"""Tiny Voca Fast for Android: what api.py needs of bgmtts3-fast (Bulgarian, Глас БГ), whose published text rules are next to this one.
The model that finds the stress of every word (stress.onnx) and the word lists come with the voice."""
import hashlib
import json
import re
from pathlib import Path
from types import SimpleNamespace

from . import stress, stress_dict
from .normalize import _LETTER, alone_text
from .text import text_to_ipa

PACKAGE = "bg-glas"
SYMBOLS = tuple(json.loads((Path(__file__).parent / "symbols.json").read_text(encoding="utf-8")))
_IDS = {s: i for i, s in enumerate(SYMBOLS)}
_session = None
_ADDRESS = re.compile(r"(?<![\w@.])(?:https?://\S+|www\.\S+|[\w.+-]+@[\w-]+(?:\.[\w-]+)+|[^\W\d_][\w-]*(?:\.[\w-]+)*\.(?:bg|бг|eu|com|org|net|info|io|app|dev|tv|ai|kz|ru)\b(?:/\S*)?)",
                      re.IGNORECASE)
_SIGNS = {".": "точка", "/": "наклонена черта", "@": "кльомба", "-": "тире", "_": "долна черта", ":": "двоеточие", "?": "въпросителен знак", "=": "равно",
          "&": "и", "%": "процент", "#": "диез", "+": "плюс", "~": "тилда"}
_IN_TEXT = {"#": "диез", "~": "тилда", "*": "звезда", "<": "по-малко от", ">": "по-голямо от", "|": "вертикална черта", "\\": "обратна наклонена черта", "×": "по", "÷": "делено на"}
_SOUNDS = frozenset("хм хмм пст псст шш шшш бр брр тц".split())
#: written short, and said in full by the published rules
_SHORT = frozenset("лв гр км кг см мм мл мг млн млрд стр чл бл вх пр др сл хр т н вкл бр нв св тк".split())
_NAMES = {"й": "и кратко", "ь": "ер малък"}  # the published names are the bare sounds


_JOIN = "\u2060"  # after a stop that ends no sentence
_NO_END = re.compile(rf"(?i)(?<![\w.-])(?:(?:проф|доц|инж|ул|бул|гр|с|св|г-н|г-жа|д-р|ж\.к)\.(?=\s)|(?:{'|'.join(sorted(_SHORT))}|г|ч|др|напр|вж|ок|мин|сек|чл|ал|т\.\s?н|т\.\s?е|и\s?т)\.(?=\s+(?-i:[а-я\d(])))")


def in_full(text):
    """The text with a joiner after the stops of "5 млн. лв. и", so that it is not split there."""
    return _NO_END.sub(lambda m: m.group(0) + _JOIN, text)


class NothingToPronounce(ValueError):
    pass


def frontend_fingerprint():
    return hashlib.sha256(json.dumps(list(SYMBOLS), ensure_ascii=False).encode()).hexdigest()


def prepare(voices):
    global _session
    if _session is not None:
        return
    import onnxruntime as ort
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.log_severity_level = 3
    stress_dict.DATA = voices / PACKAGE
    stress.load(str(voices / PACKAGE / "vocab.txt"))
    _session = ort.InferenceSession(str(voices / PACKAGE / "stress.onnx"), options, providers=["CPUExecutionProvider"])


def _stressed(text):
    """The text with a mark on every stressed vowel, as _finish() of the published base.py."""
    import numpy as np
    found = []
    for f in stress.prepare(text):
        if f is None:
            found.append(None)
            continue
        tokens, words, vowels = len(f["ids"]), f["Nw"], f["V"]
        scores = _session.run(["logits"], {
            "ids": np.array([f["ids"]], np.int64), "att": np.ones((1, tokens), np.int64), "tok_word": np.array([f["tok_word"]], np.int64),
            "chars": np.array(f["chars"], np.int64).reshape(words, f["L"]), "vpos": np.array(f["vpos"], np.int64).reshape(words, vowels),
            "vmask": np.array(f["vmask"], bool).reshape(words, vowels), "cap": np.array(f["cap"], np.float32)})[0].reshape(words, vowels)
        found.append([[int(best), 1.0] for best in scores.argmax(1)])
    return stress.finish(found)[2]


def _address(match):
    address = match.group(0)
    end = re.search(r"[.,;:!?)\"']*$", address).group(0)
    parts = re.findall(r"[^\W\d_]+|\d+|.", address[:len(address) - len(end)])
    return " " + " ".join(p.upper() if p.lower() in ("http", "https", "www", "bg", "eu", "io", "tv", "ai", "kz", "ru") else _SIGNS.get(p, p) for p in parts) + " " + end


def _spelled(match):
    """A word without a vowel, "кк", by the names of its letters."""
    word = match.group(0)
    return word if word.lower() in _SOUNDS or word.lower() in _SHORT else " ".join(_LETTER[c] for c in word.upper())


def _written_out(text):
    text = _ADDRESS.sub(_address, text)
    text = re.sub(r"(?<![\w.,:/-])[-−](?=\d)", "минус ", text)
    text = re.sub(r"(?<![\d.])\d+(?:\.\d+){2,}(?!\.?\d)", lambda m: m.group(0) if _is_date(m.group(0)) else m.group(0).replace(".", " точка "), text)
    text = "".join(f" {_IN_TEXT[c]} " if c in _IN_TEXT else c for c in text)
    return re.sub(r"(?<![\w'’-])[бвгджзйклмнпрстфхцчшщь]{2,}(?![\w'’-]|\.\w)", _spelled, text)


def _is_date(numbers):
    parts = numbers.split(".")
    return len(parts) == 3 and 1 <= int(parts[0]) <= 31 and 1 <= int(parts[1]) <= 12 and len(parts[2]) in (2, 4)


def phonemize(text):
    text = text.replace(_JOIN, "")
    text = _NAMES.get(text.strip(".) ").lower()) or alone_text(text) or _written_out(text)
    ids = [0] + [_IDS[c] for c in text_to_ipa(_stressed(text)).replace("-", " ") if c in _IDS]
    if not any(SYMBOLS[i].isalpha() for i in ids):
        raise NothingToPronounce(text)
    return SimpleNamespace(ids=ids, stress=[0] * len(ids))


def spell(character):
    name = _NAMES.get(character.lower()) or alone_text(character)
    return phonemize(name + ".") if name else None
