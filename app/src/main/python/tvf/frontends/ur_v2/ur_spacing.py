"""Word spacing for Urdu typed without care: the letters ا د ڈ ذ ر ڑ ز ژ و ے ں never join to the next one, so a missing
space after them ("ہرایک") or an extra one ("ر ہا") is hardly visible on the page, but it changes how the word is read.

fix_spacing(text): splits a word that is not in the word list into two or three listed words where the break follows a letter
that does not join (always after ے or ں, which are only written at the end of a word), and joins a stray single letter to its
neighbour when that gives a listed word. Listed words are never split. Data: ur_words.txt (word counts in 100 M words of Urdu web and
Wikipedia text) and ur_runons.txt (words seen more often as two neighbours than joined).
"""
import math
import os
import re

_WORD = re.compile(r"[\u0610-\u061a\u0620-\u065f\u066e-\u06d3\u06d5-\u06dc\u06ee\u06ef\u06fa-\u06ff]+")
_MARKS = re.compile(r"[\u0610-\u061a\u064b-\u065f\u0670]")
_BREAKS = frozenset("اآدڈذرڑزژوؤےۓں")
_FINAL = frozenset("ےۓں")
_LONE = frozenset("وآ")      # one-letter words: "and", "come"
_counts = None
_runons = frozenset()


def _load():
    global _counts, _runons
    if _counts is None:
        with open(os.path.join(os.path.dirname(__file__), "ur_words.txt"), encoding="utf-8") as f:
            _counts = {w: int(n) for w, n in (line.split() for line in f)}
        _counts[""] = sum(_counts.values())
        with open(os.path.join(os.path.dirname(__file__), "ur_runons.txt"), encoding="utf-8") as f:
            _runons = frozenset(f.read().split())
    return _counts


def _count(word):
    return _load().get(_MARKS.sub("", word), 0)


def _cost(word):
    return math.log(_load()[""] / _count(word))


def _split(word, floor=50):
    """Best reading of an unlisted word as two or three listed ones, or None."""
    best = None
    for i in range(1, len(word)):
        while i < len(word) and _MARKS.match(word[i]):
            i += 1
        a, b = word[:i], word[i:]
        last = _MARKS.sub("", a)[-1:]
        if last not in _BREAKS or len(_MARKS.sub("", b)) < 2 or (len(_MARKS.sub("", a)) < 2) or _count(a) < floor:
            continue
        tails = [(b,)] if _count(b) >= floor else ([_split(b)] if len(b) > 4 else [])
        for t in tails:
            if t and len(t) <= 2:
                cost = _cost(a) + sum(map(_cost, t))
                if best is None or cost < best[0]:
                    best = (cost, (a,) + tuple(t))
    return best[1] if best else None


def _fix_word(m):
    w = m.group()
    if _count(w):
        return w
    s = _split(w)
    # a rare name can look like two rare words: split only what is known to be written apart, or a likely pair
    if s and (_MARKS.sub("", w) in _runons or any(p[-1] in _FINAL for p in s[:-1]) or sum(map(_cost, s)) < (17 if len(s) == 2 else 24)):
        return " ".join(s)
    # ے and ں end a word even when a neighbour is unlisted
    return re.sub(r"(?<=[ےۓں])(?=[\u0621-\u064a\u0671-\u06d3]{2})", " ", w)


def _join_letters(text):
    words = text.split(" ")
    out, i = [], 0
    while i < len(words):
        w = words[i]
        nxt = words[i + 1] if i + 1 < len(words) else ""
        core = _WORD.match(nxt)
        if len(w) == 1 and _WORD.fullmatch(w) and w not in _LONE and core and w in _BREAKS and _count(w + core.group()) >= 2000:
            out.append(w + nxt); i += 2
            continue
        out.append(w); i += 1
    return " ".join(out)


def fix_spacing(text):
    text = re.sub(r"\bبینال(?=\w{3})", "بین ال", text)
    return _WORD.sub(_fix_word, _join_letters(text))
