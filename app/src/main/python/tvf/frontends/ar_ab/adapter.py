"""Tiny Voca Fast for Android: what api.py needs of tiny-voca-ar (abodacs), whose published text.py is next to this one. It reads text
that has all its vowel marks; the marks that are not written are added first, by the program the other Arabic voices use (CATT)."""
import re

from tvf import arabic, frontends

from . import text as rules
from .text import NothingToPronounce, SYMBOLS, frontend_fingerprint  # noqa: F401

_LETTERS = "ء-غف-يٱ"
_MARKS = "\u064b-\u0652\u0670"
_RUN = re.compile(f"[{_LETTERS}][{_LETTERS}{_MARKS}]*(?: +[{_LETTERS}][{_LETTERS}{_MARKS}]*)*")
# short forms, which the rules know as they are written: "5 كم", "د. أحمد"
_SHORT = re.compile(rf"(?<![{_LETTERS}])(?:[إا]لخ|[صق]\s?\.\s?[بم])(?![{_LETTERS}{_MARKS}])|"
                    rf"(?<=\d) ?(?:كم|كغ|كجم|سم|مم|مل|م|ص|س|ث)(?![{_LETTERS}{_MARKS}])|(?<![{_LETTERS}{_MARKS}])[{_LETTERS}]{{1,2}}(?=[./])")
_TITLES = {"د": "الدكتور", "أ": "الأستاذ", "م": "المهندس"}
_KEPT = re.compile("(\ue000\\d+\ue001)")
_AMOUNT = re.compile(r"(?<![\w.,:/+#*-])[1-9]\d{6,11}(?![\w/:-]|[.,]\d)")
_diacritize = None
_cache = {}


def prepare(voices):
    global _diacritize
    if _diacritize is not None:
        return
    from catt_tashkeel import CATTEncoderDecoder
    base = frontends.load("ar").af
    if base._diacritizer is None:
        models = voices / "ar-diacritizer"
        base._diacritizer = CATTEncoderDecoder(encoder_path=str(models / "encoder.onnx"), decoder_path=str(models / "decoder.onnx"))
    _diacritize = arabic.written_marks(base._diacritizer, getattr(base.diacritize, "guess", base.diacritize))


def in_full(text):
    """"د. أحمد" in words, so that the text is not split after the stop."""
    return re.sub(rf"(?<![{_LETTERS}{_MARKS}.])([دأم])\.\s*(?=[{_LETTERS}][{_MARKS}]*[{_LETTERS}])", lambda m: _TITLES[m.group(1)] + " ", text)


def _marked(text):
    """`text` with vowel marks on all its Arabic words."""
    runs = [m.group(0) for m in _RUN.finditer(text)]
    if len(_cache) > 500:
        _cache.clear()
    missing = [r for r in dict.fromkeys(runs) if r not in _cache]
    if missing:
        _cache.update(zip(missing, _diacritize(missing)))
    return _RUN.sub(lambda m: _cache.get(m.group(0)) or m.group(0), text)


def with_marks(text):
    """`text` with vowel marks and some of its numbers in words; the rules write out the rest. For ../ar_hb too."""
    text = in_full(text.translate(rules._FOREIGN))
    text = re.sub(r"(?<![\w.,:/-])[-−](?=\d)", " نَاقِص ", text)
    # a bare long number is an amount; one with a zero in front, or after a word such as "phone", is left to the rules
    text = _AMOUNT.sub(lambda m: f" {rules.cardinal(int(m.group(0)))} ", text)
    kept = []

    def keep(match):
        kept.append(match.group(0))
        return f"\ue000{len(kept) - 1}\ue001"

    parts = _KEPT.split(_SHORT.sub(keep, text))
    return "".join(kept[int(p[1:-1])] if p[:1] == "\ue000" else _marked(p) for p in parts)


def phonemize(text):
    return rules.phonemize(with_marks(text))


def spell(character):
    name = arabic.NAMES.get(character)
    return rules.phonemize(name + ".") if name else None
