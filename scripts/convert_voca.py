"""ONNX copies of tiny-voca models published only as PyTorch weights: tiny-voca's own faster graph (`--optimized` of its
export.py), with the symbols and tones of the model's own front end, compared with the author's model.

Usage: convert_voca.py KIND TINY_VOCA_SRC AUTHOR_SRC CHECKPOINT OUT_DIR
  KIND           zh-song, zh-warm or zh-allen
  TINY_VOCA_SRC  folder with the package tiny_voca of github.com/n4ze3m/tiny-voca (2026-11-29 or later)
  AUTHOR_SRC     folder with the author's package
Needs torch, onnx and onnxruntime. Weights are read with weights_only. Read the author's code first, and run without network."""
import hashlib, importlib, json, sys, types
from pathlib import Path
from unittest import mock
import torch

kind, upstream, author, checkpoint, out = sys.argv[1:]
out = Path(out)
out.mkdir(parents=True, exist_ok=True)
torch.set_num_threads(4)
for name in ("cn2an", "jieba", "jieba.posseg", "pypinyin"):  # only the symbols are needed of the front ends
    sys.modules[name] = mock.MagicMock()


def package(name, folder):
    module = types.ModuleType(name)
    module.__path__ = [str(folder)]
    sys.modules[name] = module


# the author's model, under a name of its own
if kind == "zh-allen":
    package("author", Path(author) / "tiny_voca_chinese")
    package("author._vendor", Path(author) / "tiny_voca_chinese/_vendor")
    own = importlib.import_module("author._vendor.tiny_voca.model")
    front, config_class = importlib.import_module("author.symbols"), own.Config
else:
    import os
    os.environ["TINY_VOCA_FRONTEND" if kind == "zh-song" else "TINY_VOCA_LANG"] = "zh"
    package("author", Path(author) / "tiny_voca")
    own = importlib.import_module("author.model")
    front, config_class = importlib.import_module("author.text"), own.Config
state = torch.load(checkpoint, map_location="cpu", weights_only=True)
config = dict(state["config"])
reference = own.TinyVoca(config_class.from_dict(dict(config)))
reference.load_state_dict(state["model"], strict=True)
reference.eval()

sys.path.insert(0, upstream)
__import__("os").environ.pop("TINY_VOCA_FRONTEND", None)  # the newer tiny-voca refuses a name it does not know
text, base, export = (importlib.import_module(f"tiny_voca.{name}") for name in ("text", "model", "export"))
for module in (text, base, export):
    for name in ("SYMBOLS", "SYMBOL_TO_ID", "PHONE_IDS", "VOWELS"):
        if hasattr(module, name):
            setattr(module, name, getattr(front, name))
levels = config.pop("stress_levels", 3)
model = base.TinyVoca(base.Config.from_dict(config))
model.stress = torch.nn.Embedding(levels, model.config.channels)
model.load_state_dict(state["model"], strict=True)
model.eval()

if kind == "zh-warm":  # its synthesis takes the median of five frames of the voicing and the mean of five of the energy
    class Steady(torch.nn.Module):
        def __init__(self, head):
            super().__init__()
            self.head = head

        def forward(self, hidden):
            p = self.head(hidden)
            wide = torch.cat((p[:, :1], p[:, :1], p, p[:, -1:], p[:, -1:]), 1)
            five = torch.stack([wide[:, i:wide.shape[1] - 4 + i, 1:] for i in range(5)], -1)
            return torch.stack((p[..., 0], five[:, :, 0].topk(3, -1).values[..., 2], five[:, :, 1].mean(-1)), -1)
    model.prosody_head = Steady(model.prosody_head)

export.export(model, out / "compare.onnx", external_noise=True, optimized=True)
export.export(model, out / "model.onnx", optimized=True)
symbols = list(front.SYMBOLS)
fingerprint = front.frontend_fingerprint() if hasattr(front, "frontend_fingerprint") else hashlib.sha256(json.dumps(symbols, ensure_ascii=False).encode()).hexdigest()
c = model.config
json.dump({"sample_rate": c.sample_rate, "hop": c.hop, "voices": list(c.speakers), "symbols": symbols, "max_tokens": c.max_tokens, "max_frames": c.max_frames,
           "step": state.get("step"), "frontend_fingerprint": fingerprint, "inputs": list(export.INPUTS), "outputs": list(export.OUTPUTS)},
          open(out / "model.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

import numpy as np
import onnxruntime as ort
session = ort.InferenceSession(str(out / "compare.onnx"))
rng, phones = torch.Generator().manual_seed(1), sorted(front.PHONE_IDS)
for n in (4, 12, 60, 200):
    ids = torch.tensor([[1] + [phones[int(torch.randint(len(phones) - 1, (1,), generator=rng))] if i % 5 else 3 for i in range(1, n)] + [2]])
    tones = torch.randint(levels, ids.shape, generator=rng) if levels > 3 else torch.zeros_like(ids)
    for voice in range(len(c.speakers)):
        for speed in (1.0, 2.0):
            a, _, d = reference.synthesize(ids, tones, torch.tensor([ids.shape[1]]), torch.tensor([voice]), speed=speed, seed=5)
            noise = torch.randn(int(d["durations"].sum()) * c.hop, generator=torch.Generator().manual_seed(5))[None]
            w, lengths = session.run(None, {"tokens": ids.numpy(), "stress": tones.numpy(), "voice": np.array([voice]), "speed": np.array([speed], np.float32),
                                            "pitch_shift": np.zeros(1, np.float32), "pitch_range": np.ones(1, np.float32), "noise": noise.numpy()})
            other = int((lengths != d["durations"].numpy()).sum())  # a length just between two whole numbers of frames can round the other way
            difference = float(np.abs(w[0] - a[0].numpy()).max() / np.abs(w).max()) if not other else None
            print(f"{n} symbols, voice {voice}, speed {speed}: {other} lengths differ, sound differs by {difference}")
print(kind, list(c.speakers))
(out / "compare.onnx").unlink()
