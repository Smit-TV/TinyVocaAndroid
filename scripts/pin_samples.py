"""assets/samples.json: where the app finds the voices' samples (the "voices" branch, at SAMPLES_COMMIT) and the SHA-256
of each; "elsewhere" is for the voices of EXTRA_REPO. The samples themselves are not in the app.
Usage: pin_samples.py SAMPLES_DIR EXTRA_SAMPLES_DIR [--some] (samples/ of the two commits; --some: voices whose sample is not
uploaded yet are left out, and their button plays nothing until the voice is downloaded)"""
import hashlib, json, sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from extra_packages import EXTRA_REPO, EXTRA_SAMPLES, RAW, SAMPLES_COMMIT  # noqa: E402

assets = HERE.parent / "app/src/main/assets"
found = {f.stem: hashlib.sha256(f.read_bytes()).hexdigest() for d in sys.argv[1:3] for f in sorted(Path(d).glob("*.ogg"))}
packages = json.loads((assets / "catalog.json").read_text())["packages"].values()
voices = [v[0] for p in packages for v in p.get("voices", [])]
elsewhere = {v[0]: f"{RAW}{EXTRA_REPO}/{EXTRA_SAMPLES}/samples/" for p in packages if p["repo"].endswith(EXTRA_REPO) for v in p["voices"]}
missing = [v for v in voices if v not in found]
if missing and "--some" not in sys.argv:
    raise SystemExit(f"no sample of: {', '.join(missing)}")
base = f"{RAW}Smit-TV/TinyVocaAndroid/{SAMPLES_COMMIT}/samples/"
(assets / "samples.json").write_text(json.dumps({"base": base, "elsewhere": elsewhere, "sha256": {v: found[v] for v in voices if v in found}}, indent=1) + "\n")
print(len(voices) - len(missing), "samples,", len(missing), "missing")
