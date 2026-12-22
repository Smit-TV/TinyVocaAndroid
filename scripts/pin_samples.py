"""assets/samples.json: where the app finds the voices' samples (the "voices" branch, at SAMPLES_COMMIT) and the SHA-256
of each. The samples themselves are not in the app. Usage: pin_samples.py SAMPLES_DIR (samples/ of that commit)"""
import hashlib, json, sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from extra_packages import RAW, SAMPLES_COMMIT  # noqa: E402

assets = HERE.parent / "app/src/main/assets"
found = {f.stem: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(Path(sys.argv[1]).glob("*.ogg"))}
voices = [v[0] for p in json.loads((assets / "catalog.json").read_text())["packages"].values() for v in p.get("voices", [])]
missing = [v for v in voices if v not in found]
if missing:
    raise SystemExit(f"no sample of: {', '.join(missing)}")
base = f"{RAW}Smit-TV/TinyVocaAndroid/{SAMPLES_COMMIT}/samples/"
(assets / "samples.json").write_text(json.dumps({"base": base, "sha256": {v: found[v] for v in voices}}, indent=1) + "\n")
print(len(voices), "samples")
