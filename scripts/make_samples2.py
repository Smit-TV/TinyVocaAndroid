"""Samples for packages the Linda add-on does not have: spoken through the APK's own front ends
(python/tvf/api.py) and the model, shaped like the add-on's engine (trim, fade, 120 ms between
sentences). Usage: make_samples2.py catalog.json out_dir sentences.json [package ...]
Needs a Python with onnxruntime and numpy; eSpeak from TVF_ESPEAK_LIB/TVF_ESPEAK_DATA."""
import json, os, subprocess, sys, wave
from pathlib import Path
import numpy as np
import onnxruntime as ort  # the real one, before python/ (which has the Android stand-in) is on the path

ROOT = Path(__file__).parents[1]
VOICES = ROOT / "build/voices"
LIB = Path.home() / ".config/linda/addons/tinyVocaFast/lib"
os.environ.setdefault("TVF_ESPEAK_LIB", str(ROOT / "native/build-host/src/libespeak-ng/libespeak-ng.so"))
os.environ.setdefault("TVF_ESPEAK_DATA", str(LIB / "espeakng_loader/espeak-ng-data"))
sys.path.insert(0, str(ROOT / "app/src/main/python"))
sys.modules["onnxruntime"] = ort
from tvf import api, js  # noqa: E402

def run_js(language, text):
    """Korean and Japanese: what JsFrontEnd.kt does, with Node.js in a box without network or the home folder."""
    script = """delete globalThis.module; const fs = require("fs"), vm = require("vm"), [l, t] = process.argv.slice(1);
        for (const f of [l + "/normalize.js", l + "/g2p.js", "tvf.js"]) vm.runInThisContext(fs.readFileSync("/js/" + f, "utf8"));
        process.stdout.write(tvfRead(l, t));"""
    box = ["bwrap", "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib", "/lib64", "--symlink", "usr/bin", "/bin",
           "--dev", "/dev", "--proc", "/proc", "--ro-bind", str(ROOT / "app/src/main/assets/js"), "/js", "--unshare-all", "--clearenv", "--chdir", "/"]
    return subprocess.run([*box, "/usr/bin/node", "-e", script, language, text], check=True, capture_output=True, text=True).stdout

js.run = run_js
STRESS = {1: (1.15, 1, 1, 1.5, .3), 2: (.75, .45, .5, -.8, -.3), 3: (.65, .35, .35, -.8, -.6), 5: (.8, 1, 1, -.8, -.3)}  # as in Engine.kt
def stress_row(packed):
    level, place = packed >> 8, packed >> 4 & 15
    if level not in STRESS: return (0. if level == 4 else 1., 0., 0.)
    row = STRESS[level]
    return (max(.3, row[place] if place < 3 else 1), row[3], row[4])

RATE = 24000
def trim(w, lead, tail=0.08, th=0.004):
    loud = np.flatnonzero(np.abs(w) > th)
    if not loud.size: return w[:0]
    return w[max(0, loud[0] - int(lead * RATE)):min(w.size, loud[-1] + int(tail * RATE))]
def fade(w):
    w = w.astype(np.float32).copy(); n = w.size; a = min(n // 2, 96); b = min(n // 2, 192)
    if a: w[:a] *= np.linspace(0, 1, a, endpoint=False)
    if b: w[n - b:] *= np.linspace(1, 0, b)
    return w

catalog = json.loads(Path(sys.argv[1]).read_text())["packages"]
out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
sentences = json.loads(Path(sys.argv[3]).read_text())
only = set(sys.argv[4:])
api.set_dictionary(str(VOICES / "en-phonemizer/phonemizer"))
for pid, p in catalog.items():
    if "voices" not in p or (only and pid not in only):
        continue
    cfg = VOICES / pid / "model.json"
    session = ort.InferenceSession(str(VOICES / pid / "model.onnx"), providers=["CPUExecutionProvider"])
    names = {i.name for i in session.get_inputs()}
    speed = 1.2 if p["frontend"] == "vanya" else 1.0
    for vid, name, gender, index in p["voices"]:
        target = out / f"{vid}.wav"
        if target.exists(): continue
        pieces = []
        for k, (ids, stress) in enumerate(api.encode(p["frontend"], str(cfg) if cfg.exists() else None, sentences[p["language"]], p["language"], whole=False)):
            n = len(ids); one = lambda v: np.array([v], np.float32)
            feed = {"tokens": np.array([ids], np.int64), "stress": np.array([stress], np.int64), "voice": np.array([index], np.int64),
                    "speed": one(speed), "pitch_shift": one(0.0), "pitch_range": one(1.0)}
            feed["style"] = np.zeros(1, np.int64)
            if "voice_boost" in names:
                noise = np.random.default_rng(k).standard_normal((1, 256 * min(3000, 16 * n + 64)), dtype=np.float32)
                feed.update(noise=noise, pitch_offset=np.zeros((1, 1), np.float32), voice_boost=np.zeros((1, 1), np.float32))
            elif "phoneme_ids" in names:
                feed.update(phoneme_ids=feed["tokens"], tone_ids=feed["stress"] & 15, syl_pos=feed["stress"] >> 4 & 15, voice_id=feed["voice"],
                            stress=np.array([[stress_row(x) for x in stress]], np.float32), pause=one(1.0))
            elif "pitch_offset" in names: feed["pitch_offset"] = np.zeros((1, n), np.float32)
            result = session.run(None, {k2: v for k2, v in feed.items() if k2 in names})
            wave_ = result[0].reshape(-1)
            if p["frontend"] == "fork:sw": wave_ = wave_[result[1][0][0] * 256:wave_.size - result[1][0][-1] * 256]
            w = fade(trim(wave_, 0.0 if k == 0 else 0.03))
            if pieces: pieces.append(np.zeros(int(0.12 * RATE), np.float32))
            pieces.append(w)
        w = np.concatenate(pieces) * p.get("gain", 1); peak = float(np.abs(w).max())
        pcm = (np.clip(w * (0.99 / peak if peak > 0.99 else 1), -1, 1) * 32767).astype("<i2").tobytes()
        with wave.open(str(target), "wb") as f:
            f.setnchannels(1); f.setsampwidth(2); f.setframerate(RATE); f.writeframes(pcm)
        print(vid, f"{len(pcm) / 48000:.1f} s", flush=True)
