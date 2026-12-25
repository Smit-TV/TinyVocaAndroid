"""Pin extra voice packages (beyond the Linda add-on's catalog) to a revision on Hugging Face or GitHub and write
their catalog entries, every file with its size and SHA-256: from the LFS pointer, or by downloading
small files. Input: scripts/extra_packages.py (PACKAGES); output: scripts/extra_catalog.json."""
import hashlib, json, os, subprocess, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from extra_packages import PACKAGES, RAW  # noqa: E402

def api(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "tvf-build"}), timeout=60) as r:
        return json.load(r)

def info(repo, rev, path):
    if path.startswith(RAW + "Smit-TV/TinyVocaAndroid/"):  # this repository, also a commit not pushed yet
        commit, name = path.removeprefix(RAW + "Smit-TV/TinyVocaAndroid/").split("/", 1)
        if commit == "pending":  # converted, and not on the voices branch yet: TVF_PENDING is where <id>/model.onnx is
            data = (Path(os.environ["TVF_PENDING"]) / name.removeprefix("voices/")).read_bytes()
            return len(data), hashlib.sha256(data).hexdigest()
        data = subprocess.run(["git", "-C", str(HERE), "show", f"{commit}:{name}"], capture_output=True)
        if data.returncode == 0:
            return len(data.stdout), hashlib.sha256(data.stdout).hexdigest()
    if path.startswith("https://"):  # GitHub: a release file, or a file of one commit
        data = urllib.request.urlopen(path, timeout=60).read()
        return len(data), hashlib.sha256(data).hexdigest()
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
new = {pid: p for pid, p in PACKAGES.items() if p.get("rev") and not (pid in old and old[pid]["rev"] == p["rev"] != "pending" and len(old[pid]["files"]) == len(p["files"]))}
with ThreadPoolExecutor(8) as pool:
    jobs = {pid: [pool.submit(info, p["repo"], p["rev"], src) for src in p["files"]] for pid, p in new.items()}
    found = {pid: [j.result() for j in js] for pid, js in jobs.items()}
for pid, p in PACKAGES.items():
    p = dict(p)
    if not p.get("rev") and pid in old:
        p["rev"] = old[pid]["rev"]  # a newer one only when it is written in extra_packages.py, after a look at it
    if not p.get("rev"):
        p["rev"] = api(f"https://huggingface.co/api/models/{p['repo']}")["sha"]
        found[pid] = [info(p["repo"], p["rev"], src) for src in p["files"]]
    if pid in old and old[pid]["rev"] == p["rev"] != "pending" and len(old[pid]["files"]) == len(p["files"]):
        out[pid] = {**p, "files": old[pid]["files"], "size": old[pid]["size"]}; continue
    wanted = p.pop("files")
    files = [{"src": src, "dest": dest, "size": size, "sha256": sha}
             for (src, dest), (size, sha) in zip(wanted.items(), found[pid])]
    p["files"] = files
    p["size"] = sum(f["size"] for f in files)
    out[pid] = p
    print(pid, p["rev"][:8], f"{p['size'] / 1e6:.1f} MB", flush=True)
(HERE / "extra_catalog.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
