"""Tiny Voca Fast for Android: `jieba.posseg.lcut` as far as frontend.py needs it. The words are split by ../zh/words.py; tags.txt
has the class of the words whose class changes a tone (made by scripts/make_zh_tags.py from jieba 0.42.1's dictionary, MIT)."""
from functools import lru_cache
from pathlib import Path

from tvf import frontends


@lru_cache(maxsize=1)
def _tags():
    out = {}
    for line in (Path(__file__).parent / "tags.txt").read_text(encoding="utf-8").splitlines():
        tag, *words = line.split(" ")
        out.update(dict.fromkeys(words, tag))
    return out


def lcut(text):
    return [(word, _tags().get(word, "x")) for word in frontends.load("zh").words.cut(text) if word]
