"""words.tsv of the package de-words: the German dictionary of Phony (made from the MFA German dictionary 3.0.0, CC BY 4.0), which
Fraunhofer IEM's tiny-voca-de-en was trained with, in a form that is searched in the file.

Usage: convert_phony_words.py WORDS_JSONL OUT_FILE
  WORDS_JSONL  Phony's own output for each word of its german.lex: {"t": word, "s": [symbols], "x": [stress]} on each line
Each line: word TAB sounds, sorted by the bytes of the word. A sound is one character (PHONES in frontends/de_fr/adapter.py),
"'" stands before the stressed one."""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app/src/main/python"))
from tvf import frontends

code = {phone: c for c, phone in frontends.load("de_fr").PHONES.items()}
words = {}
for line in open(sys.argv[1], encoding="utf-8"):
    entry = json.loads(line)
    sounds = "".join("'" * (stress == 1) + code[phone] for phone, stress in zip(entry["s"][1:-1], entry["x"][1:-1]))
    if sounds and not set(entry["t"]) & set("\t\n"):
        words[entry["t"].encode("utf-8")] = sounds
with open(sys.argv[2], "wb") as out:
    for word in sorted(words):
        out.write(word + b"\t" + words[word].encode("utf-8") + b"\n")
print(len(words), "words")
