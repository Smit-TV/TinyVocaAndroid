"""Tiny Voca Fast for Android: what api.py needs of this front end (the renikud model from its package, numbers in words, names of the letters). The published files are next to this one."""
import re

from . import text
from .text import NothingToPronounce, SYMBOLS, frontend_fingerprint

HELPER = "he-g2p"  # the package with renikud's model.onnx


def prepare(voices):
    from .renikud import G2P
    text._renikud = G2P(voices / HELPER / "model.onnx")


def _number(match):
    from num2words import num2words
    whole, _, fraction = match[0].replace(",", "").partition(".")
    if len(whole) > 12 or (len(whole) > 1 and whole[0] == "0"):
        return " ".join(num2words(int(d), lang="he") for d in whole + fraction)
    words = num2words(int(whole), lang="he")
    return words + (" נקודה " + " ".join(num2words(int(d), lang="he") for d in fraction) if fraction else "")


_CLOCK = re.compile(r"\b(\d{1,2}):(\d{2})\b")
_PREFIX = re.compile("(?<=[א-ת])[-‐־]?(?=\\d)")  # ב-21: the prefix letter stays with the number's first word


def phonemize(sentence):
    if re.search("[א-ת0-9]", sentence):  # RenikudPlus, the model's own reader, wrote numbers out itself
        sentence = _CLOCK.sub(lambda m: m[1] if m[2] == "00" else f"{m[1]} ו {m[2]}", sentence)
        sentence = re.sub(r"(\d)\s?%", r"\1 אחוז", sentence).replace("₪", " שקל ").replace("$", " דולר ").replace("€", " אירו ")
        sentence = re.sub(r"\d+(?:,\d{3})*(?:\.\d+)?", _number, _PREFIX.sub("", sentence))
        sentence = re.sub("[A-Za-z]+", " ", sentence)  # Latin words belong to another voice
        if not re.search("[א-ת]", sentence):
            raise NothingToPronounce(sentence)
        return text.phonemize(sentence)
    raise NothingToPronounce(sentence)


LETTERS = {"א": "אלף", "ב": "בית", "ג": "גימל", "ד": "דלת", "ה": "הא", "ו": "וו", "ז": "זין", "ח": "חית", "ט": "טית", "י": "יוד",
           "כ": "כף", "ך": "כף סופית", "ל": "למד", "מ": "מם", "ם": "מם סופית", "נ": "נון", "ן": "נון סופית", "ס": "סמך", "ע": "עין",
           "פ": "פא", "ף": "פא סופית", "צ": "צדי", "ץ": "צדי סופית", "ק": "קוף", "ר": "ריש", "ש": "שין", "ת": "תו"}
