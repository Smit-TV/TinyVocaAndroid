"""arz-g2p/data.tar.xz: what the Egyptian front end (tvf/frontends/arz) reads its words with, in one file:
espeak-ng-data/ (the voice arz of oddadmix's fork of eSpeak NG, GPL-3.0), lexicon.tsv (the forms of its verbs, adjectives and nouns, sorted,
which arz/arz_frontend/lexicon.py searches in the file) and words.json (its short word lists).

    python3 scripts/convert_egyptian.py ESPEAK_DATA FORK/tools-arz TAGS.tsv.gz OUT/data.tar.xz

TAGS.tsv.gz: the dump that the published arz_frontend makes of the same tools-arz (~/.cache/arz_frontend/tags-9-*.tsv.gz)."""
import importlib.util
import io
import json
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).parent.parent
espeak, tools, dump, out = map(Path, sys.argv[1:])
spec = importlib.util.spec_from_file_location("arz_lexicon", ROOT / "app/src/main/python/tvf/frontends/arz/arz_frontend/lexicon.py")
lexicon = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lexicon)

words, verbs = lexicon.build(tools, dump)
lines = []
for spelling in sorted(words, key=lambda s: s.encode()):
    tags, ambiguous, shadda, readings = words[spelling]
    fields = (spelling, str(tags), str(ambiguous + 2 * shadda), readings.replace("\t", "\x1f").replace("\n", "\x1e"))
    assert not any("\t" in f or "\n" in f for f in fields)
    lines.append("\t".join(fields).rstrip("\t") + "\n")
stems, nouns, perfects = lexicon.word_sets(tools / "lexicon" / "words.tsv")
files = {"lexicon.tsv": "".join(lines).encode(),
         "words.json": json.dumps({**verbs, "k_stem": stems, "t_noun": nouns, "t_verb": perfects}, ensure_ascii=False, sort_keys=True).encode()}
for name in ("arz_dict", "intonations", "phondata", "phonindex", "phontab", "lang/sem/arz"):
    files["espeak-ng-data/" + name] = (espeak / name).read_bytes()
out.parent.mkdir(parents=True, exist_ok=True)
with tarfile.open(out, "w:xz", preset=9, format=tarfile.USTAR_FORMAT) as tar:
    for name, data in sorted(files.items()):
        entry = tarfile.TarInfo(name)  # no owner, no time
        entry.size = len(data)
        tar.addfile(entry, io.BytesIO(data))
print({k: len(v) for k, v in files.items()}, out.stat().st_size)
