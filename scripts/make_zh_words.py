"""The tables of tvf/frontends/zh/words.py from jieba 0.42.1's source folder.
Usage: make_zh_words.py JIEBA_SOURCE_DIR OUT_DIR"""
import ast, json, sys
from collections import defaultdict
from pathlib import Path

src, out = Path(sys.argv[1]) / "jieba", Path(sys.argv[2])
groups, total = defaultdict(list), 0
seen = {}
for line in (src / "dict.txt").read_text(encoding="utf-8").splitlines():
    word, count = line.strip().split(" ")[:2]
    total += int(count)
    seen[word] = int(count)
for word, count in seen.items():
    groups[word[0]].append(f"{word[1:]}:{count}")
places, data = {}, b""
for first, items in sorted(groups.items()):
    line = " ".join(items).encode()
    places[first] = [len(data), len(line)]
    data += line + b"\n"
(out / "words.txt").write_bytes(data)
(out / "words_index.json").write_text(json.dumps({"total": total, "places": places}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
table = lambda name: ast.literal_eval((src / "finalseg" / f"prob_{name}.py").read_text(encoding="utf-8").split("P=" if name != "x" else "", 1)[1].strip())
(out / "words_hmm.json").write_text(json.dumps({n: table(n) for n in ("start", "trans", "emit")}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(len(seen), "words,", len(data) >> 10, "KB")
