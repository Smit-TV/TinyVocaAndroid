"""The Serbian accents of small_tts (sr_accent.tsv.gz: "form TAB one digit for each syllable", CC BY-SA 4.0) as accents.bin, which the front end sr
searches without reading it all: sorted lines in compressed blocks, then the first form and the place of each block, then where that list begins.
Lines whose digits are all 0 say no more than no line, and are left out.  pack_accents.py sr_accent.tsv.gz accents.bin"""
import gzip
import struct
import sys
import zlib

BLOCK = 512
with gzip.open(sys.argv[1], "rt", encoding="utf-8") as file:
    lines = sorted(line.rstrip("\n").encode() for line in file if line.rstrip("\n").split("\t")[1].strip("0"))
# by the form alone: a TAB sorts before every letter, so whole lines have the same order
packed, places = b"", []
for i in range(0, len(lines), BLOCK):
    data = zlib.compress(b"\n".join(lines[i:i + BLOCK]), 9)
    places.append(lines[i].split(b"\t")[0] + b"\t%d\t%d" % (len(packed), len(data)))
    packed += data
index = zlib.compress(b"\n".join(places), 9)
with open(sys.argv[2], "wb") as file:
    file.write(packed + index + struct.pack("<I", len(packed)))
print(len(lines), "forms,", len(packed) + len(index), "bytes")
