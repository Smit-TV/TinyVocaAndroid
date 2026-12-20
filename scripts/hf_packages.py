"""Pin extra voice packages (beyond the Linda add-on's catalog) to a Hugging Face revision and write
their catalog entries, every file with its size and SHA-256: from the LFS pointer, or by downloading
small files. Input: scripts/extra_packages.py (PACKAGES); output: scripts/extra_catalog.json."""
import hashlib, json, sys, urllib.request
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from extra_packages import PACKAGES  # noqa: E402

def api(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "tvf-build"}), timeout=60) as r:
        return json.load(r)

def info(repo, rev, path):
    parent = path.rsplit("/", 1)[0] if "/" in path else ""
    for x in api(f"https://huggingface.co/api/models/{repo}/tree/{rev}/{parent}"):
        if x["path"] == path:
            if x.get("lfs"):
                return x["size"], x["lfs"]["oid"]
            data = urllib.request.urlopen(f"https://huggingface.co/{repo}/resolve/{rev}/{path}", timeout=60).read()
            return len(data), hashlib.sha256(data).hexdigest()
    raise SystemExit(f"{repo}@{rev}: no {path}")

out = {}
old = json.loads((HERE / "extra_catalog.json").read_text()) if (HERE / "extra_catalog.json").exists() else {}
for pid, p in PACKAGES.items():
    p = dict(p)
    if not p.get("rev"):
        p["rev"] = api(f"https://huggingface.co/api/models/{p['repo']}")["sha"]
    if pid in old and old[pid]["rev"] == p["rev"] and len(old[pid]["files"]) == len(p["files"]):
        out[pid] = old[pid]; continue
    files = []
    for src, dest in p.pop("files").items():
        size, sha = info(p["repo"], p["rev"], src)
        files.append({"src": src, "dest": dest, "size": size, "sha256": sha})
    p["files"] = files
    p["size"] = sum(f["size"] for f in files)
    out[pid] = p
    print(pid, p["rev"][:8], f"{p['size'] / 1e6:.1f} MB", flush=True)
(HERE / "extra_catalog.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
