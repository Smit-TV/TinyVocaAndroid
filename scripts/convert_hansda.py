"""ONNX copies of Tamal Hansda's very small Indian voices (Apache-2.0), which are tiny-voca with a small network that corrects the
sound at the end: tiny-voca's own faster graph with that network, compared with the author's code. For Bengali also what its text
needs: the pronunciations as lexicon.tsv and the network for other words as g2p.npz.

Usage: convert_hansda.py LANGUAGE TINY_VOCA_SRC AUTHOR_REPOSITORY VOICE_FOLDER OUT_DIR     (LANGUAGE: bn, gu, hi or ml)
Needs torch, onnx and onnxruntime. Weights are read with weights_only. Read the author's code first, and run without network."""
import hashlib, importlib, json, sys, types
from pathlib import Path
import numpy as np, onnxruntime as ort, torch
from torch.nn import functional as F

language, upstream, author, voice, out = sys.argv[1:]
voice, out = Path(voice), Path(out); out.mkdir(parents=True, exist_ok=True)
torch.set_num_threads(4)
state = torch.load(next(voice.glob("*fp32.pt")), map_location="cpu", weights_only=True)
symbols = tuple(state["frontend"]["symbols"])
FIRST = 17  # five special ones and twelve marks before the sounds
vowels = ("O", "E", "a", "i", "u", "e", "o", "i^", "u^", "e^", "o^") if language == "bn" else tuple(s for s in symbols[FIRST:] if s[0] in "aɑɐɒæəɘɚɛɜɞeɤɪiɨɯoɔøɵœɶʊuʉʌyɶ")


def package(name, folder):
    module = types.ModuleType(name); module.__path__ = [str(folder)]; sys.modules[name] = module


package("tiny_voca", Path(author) / "src/tiny_voca")
text = importlib.import_module("tiny_voca.text")
text.register_language_frontend(types.SimpleNamespace(symbols=symbols, ids={s: i for i, s in enumerate(symbols)}, vowel_ids=frozenset(symbols.index(v) for v in vowels),
                                                      identity={"symbols": symbols}))
sys.path.insert(0, str(Path(author) / "pipeline"))
refiner = importlib.import_module("wave_refiner")
reference = refiner.RefinedVoice(state["config"]); reference.load_state_dict(state["model"], strict=True); reference.eval().requires_grad_(False)

for name in [m for m in sys.modules if m.split(".")[0] == "tiny_voca"]:
    del sys.modules[name]
package("tiny_voca", Path(upstream) / "tiny_voca")
text = importlib.import_module("tiny_voca.text")
importlib.import_module("tiny_voca.config").Config.__post_init__ = lambda self: None
text.SYMBOLS, text.SYMBOL_TO_ID, text.VOWELS = symbols, {s: i for i, s in enumerate(symbols)}, vowels
text.PHONE_IDS = frozenset(range(FIRST, len(symbols))) | {4}
base, export = importlib.import_module("tiny_voca.model"), importlib.import_module("tiny_voca.export")
model = base.TinyVoca(importlib.import_module("tiny_voca.config").Config.from_dict(state["config"]))
model.load_state_dict({k: v for k, v in state["model"].items() if not k.startswith("vocoder.refiner.")}, strict=True)
model.eval()
assert (model.phone_tokens == reference.phone_tokens).all() and (model.vowel_tokens == reference.vowel_tokens).all()
c = model.config


class Refined(export.Exportable):
    def _vocoder(self, hidden, f0, total, noise):
        wave, r = super()._vocoder(hidden, f0, total, noise), reference.vocoder.refiner
        x = r.input(torch.cat((wave[:, None], F.interpolate(r.condition(hidden).transpose(1, 2), scale_factor=float(c.hop), mode="linear", align_corners=False)), 1))
        for layer in r.layers:
            x = x + layer(x)
        return wave + 0.08 * r.output(x)[:, 0].tanh()


export.Exportable = Refined
export.export(model, out / "compare.onnx", external_noise=True, optimized=True)
export.export(model, out / "model.onnx", optimized=True)
session = ort.InferenceSession(str(out / "compare.onnx"))
rng = torch.Generator().manual_seed(1)
for n in (4, 12, 60, 200):
    ids = torch.tensor([[1] + [int(torch.randint(FIRST, len(symbols), (1,), generator=rng)) if i % 5 else 3 for i in range(1, n)] + [2]])
    a, _, d = reference.synthesize(ids, torch.zeros_like(ids), torch.tensor([ids.shape[1]]), torch.tensor([0]), seed=5)
    noise = torch.randn(int(d["durations"].sum()) * c.hop, generator=torch.Generator().manual_seed(5))[None]
    w, lengths = session.run(None, {"tokens": ids.numpy(), "stress": np.zeros_like(ids.numpy()), "voice": np.array([0]), "speed": np.ones(1, np.float32),
                                    "pitch_shift": np.zeros(1, np.float32), "pitch_range": np.ones(1, np.float32), "noise": noise.numpy()})
    a = a[0].numpy()
    print(language, ids.shape[1], "symbols, lengths", "same," if (lengths == d["durations"].numpy()).all() else "differ,", f"difference {10 * np.log10(((w[0] - a) ** 2).mean() / (a ** 2).mean()):.0f} dB")
(out / "compare.onnx").unlink()
json.dump({"sample_rate": c.sample_rate, "hop": c.hop, "voices": list(c.speakers), "symbols": list(symbols), "max_tokens": c.max_tokens, "max_frames": c.max_frames,
           "frontend_fingerprint": hashlib.sha256(json.dumps(list(symbols), ensure_ascii=False).encode()).hexdigest(),
           "inputs": list(export.INPUTS), "outputs": list(export.OUTPUTS)}, open(out / "model.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

if language == "bn":
    words = json.loads((voice / "frontend/pronunciations.json").read_text(encoding="utf-8"))
    assert all(p in symbols for phones in words.values() for p in phones)
    (out / "lexicon.tsv").write_text("".join(f"{w}\t{' '.join(p)}\n" for w, p in sorted(words.items())), encoding="utf-8")
    g = torch.load(voice / "frontend/phonemizer.pt", map_location="cpu", weights_only=True)
    phones = [""] * len(g["phones"])
    for i, p in (enumerate(g["phones"]) if isinstance(g["phones"], (list, tuple)) else ((i, p) for p, i in g["phones"].items())):
        phones[i] = p
    np.savez_compressed(out / "g2p.npz", graphemes=np.array([f"{c}\t{i}" for c, i in g["graphemes"].items()]), phones=np.array(phones),
                        **{k: v.half().numpy() for k, v in g["weights"].items()})
    sys.path.insert(0, str(Path(author) / "pipeline"))
    network = importlib.import_module("g2p_model")
    m = network.GraphemeToPhone(**g["config"]).eval(); m.load_state_dict({k: v.half().float() for k, v in g["weights"].items()})
    said = {}
    for w in ["বাংলাদেশী", "কম্পিউটারগুলো", "অ্যান্ড্রয়েডে", "ঝটপটানি", "কখগঘ", "স্ক্রিনরিডার"]:
        ids = m.predict(torch.tensor([network.encode_word(w, g["graphemes"])]), 60)[0].tolist()
        said[w] = [phones[i] for i in ids[:ids.index(2)]]
    json.dump(said, open(out / "g2p_check.json", "w"), ensure_ascii=False)
