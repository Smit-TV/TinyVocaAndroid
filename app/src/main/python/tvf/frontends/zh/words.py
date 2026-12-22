"""Tiny Voca Fast for Android: the word splitter of jieba 0.42.1 (MIT, github.com/fxsjy/jieba), `jieba.cut(text)`
with its default settings only, over jieba's own dictionary and tables. jieba itself is not in the app: it builds a
marshal cache at start-up, holds the whole dictionary in memory and carries code the app has no use for. Here the
dictionary (words.txt, one line for each first character) is read a line at a time; made by scripts/make_zh_words.py.
Both were compared on the PC and split the same text the same way."""
import json
import re
from functools import lru_cache
from math import log
from pathlib import Path

_HERE = Path(__file__).parent
_HAN = re.compile("([\u4E00-\u9FD5a-zA-Z0-9+#&\\._%\\-]+)")
_SKIP = re.compile("(\r\n|\\s)")
_HAN_ONLY = re.compile("([\u4E00-\u9FD5]+)")
_NUMBERS = re.compile("([a-zA-Z0-9]+(?:\\.\\d+)?%?)")
_MIN = -3.14e100
_BEFORE = {"B": "ES", "M": "MB", "S": "SE", "E": "BM"}
_index = json.loads((_HERE / "words_index.json").read_text(encoding="utf-8"))
_total, _places = log(_index["total"]), _index["places"]
_hmm = json.loads((_HERE / "words_hmm.json").read_text(encoding="utf-8"))
_START, _TRANS, _EMIT = _hmm["start"], _hmm["trans"], _hmm["emit"]


@lru_cache(maxsize=1024)
def _words(first):
    """{word: count} of the words that start with `first`; their beginnings that are not words count 0."""
    place = _places.get(first)
    if place is None:
        return {}
    with open(_HERE / "words.txt", "rb") as f:
        f.seek(place[0])
        line = f.read(place[1]).decode("utf-8")
    out = {}
    for item in line.split(" "):
        rest, count = item.rsplit(":", 1)
        out[first + rest] = int(count)
    for word in list(out):
        for end in range(1, len(word)):
            out.setdefault(word[:end], 0)
    return out


def _known(word):
    return _words(word[0]).get(word)


def _viterbi(text):
    table, path = [{y: _START[y] + _EMIT[y].get(text[0], _MIN) for y in "BMES"}], {y: [y] for y in "BMES"}
    for t in range(1, len(text)):
        row, paths = {}, {}
        for y in "BMES":
            emitted = _EMIT[y].get(text[t], _MIN)
            row[y], state = max((table[t - 1][y0] + _TRANS[y0].get(y, _MIN) + emitted, y0) for y0 in _BEFORE[y])
            paths[y] = path[state] + [y]
        table.append(row)
        path = paths
    return path[max((table[-1][y], y) for y in "ES")[1]]


def _unknown(text):
    """Words the dictionary does not have, by the hidden Markov model (jieba.finalseg.cut)."""
    for block in _HAN_ONLY.split(text):
        if not _HAN_ONLY.match(block):
            yield from (x for x in _NUMBERS.split(block) if x)
            continue
        begin = after = 0
        for i, state in enumerate(_viterbi(block)):
            if state == "B":
                begin = i
            elif state == "E":
                yield block[begin:i + 1]
                after = i + 1
            elif state == "S":
                yield block[i]
                after = i + 1
        if after < len(block):
            yield block[after:]


def _single(text):
    if len(text) == 1:
        yield text
    elif not _known(text):
        yield from _unknown(text)
    else:
        yield from text


def _block(text):
    n = len(text)
    route = {n: (0, 0)}
    for start in range(n - 1, -1, -1):
        ends, i = [], start
        words = _words(text[start])
        while i < n and text[start:i + 1] in words:
            if words[text[start:i + 1]]:
                ends.append(i)
            i += 1
        route[start] = max((log(words.get(text[start:x + 1]) or 1) - _total + route[x + 1][0], x) for x in ends or [start])
    x, waiting = 0, ""
    while x < n:
        y = route[x][1] + 1
        if y - x == 1:
            waiting += text[x:y]
        else:
            if waiting:
                yield from _single(waiting)
                waiting = ""
            yield text[x:y]
        x = y
    if waiting:
        yield from _single(waiting)


def cut(text):
    for block in _HAN.split(text):
        if not block:
            continue
        if _HAN.match(block):
            yield from _block(block)
        else:
            for x in _SKIP.split(block):
                if _SKIP.match(x):
                    yield x
                else:
                    yield from x
