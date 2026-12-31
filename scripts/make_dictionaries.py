"""Build the extra pronunciation dictionaries of Settings > Pronunciation dictionaries.

Every source is open source, downloaded at a pinned revision and checked against its SHA-256
(a changed upstream file stops the build). Each is converted to the notation of the app's front end
(dizione for English, tiny-voca-ru for Russian) and written as a .tvd file (tvf/lexicon.py) to
build/dictionaries/, with app/src/main/assets/dictionaries/index.json describing them for the settings.
The files are published in github.com/Smit-TV/TinyVocaResources, where a published one is never changed: a new version
gets a new id. "src" in index.json is its address there, pinned to a commit.

Only entries that would change what the app says are kept: a word the built-in dictionary already
pronounces the same way is left out, so each file holds what it adds or corrects.

Usage: make_dictionaries.py [--cache DIR] [--only ID ...]
  DIR caches the downloads (default build/dictionary-sources); kaikki.org's Russian Wiktionary
  extract is ~950 MB, put it there as kaikki-ru.jsonl to skip the download."""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import re
import sys
import unicodedata
import urllib.request
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = ROOT / "app/src/main/python"
OUT = ROOT / "build/dictionaries"
INDEX = ROOT / "app/src/main/assets/dictionaries/index.json"
EN_DATA = ROOT / "build/voices/en-phonemizer/phonemizer"  # the en-phonemizer package (built-in dictionary)
sys.path.insert(0, str(PY))

from tvf import lexicon  # noqa: E402

MFA = "https://raw.githubusercontent.com/MontrealCorpusTools/mfa-models/9cbc4c96af41b8a0acbd98eb75888839af9f1e17"
BRITFONE = "https://raw.githubusercontent.com/JoseLlarena/Britfone/1062be14adc96c358f2087ac5449d72130c7a6f4"
RUACCENT = "https://huggingface.co/ruaccent/accentuator/resolve/b78ae5ea1e62beaf138bed1865cd8c3b0b5ca855"
OPENRUSSIAN = "https://raw.githubusercontent.com/Badestrand/russian-dictionary/50e210c4803237779cb562bc1abcea529066031c"

# id -> description; "files": (cache name, url, sha256)
SOURCES = {
    "en-mfa": {
        "language": "en",
        "name": "Montreal Forced Aligner (US English)",
        "name_ru": "Montreal Forced Aligner (американский английский)",
        "license": "CC BY 4.0",
        "author": "Montreal Corpus Tools: english_us_arpa v3.0.0",
        "url": "https://github.com/MontrealCorpusTools/mfa-models",
        "files": [("mfa-english_us_arpa.dict", f"{MFA}/dictionary/english/us_arpa/english_us_arpa.dict",
                   "46a65feb1bcb0c77a60ca4ff86be5d5889d352054e2985547f8c575e12ae10a9")],
    },
    "en-britfone": {
        "language": "en",
        "name": "Britfone (British English)",
        "name_ru": "Britfone (британский английский)",
        "license": "MIT",
        "author": "Jose Llarena: Britfone 3.0.1",
        "url": "https://github.com/JoseLlarena/Britfone",
        "files": [("britfone.main.3.0.1.csv", f"{BRITFONE}/britfone.main.3.0.1.csv",
                   "59f197e98520856d1cc88e380beb54e4314d8712efc4d588b6778819c502d920")],
    },
    "ru-ruaccent": {
        "language": "ru",
        "name": "RUAccent, full dictionary",
        "name_ru": "RUAccent, полный словарь",
        "license": "MIT",
        "author": "Denis Petrov: ruaccent/accentuator",
        "url": "https://huggingface.co/ruaccent/accentuator",
        "files": [("ruaccent-accents.json.gz", f"{RUACCENT}/dictionary/accents.json.gz",
                   "aa460ebba90de00fbbf3d41d121961f605b98667e45efb7920f127473b15515e")],
    },
    "ru-wiktionary": {
        "language": "ru",
        "name": "Wiktionary (Russian)",
        "name_ru": "Викисловарь (русский)",
        "license": "CC BY-SA 4.0",
        "author": "Wiktionary contributors, extracted by kaikki.org (wiktextract)",
        "url": "https://kaikki.org/dictionary/Russian/",
        "files": [("kaikki-ru.jsonl", "https://kaikki.org/dictionary/Russian/kaikki.org-dictionary-Russian.jsonl", None)],
    },
    "ru-openrussian": {
        "language": "ru",
        "name": "OpenRussian",
        "name_ru": "OpenRussian",
        "license": "CC BY-SA 4.0",
        "author": "openrussian.org, exported by Badestrand/russian-dictionary",
        "url": "https://github.com/Badestrand/russian-dictionary",
        "files": [(f"openrussian-{part}.csv", f"{OPENRUSSIAN}/{part}.csv", sha) for part, sha in (
            ("nouns", "c388f9e6dde51932832be8d7e9afdbe9f0acee72fcf70677f0fe25ea61293c84"),
            ("adjectives", "89ab5d10dcd2f21f6b485de704aef372f32251468e3aa96f18b21e259f26b80a"),
            ("verbs", "8659de6799b949fb35f080b08088fb7d347ed300490954ebb380a31642646e1d"),
            ("others", "9f22a16b17fc9a564298112168b667fced11aafb254ccebf5b7544fc37cdaa92"))],
    },
}
# kaikki.org publishes one current extract, not dated ones: its hash is recorded in index.json.


def fetch(cache: Path, name: str, url: str, sha256: str | None) -> Path:
    path = cache / name
    if not path.exists():
        print(f"  downloading {url}", file=sys.stderr)
        tmp = path.with_suffix(path.suffix + ".part")
        with urllib.request.urlopen(url) as response, open(tmp, "wb") as out:
            while chunk := response.read(1 << 20):
                out.write(chunk)
        tmp.rename(path)
    if sha256:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != sha256:
            raise SystemExit(f"{name}: SHA-256 {digest} is not the reviewed {sha256}")
    return path


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def write_tvd(path: str | Path, entries: dict[str, str], block_lines: int = 256) -> None:
    """Write `entries` (word -> pronunciation) as a .tvd file (format: app/src/main/python/tvf/lexicon.py)."""
    words = sorted(entries)
    blocks, index, offset = [], [], lexicon._HEADER.size
    for i in range(0, len(words), block_lines):
        chunk = words[i:i + block_lines]
        data = zlib.compress("".join(f"{w}\t{entries[w]}\n" for w in chunk).encode("utf-8"), 9)
        index.append(f"{chunk[0]}\t{offset}\t{len(data)}\n")
        blocks.append(data)
        offset += len(data)
    packed_index = zlib.compress("".join(index).encode("utf-8"), 9)
    with open(path, "wb") as out:
        out.write(lexicon._HEADER.pack(lexicon.MAGIC, offset, len(packed_index)))
        for data in blocks:
            out.write(data)
        out.write(packed_index)



# ---- English ----------------------------------------------------------------------------------------

_EN_WORD = re.compile(r"^[a-z](?:[a-z']*[a-z])?(?:'s)?$")
# Britfone's British IPA -> the phones of dizione's inventory (non-rhotic vowels kept where it has them)
_BRITFONE = {
    "ə": "ə", "ɐ": "ʌ", "ʌ": "ʌ", "ɪ": "ɪ", "i": "i", "iː": "iː", "ɛ": "ɛ", "æ": "æ", "ɑː": "ɑː", "ɒ": "ɔ",
    "ɔː": "ɔː", "ʊ": "ʊ", "uː": "uː", "ɜː": "ɜː", "eɪ": "eɪ", "aɪ": "aɪ", "ɔɪ": "ɔɪ", "əʊ": "oʊ", "aʊ": "aʊ",
    "ɪə": "iə", "ɛə": "ɛɹ", "ʊə": "ʊɹ",
    "p": "p", "b": "b", "t": "t", "d": "d", "k": "k", "g": "ɡ", "ɡ": "ɡ", "f": "f", "v": "v", "θ": "θ",
    "ð": "ð", "s": "s", "z": "z", "ʃ": "ʃ", "ʒ": "ʒ", "h": "h", "m": "m", "n": "n", "ŋ": "ŋ", "l": "l",
    "ɹ": "ɹ", "r": "ɹ", "j": "j", "w": "w", "tʃ": "tʃ", "dʒ": "dʒ",
}


def mfa_entries(paths):
    out = {}
    for line in paths[0].read_text(encoding="utf-8").splitlines():
        word, _, phones = line.partition("\t")
        word = word.strip().lower()
        # the first pronunciation is the usual one; one without a main stress is a mistake of the list
        if phones and _EN_WORD.match(word) and word not in out and "1" in phones:
            out[word] = " ".join(phones.split())
    return out


def britfone_entries(paths):
    out = {}
    for line in paths[0].read_text(encoding="utf-8").splitlines():
        word, _, ipa = line.partition(",")
        word = re.sub(r"\(\d+\)$", "", word.strip()).lower()
        if not _EN_WORD.match(word) or word in out:
            continue
        phones = []
        for unit in ipa.split():
            mark = unit[0] if unit[0] in "ˈˌ" else ""
            phone = _BRITFONE.get(unit[len(mark):])
            if phone is None:
                break
            phones.append(mark + phone)
        else:
            if any(p.startswith("ˈ") for p in phones):
                out[word] = " ".join(phones)
    return out


def english_differences(entries):
    from dizione import tables
    from dizione.engine import Phonemizer

    built_in = Phonemizer(EN_DATA)
    kept, failed = {}, 0
    for word, text in entries.items():
        if word in built_in.exceptions:
            continue  # hand-written: the app always uses its own
        try:
            phones = built_in._entry(word, tables._pronunciation(text))
        except (ValueError, KeyError, IndexError):
            failed += 1
            continue
        if not phones or built_in.known(word) == phones:
            continue
        kept[word] = text
    print(f"  {len(kept)} kept of {len(entries)} ({failed} not convertible)", file=sys.stderr)
    return kept


# ---- Russian ----------------------------------------------------------------------------------------

_VOWELS = "аеёиоуыэюя"
_RU_WORD = re.compile(r"^[а-яё]+(?:-[а-яё]+)*$")
_ACUTE, _GRAVE = "\u0301", "\u0300"


def _plus(word: str, mark: str) -> list[str]:
    """'доро́га' (mark after the stressed vowel) -> ['дор+ога'], one reading per mark."""
    word = unicodedata.normalize("NFC", word.lower().replace(_GRAVE, ""))
    word = unicodedata.normalize("NFD", word).replace("и\u0306", "й").replace("е\u0308", "ё")
    places, letters = [], []
    for c in word:
        if c == mark:
            if letters and letters[-1] in _VOWELS:
                places.append(len(letters) - 1)
        else:
            letters.append(c)
    plain = unicodedata.normalize("NFC", "".join(letters))
    if not _RU_WORD.match(plain):
        return []
    if not places:
        if "ё" in plain:
            return [plain]
        return []
    return [plain[:p] + "+" + plain[p:] for p in places if plain[p] != "ё"] or [plain]


def _add(out: dict[str, list[str]], reading: str) -> None:
    from tiny_voca_ru.frontend.stress import canonical, fold

    reading = canonical(reading)
    key = fold(reading)
    readings = out.setdefault(key, [])
    if reading not in readings:
        readings.append(reading)


def ruaccent_entries(paths):
    out: dict[str, list[str]] = {}
    for word, stressed in json.load(gzip.open(paths[0], "rt", encoding="utf-8")).items():
        stressed = stressed.lower()
        if _RU_WORD.match(stressed.replace("+", "")) and ("+" in stressed or "ё" in stressed):
            _add(out, stressed)
    return out


# Forms that are not this entry's own inflections (related words listed on its page, whose own entries
# give them anyway), spellings before 1918, and notes of the inflection table.
_SKIP_TAGS = {"romanization", "table-tags", "inflection-template", "class", "error-unrecognized-form", "error-unknown-tag",
              "diminutive", "augmentative", "pejorative", "collective", "abstract-noun", "noun-from-verb", "adjective",
              "relational", "adverb", "comparative", "superlative", "alternative", "dated", "obsolete", "possessive"}
# Readings said less often go after the usual one.
_LATER_TAGS = {"rare", "colloquial", "emphatic", "locative", "partitive", "poetic", "dialectal"}


def wiktionary_entries(paths):
    usual: dict[str, list[str]] = {}
    later: dict[str, list[str]] = {}
    with open(paths[0], encoding="utf-8") as f:
        for line in f:
            entry = json.loads(line)
            if entry.get("lang_code") != "ru":
                continue
            for form in entry.get("forms", ()):
                tags = set(form.get("tags", ()))
                if _SKIP_TAGS & tags:
                    continue
                for word in form.get("form", "").split():
                    if word.endswith("ъ"):  # spelling before 1918
                        continue
                    for reading in _plus(word, _ACUTE):
                        _add(later if _LATER_TAGS & tags else usual, reading)
    for key, readings in later.items():
        for reading in readings:
            _add(usual, reading)
    return usual


def openrussian_entries(paths):
    out: dict[str, list[str]] = {}
    for path in paths:
        for row in csv.DictReader(io.StringIO(path.read_text(encoding="utf-8")), delimiter="\t"):
            for column, value in row.items():
                if not isinstance(value, str) or column in ("bare", "translations_en", "translations_de", "gender", "partner", "animate",
                              "indeclinable", "sg_only", "pl_only", "aspect", "type") or not value:
                    continue
                for word in re.split(r"[,;/()\s]+", value):
                    for reading in _plus(word.replace("'", _ACUTE), _ACUTE):
                        _add(out, reading)
    return out


def _compact(key: str, reading: str) -> str:
    """A reading that is its key with one "+" put in is written as the place of the "+" (half the size)."""
    if reading.count("+") == 1 and reading.replace("+", "") == key:
        return str(reading.index("+"))
    return reading


def russian_differences(entries):
    from tiny_voca_ru.frontend.stress import _lexicon, implied

    built_in = _lexicon()
    kept = {}
    for key, readings in entries.items():
        own = built_in.get(key)
        plain = readings[0].replace("+", "")
        if own is None and len(readings) == 1 and implied(plain) in (readings[0], plain):
            continue  # one vowel or ё: the app stresses it right already
        if own is not None and own[0] == readings[0]:
            continue  # the same first reading as the built-in dictionary
        kept[key] = " ".join(_compact(key, r) for r in readings)
    print(f"  {len(kept)} kept of {len(entries)}", file=sys.stderr)
    return kept


READERS = {
    "en-mfa": (mfa_entries, english_differences),
    "en-britfone": (britfone_entries, english_differences),
    "ru-ruaccent": (ruaccent_entries, russian_differences),
    "ru-wiktionary": (wiktionary_entries, russian_differences),
    "ru-openrussian": (openrussian_entries, russian_differences),
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=Path, default=ROOT / "build/dictionary-sources")
    parser.add_argument("--only", nargs="*")
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    index_path = INDEX
    index = json.loads(index_path.read_text(encoding="utf-8")) if index_path.exists() else {"format": 1, "dictionaries": {}}
    for ident, source in SOURCES.items():
        if args.only and ident not in args.only:
            continue
        print(ident, file=sys.stderr)
        paths = [fetch(args.cache, name, url, sha) for name, url, sha in source["files"]]
        read, differences = READERS[ident]
        kept = differences(read(paths))
        target = OUT / f"{ident}.tvd"
        write_tvd(target, kept)
        check = lexicon.Dictionary(target)
        assert all(check.get(w) == kept[w] for w in list(kept)[:: max(1, len(kept) // 2000)])
        check.close()
        info = {k: v for k, v in source.items() if k != "files"}
        info.update(entries=len(kept), size=target.stat().st_size, sha256=sha256_of(target),
                    sources={name: sha or sha256_of(p) for (name, _, sha), p in zip(source["files"], paths)})
        before = index["dictionaries"].get(ident, {})
        info["src"] = before["src"] if before.get("sha256") == info["sha256"] else ""  # to be filled in after publishing
        index["dictionaries"][ident] = info
    index["dictionaries"] = dict(sorted(index["dictionaries"].items(), key=lambda kv: list(SOURCES).index(kv[0])))
    index_path.write_text(json.dumps(index, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
