"""The Belarusian dictionaries of the be-g2p package, from archivartaunik/SmallBE_TTS_Advanced (LGPL-3.0, BelVoice and BelG2P):
stress.tvd (data/stresses-nohomographs.json.gz: word -> which vowel is stressed) and grammar.tvd (g2p/grammar.json.gz: word -> its
entries in the tables prystauki, zmienyFanietyki and fanietyka, and whether it is in ka; "=" is an entry without text, which says that
the word has no prefix). Usage: make_be.py MODEL_REPO OUT_DIR"""
import gzip
import hashlib
import json
import sys
from pathlib import Path

from make_dictionaries import write_tvd

SHA256 = {"data/stresses-nohomographs.json.gz": "82904756c6919c1a1310c32d0420c9528d779bbe5de076eb47f407dae45c991b", "g2p/grammar.json.gz": "d6593395f676d641d74cafdf1805b634b97c2f91e0bccbff2fa5fee816ec90e3"}


def read(name):
    data = (Path(sys.argv[1]) / name).read_bytes()
    if hashlib.sha256(data).hexdigest() != SHA256[name]:
        raise SystemExit(f"{name} is another version")
    return json.loads(gzip.decompress(data))


if __name__ == "__main__":
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    write_tvd(out / "stress.tvd", {word: str(place) for word, place in read("data/stresses-nohomographs.json.gz").items()})
    tables = read("g2p/grammar.json.gz")
    ka = tables["ka"].keys()
    words = {w for name in ("prystauki", "zmienyFanietyki", "fanietyka") for w in tables[name]} | ka
    write_tvd(out / "grammar.tvd", {w: "\t".join((*(tables[name].get(w, "-") or "=" for name in ("prystauki", "zmienyFanietyki", "fanietyka")),
                                                 "1" if w in ka else "-")) for w in words})
