"""ONNX copies of two English tiny-voca models published only as PyTorch weights, made with tiny-voca's own faster graph and compared
with the author's model. Both are read by dizione, the app's English front end, and get its 76 symbols in its order.
  lj        narendrati-ml/awaaz-lite: tiny-voca with a third voice; only that voice is kept
  nivedita  Hansda/english-voice-compact: a very small one, with a network that corrects the sound at the end (as convert_hansda.py)

Usage: convert_english.py KIND TINY_VOCA_SRC AUTHOR_REPOSITORY CHECKPOINT OUT_DIR     (AUTHOR_REPOSITORY: for nivedita)
Needs torch, onnx and onnxruntime. Weights are read with weights_only. Read the author's code first, and run without network."""
import importlib, json, sys, types
from pathlib import Path
import numpy as np, onnxruntime as ort, torch
from torch.nn import functional as F

kind, upstream, author, checkpoint, out = sys.argv[1:]
out = Path(out); out.mkdir(parents=True, exist_ok=True)
torch.set_num_threads(4)
state = torch.load(checkpoint, map_location="cpu", weights_only=True)
weights, config = dict(state["model"]), dict(state["config"])
sys.path.insert(0, upstream)
refiner = None
if kind == "nivedita":
    sys.path.insert(0, str(Path(author) / "pipeline"))
text, base, export = (importlib.import_module(f"tiny_voca.{name}") for name in ("text", "model", "export"))
Config = importlib.import_module("tiny_voca.config").Config
Config.__post_init__ = lambda self: None
symbols, theirs = list(text.SYMBOLS), list(state["frontend"]["symbols"])
order = [theirs.index(s) for s in symbols]  # every one of dizione's must be there
for name in ("tokens.weight",):
    weights[name] = weights[name][order]
config["vocab_size"] = len(symbols)
if kind == "lj":
    voice = list(config["speakers"]).index("LJ")
    for name in ("voices.weight", "frame_voices.weight"):
        weights[name] = weights[name][voice:voice + 1]
    config["speakers"] = ("LJ",)
else:
    sys.modules["tiny_voca.weight_storage"] = types.SimpleNamespace(pack_weights=None)  # only its training needs it
    refiner = importlib.import_module("wave_refiner")
model = base.TinyVoca(Config.from_dict(config))
tables = {k: v for k, v in model.state_dict().items() if k in weights and v.shape != weights[k].shape}
print("tables of other sizes:", list(tables))
own = {k: v for k, v in weights.items() if not k.startswith("vocoder.refiner.")}
missing = model.load_state_dict(own, strict=False)
print("missing", missing.missing_keys, "unexpected", missing.unexpected_keys)
assert not missing.missing_keys and not missing.unexpected_keys
model.eval()
c = model.config
if refiner:
    whole = refiner.RefinedVoice(dict(config)); whole.load_state_dict(weights, strict=True)
    whole.eval().requires_grad_(False)

    class Refined(export.Exportable):
        def _vocoder(self, hidden, f0, total, noise):
            wave, r = super()._vocoder(hidden, f0, total, noise), whole.vocoder.refiner
            x = r.input(torch.cat((wave[:, None], F.interpolate(r.condition(hidden).transpose(1, 2), scale_factor=float(c.hop), mode="linear", align_corners=False)), 1))
            for layer in r.layers:
                x = x + layer(x)
            return wave + 0.08 * r.output(x)[:, 0].tanh()
    export.Exportable, reference = Refined, whole
else:
    reference = model
export.export(model, out / "compare.onnx", external_noise=True, optimized=True)
export.export(model, out / "model.onnx", optimized=True)
session = ort.InferenceSession(str(out / "compare.onnx"))
rng, phones = torch.Generator().manual_seed(1), sorted(text.PHONE_IDS)
for n in (4, 12, 60, 200):
    ids = torch.tensor([[1] + [phones[int(torch.randint(len(phones) - 1, (1,), generator=rng))] if i % 5 else 3 for i in range(1, n)] + [2]])
    stress = torch.randint(3, ids.shape, generator=rng)
    a, _, d = reference.synthesize(ids, stress, torch.tensor([ids.shape[1]]), torch.tensor([0]), seed=5)
    noise = torch.randn(int(d["durations"].sum()) * c.hop, generator=torch.Generator().manual_seed(5))[None]
    w, lengths = session.run(None, {"tokens": ids.numpy(), "stress": stress.numpy(), "voice": np.array([0]), "speed": np.ones(1, np.float32),
                                    "pitch_shift": np.zeros(1, np.float32), "pitch_range": np.ones(1, np.float32), "noise": noise.numpy()})
    a = a[0].numpy()
    print(kind, ids.shape[1], "symbols, lengths", "same," if (lengths == d["durations"].numpy()).all() else "differ,", f"difference {10 * np.log10(((w[0] - a) ** 2).mean() / (a ** 2).mean()):.0f} dB")
(out / "compare.onnx").unlink()
json.dump({"sample_rate": c.sample_rate, "hop": c.hop, "voices": list(c.speakers), "symbols": symbols, "max_tokens": c.max_tokens, "max_frames": c.max_frames,
           "frontend": "dizione", "inputs": list(export.INPUTS), "outputs": list(export.OUTPUTS)}, open(out / "model.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
