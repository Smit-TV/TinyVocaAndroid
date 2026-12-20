"""Speak one sentence with every voice of the APK catalog, with the Tiny Voca Fast add-on's own engine,
and write assets/samples/<voice id>.wav (encoded to Opus by prepare.sh). Packages are installed into
$TINY_VOCA_FAST_DATA (a build folder, not Linda's)."""
import json, sys, wave
from pathlib import Path

ADDON = Path.home() / ".config/linda/addons/tinyVocaFast"
sys.path.insert(0, str(ADDON / "synthDrivers"))
from _tinyVocaFast import engine, voicestore  # noqa: E402

catalog = json.loads(Path(sys.argv[1]).read_text())["packages"]
out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
SENTENCES = json.loads(Path(sys.argv[3]).read_text())
for pid, package in catalog.items():
    if "voices" not in package:
        continue
    if not voicestore.isInstalled(pid):
        print("downloading", pid, flush=True)
        voicestore.install(pid)
engine.refresh()
eng = engine.Engine()
for pid, package in catalog.items():
    for vid, name, gender, index in package.get("voices", []):
        target = out / f"{vid}.wav"
        if target.exists():
            continue
        voice = engine.VOICES_BY_ID[vid]
        pcm = b"".join(eng.synthesize(SENTENCES[package["language"]], voice))
        with wave.open(str(target), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(engine.SAMPLE_RATE); w.writeframes(pcm)
        print(vid, f"{len(pcm) / 48000:.1f} s", flush=True)
