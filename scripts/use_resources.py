"""Let assets/catalog.json take the voice files from the releases of github.com/Smit-TV/TinyVocaResources.
Usage: use_resources.py [RELEASE ...]    (default: voices-1); run it after make_catalog.py, needs the program gh
An asset is named PACKAGE.DEST, with "__" for "/". Only a file whose SHA-256, as GitHub gives it, is that of the catalog is taken from
there; the others keep their addresses. Installed voices stay installed, for they are known by "dest" and "sha256" (VoiceList.mustKeep)."""
import json, subprocess, sys
from pathlib import Path

REPO = "Smit-TV/TinyVocaResources"
CATALOG = Path(__file__).parent.parent / "app/src/main/assets/catalog.json"
assets = {}
for release in sys.argv[1:] or ["voices-1"]:
    ident = subprocess.run(["gh", "api", f"repos/{REPO}/releases/tags/{release}", "-q", ".id"], check=True, capture_output=True, text=True).stdout.strip()
    lines = subprocess.run(["gh", "api", "--paginate", f"repos/{REPO}/releases/{ident}/assets?per_page=100", "-q",
                            '.[] | select(.state == "uploaded") | [.name, .size, .digest, .browser_download_url] | @tsv'],
                           check=True, capture_output=True, text=True).stdout.splitlines()
    assets.update({name: (int(size), digest, url) for name, size, digest, url in (line.split("\t") for line in lines)})
catalog = json.loads(CATALOG.read_text())
moved, wrong, elsewhere = 0, [], {}
for i, p in catalog["packages"].items():
    for f in p["files"]:
        asset = assets.get(f"{i}.{f['dest'].replace('/', '__')}")
        if not asset:
            elsewhere.setdefault(i, []).append(f["dest"])
        elif asset[:2] == (f["size"], "sha256:" + f["sha256"]):
            f["src"], moved = asset[2], moved + 1
        else:
            wrong.append((i, f["dest"], asset))
CATALOG.write_text(json.dumps(catalog, ensure_ascii=False, indent=1))
print(f"{len(assets)} assets, {moved} files taken from there; not there: {', '.join(elsewhere) or 'none'}; another content: {wrong or 'none'}")
