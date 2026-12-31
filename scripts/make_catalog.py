"""The APK's catalog: the public packages of the add-on's catalog (local test voices are left out),
with the locale each language is listed under. Converted voices that are not on the voices branch yet
are left out too, unless "all" is the third argument (for tests, with their files put in place by hand)."""
import json, sys
from pathlib import Path

LOCALES = {"ne": "ne-NP", "en": "en-US", "ru": "ru-RU", "fr": "fr-FR", "es": "es-ES", "nl": "nl-NL", "tr": "tr-TR",
           "si": "si-LK", "lg": "lg-UG", "ar": "ar-001", "kk": "kk-KZ"}
EXTRA = Path(__file__).with_name("extra_catalog.json")  # packages beyond the add-on's (hf_packages.py)
src = json.loads(Path(sys.argv[1]).read_text())
packages = {}
for pid, p in src["packages"].items():
    if p.get("repo") == "local" or p.get("local"):
        continue
    p = dict(p)
    p["locale"] = p.get("locale") or LOCALES[p["language"]]
    packages[pid] = p
if EXTRA.exists():
    for pid, p in json.loads(EXTRA.read_text()).items():
        if p["rev"] == "pending" and sys.argv[3:] != ["all"]:
            continue
        p["locale"] = p.get("locale") or LOCALES[p["language"]]
        packages[pid] = p
gains = json.loads(Path(__file__).with_name("voice_gains.json").read_text())  # speaker -> gain (voice_gains.py)
for p in packages.values():
    if "voices" in p:
        p["voices"] = [v[:4] + ([gains[v[0]]] if v[0] in gains else []) for v in p["voices"]]
# "version" is the number of the list (publish_list.py raises it): the app reads it from the first lines
out = Path(sys.argv[2])
version = json.loads(out.read_text()).get("version", 1) if out.exists() else 1
out.write_text(json.dumps({"format": 1, "version": version, "packages": packages}, ensure_ascii=False, indent=1))
print(len(packages), "packages:", ", ".join(packages))
