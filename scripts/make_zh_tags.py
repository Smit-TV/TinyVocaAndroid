"""tvf/frontends/zh_al/tags.txt from jieba 0.42.1's dictionary: the word classes the tone rules there ask for, and no others.
Usage: make_zh_tags.py JIEBA_SOURCE_DIR OUT_FILE"""
import sys
from collections import defaultdict
from pathlib import Path

tags = defaultdict(list)
for line in (Path(sys.argv[1]) / "jieba/dict.txt").read_text(encoding="utf-8").splitlines():
    word, _, tag = line.strip().split(" ")
    if (len(word) == 1 and (tag[0] in "nvar" or tag in ("ul", "uz", "ug", "j")) or tag[0] in "nva" and any(a == b for a, b in zip(word, word[1:]))
            or len(word) > 1 and word[-1] in "们子" and tag in ("r", "n") or word[-1] == "儿" and tag in ("a", "j", "nr") or len(word) == 2 and tag in ("a", "j")):
        tags[tag].append(word)
Path(sys.argv[2]).write_text("".join(f"{tag} {' '.join(words)}\n" for tag, words in sorted(tags.items())), encoding="utf-8")
print(sum(map(len, tags.values())), "words")
