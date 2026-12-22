"""The APK's catalog: the public packages of the add-on's catalog (local test voices are left out),
with the locale each language is listed under."""
import json, sys
from pathlib import Path

LOCALES = {"en": "en-US", "ru": "ru-RU", "fr": "fr-FR", "es": "es-ES", "nl": "nl-NL", "tr": "tr-TR",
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
        p["locale"] = p.get("locale") or LOCALES[p["language"]]
        packages[pid] = p
Path(sys.argv[2]).write_text(json.dumps({"format": 1, "packages": packages}, ensure_ascii=False, indent=1))
print(len(packages), "packages:", ", ".join(packages))
