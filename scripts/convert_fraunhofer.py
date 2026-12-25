"""Fraunhofer IEM's tiny-voca-de-en (64 designed voices, German and English) as the ONNX model this app runs: tiny-voca's own
faster graph (`--optimized` of its export.py), with the 88 symbols of the model, compared with the published model code.

Usage: convert_fraunhofer.py DESIGNED_TTS_SRC TINY_VOCA_PARENT MODEL_DIR OUT_DIR
  DESIGNED_TTS_SRC  the folder src of the published code (its designed_tts/vendor/voca is read)
  TINY_VOCA_PARENT  folder with the package tiny_voca of github.com/n4ze3m/tiny-voca (2026-11-29 or later)
Writes model.onnx (shared by both languages), en.json and de.json. Read the published code first, and run without network."""
import hashlib, importlib, json, sys, types
from pathlib import Path
import numpy as np
import torch
from safetensors.torch import load_file

source, upstream, folder, out = map(Path, sys.argv[1:])
out.mkdir(parents=True, exist_ok=True)
torch.set_num_threads(4)
author = types.ModuleType("author")
author.__path__ = [str(source / "designed_tts/vendor/voca")]
sys.modules["author"] = author
own, front, settings = (importlib.import_module(f"author.{n}") for n in ("model", "text", "config"))
config = json.loads((folder / "config.json").read_text(encoding="utf-8"))["config"]
weights = load_file(folder / "model.safetensors")
reference = own.TinyVoca(settings.Config.from_dict(dict(config)))
print("load:", reference.load_state_dict(weights, strict=False))
reference.eval()

sys.path.insert(0, str(upstream))
text, base, export = (importlib.import_module(f"tiny_voca.{name}") for name in ("text", "model", "export"))
for module in (text, base, export):
    for name, value in (("SYMBOLS", front.SYMBOLS), ("SYMBOL_TO_ID", front.SYMBOL_TO_ID), ("PHONE_IDS", front.PHONE_IDS),
                        ("VOWELS", front.VOWELS), ("VOWEL_SET", front.VOWEL_SET)):
        if hasattr(module, name):
            setattr(module, name, value)
model = base.TinyVoca(base.Config.from_dict(dict(config)))
print("load:", model.load_state_dict(reference.state_dict(), strict=False))
assert torch.equal(model.vowel_tokens, reference.vowel_tokens) and torch.equal(model.phone_tokens, reference.phone_tokens)
model.eval()
export.export(model, out / "compare.onnx", external_noise=True, optimized=True)
export.export(model, out / "model.onnx", optimized=True)

c, symbols = model.config, list(front.SYMBOLS)
data = {"sample_rate": c.sample_rate, "hop": c.hop, "voices": list(c.speakers), "symbols": symbols, "max_tokens": c.max_tokens, "max_frames": c.max_frames,
        "inputs": list(export.INPUTS), "outputs": list(export.OUTPUTS)}
fingerprint = hashlib.sha256(json.dumps(symbols, ensure_ascii=False).encode()).hexdigest()
for name, more in (("en", {"frontend": "dizione", "marks": ",.?!;:"}  # the marks its English was trained with
                  ), ("de", {"frontend_fingerprint": fingerprint})):
    json.dump({**data, **more}, open(out / f"{name}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

import onnxruntime as ort
options = ort.SessionOptions()
options.intra_op_num_threads = 4
session = ort.InferenceSession(str(out / "compare.onnx"), options)
rng, phones, differences, lengths_off = torch.Generator().manual_seed(1), sorted(front.PHONE_IDS), [], 0
for n in (4, 12, 60, 200):
    ids = torch.tensor([[1] + [phones[int(torch.randint(len(phones), (1,), generator=rng))] if i % 5 else 3 for i in range(1, n)] + [2]])
    stress = torch.randint(3, ids.shape, generator=rng) * (ids > 16)
    for voice in range(0, len(c.speakers), 5):
        for speed in (1.0, 2.0):
            a, _, d = reference.synthesize(ids, stress, torch.tensor([ids.shape[1]]), torch.tensor([voice]), speed=speed, seed=5)
            noise = torch.randn(int(d["durations"].sum()) * c.hop, generator=torch.Generator().manual_seed(5))[None]
            w, lengths = session.run(None, {"tokens": ids.numpy(), "stress": stress.numpy(), "voice": np.array([voice]), "speed": np.array([speed], np.float32),
                                            "pitch_shift": np.zeros(1, np.float32), "pitch_range": np.ones(1, np.float32), "noise": noise.numpy()})
            if (lengths != d["durations"].numpy()).any():
                lengths_off += 1
            else:
                b = a[0].numpy()
                differences.append((float(np.sqrt(((w[0] - b) ** 2).mean() / (b ** 2).mean())), n, voice, speed))
differences.sort()
print(f"{lengths_off} readings with other lengths; difference of the sound of the others (RMS): median {differences[len(differences) // 2][0]:.5f}, most {differences[-4:]}")
(out / "compare.onnx").unlink()
