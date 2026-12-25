"""How much each voice is raised so that all are about equally loud: scripts/voice_gains.json, which make_catalog.py puts
into the catalog. Usage: voice_gains.py catalog.json FOLDER...  The folders have recordings (ogg or wav, named after the
speaker) as the models make them: from make_samples2.py with a catalog without any "gain". Later folders win.
Measured is the level that the loudest tenth of the speech exceeds. Loud voices stay as they are. Needs ffmpeg and numpy."""
import json, subprocess, sys
from pathlib import Path
import numpy as np

TARGET = -13.0  # dB; most of the voices are near it
MOST = 12.0

def level(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", "24000", "-"], capture_output=True, check=True).stdout
    wave = np.frombuffer(raw, "<f4")
    power = np.sqrt((wave[:len(wave) // 480 * 480].reshape(-1, 480) ** 2).mean(1))
    return 20 * np.log10(np.percentile(power[power > 0.1 * power.max()], 90))

packages = json.loads(Path(sys.argv[1]).read_text())["packages"].values()
files = {f.stem: f for folder in sys.argv[2:] for f in sorted(Path(folder).iterdir()) if f.suffix in (".ogg", ".wav")}
gains = {}
for p in packages:
    for voice in p.get("voices", []):
        gain = min(MOST, max(p.get("gain", 1), 10 ** ((TARGET - level(files[voice[0]])) / 20)))
        if gain > 1.1:
            gains[voice[0]] = round(float(gain), 1)
Path(__file__).with_name("voice_gains.json").write_text(json.dumps(gains, indent=1) + "\n")
print(len(gains), "voices are raised")
