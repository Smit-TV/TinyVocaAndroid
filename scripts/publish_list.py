"""The voice list that the app and the Linda add-on download (VoiceList.kt), so that new voices need no new version of them.
Usage: publish_list.py OUT [PUBLISHED]
Makes OUT (voices.json) of assets/catalog.json, assets/samples.json and assets/dictionaries/index.json, with a number greater than that of PUBLISHED, the list
that is on the "voices" branch now, and writes the number into catalog.json. Then OUT is to be committed to that branch as voices.json.

Installed voices must go on working, so the files, front end and speakers of an id never change: a changed voice gets a new id.
A voice that needs a change of its front end or of the engine gets "needs" ({"fork:th": 2}, {"engine": 2}) in extra_packages.py, and
assets/abilities.json, which this script checks, the new level."""
import datetime, json, re, sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
ASSETS = ROOT / "app/src/main/assets"
catalog = json.loads((ASSETS / "catalog.json").read_text())
samples = json.loads((ASSETS / "samples.json").read_text())
abilities = json.loads((ASSETS / "abilities.json").read_text())
old = json.loads(Path(sys.argv[2]).read_text()) if sys.argv[2:] else {"version": 0, "packages": {}}
packages = catalog["packages"]
dictionaries = {i: {k: v for k, v in d.items() if k != "sources"} for i, d in
                json.loads((ASSETS / "dictionaries/index.json").read_text())["dictionaries"].items()}

ID, HASH = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*"), re.compile(r"[0-9a-f]{64}")
def path(s): return s and not s.startswith("/") and not set(s) & set("\\:") and not {"", ".", ".."} & set(s.split("/"))
for i, p in packages.items():
    assert ID.fullmatch(i) and not i.startswith("imported-"), i
    assert p["files"] and p["size"] == sum(f["size"] for f in p["files"]), i
    for f in p["files"]:
        assert path(f["dest"]) and (f["src"].startswith("https://") or path(f["src"])) and HASH.fullmatch(f["sha256"]) and f["size"] > 0, (i, f)
    # the add-on refuses the whole list for these three
    assert path(p["repo"]) and path(p["rev"]), i
    assert len({f["dest"].lower() for f in p["files"]}) == len(p["files"]), f"{i}: one dest twice"
    assert bool(p.get("frontend")) == bool(p.get("voices")), f"{i}: a front end without voices, or voices without one"
    assert p.get("hidden") or p["voices"] and p.get("frontend", "en") in abilities, i
    assert all(ID.fullmatch(v[0]) for v in p.get("voices", [])), i
    assert all(r in packages for r in p.get("requires", [])), i
    assert all(abilities.get(n, 0) >= level for n, level in p.get("needs", {}).items()), i
    before = old["packages"].get(i)
    if before:
        def files(x): return [(f["dest"], f["sha256"]) for f in x["files"]]
        assert files(p) == files(before) and p.get("frontend") == before.get("frontend"), f"{i} has changed: it needs a new id"
        assert {v[0] for v in before.get("voices", [])} <= {v[0] for v in p.get("voices", [])}, f"{i} has lost a speaker"
voices = [v[0] for p in packages.values() for v in p.get("voices", [])]
assert len(voices) == len(set(voices)), "two speakers have one id"
for i, d in dictionaries.items():
    assert ID.fullmatch(i) and d["src"].startswith("https://") and HASH.fullmatch(d["sha256"]) and d["size"] > 0 and d["entries"] > 0, i
    assert all(d.get(k) for k in ("language", "name", "license", "author", "url")), i
    assert all(abilities.get(n, 0) >= level for n, level in d.get("needs", {}).items()), i
    before = old.get("dictionaries", {}).get(i)
    assert not before or before["sha256"] == d["sha256"], f"dictionary {i} has changed: it needs a new id"
gone = set(old["packages"]) - set(packages)
version = max(old["version"], catalog.get("version", 0)) + 1
version = max(version, int(datetime.date.today().strftime("%Y%m%d01")))
catalog = {"format": 1, "version": version, "packages": packages}
(ASSETS / "catalog.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=1))
Path(sys.argv[1]).write_text(json.dumps({**catalog, "samples": samples, "dictionaries": dictionaries}, ensure_ascii=False, separators=(",", ":")))
print(f"list {version}: {len(packages)} packages, {len(voices)} speakers, {len(set(packages) - set(old['packages']))} new packages, {len(dictionaries)} dictionaries, gone: {', '.join(gone) or 'none'}")
