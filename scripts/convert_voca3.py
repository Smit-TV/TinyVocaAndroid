"""ONNX copies of three more models published only as PyTorch weights, made with tiny-voca's own faster graph and compared with the
author's model:
  lumo    repli-ai/lumo-uzbek-tts, 4 voices, 10 million parameters
  sarah   RustyDrops/esp32s3-tts, 1 English voice
  small   andrijaster/small_tts, 88 voices, 8 languages. Of its 704 pairs of voice and language the 88 are kept in which a voice speaks
          the language it was recorded in; the two tables of a pair (voice, language) become one row.

Usage: convert_voca3.py KIND TINY_VOCA_SRC AUTHOR_SRC CHECKPOINT OUT_DIR   (folders with the package tiny_voca; AUTHOR_SRC of sarah: TINY_VOCA_SRC)
Needs torch, onnx and onnxruntime. Weights are read with weights_only. Read the author's code first, and run without network."""
import importlib, json, os, sys, types
from pathlib import Path
import numpy as np, onnxruntime as ort, torch

kind, upstream, author, checkpoint, out = sys.argv[1:]
out = Path(out); out.mkdir(parents=True, exist_ok=True)
torch.set_num_threads(4)
package = types.ModuleType("author"); package.__path__ = [str(Path(author) / "tiny_voca")]; sys.modules["author"] = package
own, front = importlib.import_module("author.model"), importlib.import_module("author.text")
state = torch.load(checkpoint, map_location="cpu", weights_only=True)
reference = own.TinyVoca(importlib.import_module("author.config").Config.from_dict(state["config"]))
reference.load_state_dict(state["model"], strict=True); reference.eval()
config, weights = dict(state["config"]), dict(state["model"])
symbols = list(state["frontend"]["symbols"]) if "frontend" in state else list(front.SYMBOLS)
assert symbols == list(front.SYMBOLS)
sys.path.insert(0, upstream)
Config = importlib.import_module("tiny_voca.config").Config
Config.__post_init__ = lambda self: None  # it compares with the symbols of the English front end
text, base, export = (importlib.import_module(f"tiny_voca.{name}") for name in ("text", "model", "export"))
for module in (text, base, export):
    for name in ("SYMBOLS", "SYMBOL_TO_ID", "PHONE_IDS", "VOWELS"):
        if hasattr(module, name): setattr(module, name, getattr(front, name))
speakers = list(config["speakers"]); kept = list(range(len(speakers))); levels = len(weights["stress.weight"])
if kind == "small":
    def native(pair):  # fleurs_de_f01_de, or one of the five single recordings
        voice, language = pair.rsplit("_", 1)
        return language == (voice.split("_")[1] if voice.startswith("fleurs") else
                            {"ljspeech": "en", "thorsten": "de", "siwis": "fr", "clartts": "ar", "sr": "sr"}[voice.split("_")[0]])
    kept = sorted((i for i, s in enumerate(speakers) if native(s)), key=lambda i: (front.LANGUAGES.index(speakers[i][-2:]), speakers[i]))
    voice, language = reference.voice_index[kept], reference.language_index[kept]
    weights["voices.weight"] = weights["voices.weight"][voice] + weights.pop("languages.weight")[language]
    weights["frame_voices.weight"] = weights["frame_voices.weight"][voice]
    assert not config.pop("pitch_offsets"); taps = config.pop("pitch_filter")
    for name in ("stress_levels", "shared_voice", "chunk_words", "voice_dim"): config.pop(name)
config["speakers"] = tuple(speakers[i] for i in kept)
model = base.TinyVoca(Config.from_dict(config))
model.stress = torch.nn.Embedding(levels, config["channels"])
model.load_state_dict(weights, strict=True); model.eval()
if kind == "small":
    ramp = torch.minimum(torch.arange(1, taps + 1), torch.arange(taps, 0, -1)).float()

    class Smooth(torch.nn.Module):
        """The pitch is the weighted mean of the last frames, as in the author's model."""
        def __init__(self, head):
            super().__init__()
            self.head = head
            self.register_buffer("taps", (ramp / ramp.sum())[None, None], persistent=False)

        def forward(self, hidden):
            p = self.head(hidden)
            pitch = torch.cat([p[:, :1, 0]] * (taps - 1) + [p[..., 0]], 1)
            return torch.cat((torch.nn.functional.conv1d(pitch[:, None], self.taps).transpose(1, 2), p[..., 1:]), -1)
    model.prosody_head = Smooth(model.prosody_head)
    object.__setattr__(reference.config, "chunk_words", 0)  # the whole sentence is known here, so the model hears all of it

export.export(model, out / "compare.onnx", external_noise=True, optimized=True)
export.export(model, out / "model.onnx", optimized=True)
c = model.config
json.dump({"sample_rate": c.sample_rate, "hop": c.hop, "voices": list(c.speakers), "symbols": symbols, "max_tokens": c.max_tokens, "max_frames": c.max_frames,
           "step": state.get("step"), "inputs": list(export.INPUTS), "outputs": list(export.OUTPUTS)}, open(out / "model.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
session = ort.InferenceSession(str(out / "compare.onnx"))
rng, phones = torch.Generator().manual_seed(1), sorted(front.PHONE_IDS)
for n in (4, 12, 60, 200):
    ids = torch.tensor([[1] + [phones[int(torch.randint(len(phones) - 1, (1,), generator=rng))] if i % 5 else 3 for i in range(1, n)] + [2]])
    stress = torch.randint(levels, ids.shape, generator=rng)
    for voice in range(0, len(kept), max(1, len(kept) // 6)):
        a, _, d = reference.synthesize(ids, stress, torch.tensor([ids.shape[1]]), torch.tensor([kept[voice]]), seed=5)
        noise = torch.randn(int(d["durations"].sum()) * c.hop, generator=torch.Generator().manual_seed(5))[None]
        w, lengths = session.run(None, {"tokens": ids.numpy(), "stress": stress.numpy(), "voice": np.array([voice]), "speed": np.ones(1, np.float32),
                                        "pitch_shift": np.zeros(1, np.float32), "pitch_range": np.ones(1, np.float32), "noise": noise.numpy()})
        other = int((lengths != d["durations"].numpy()).sum())
        print(f"{n} symbols, voice {voice}: {other} lengths differ, sound differs by", None if other else float(np.abs(w[0] - a[0].numpy()).max() / np.abs(w).max()))
print(kind, len(kept), list(c.speakers)[:12], (out / "model.onnx").stat().st_size)
(out / "compare.onnx").unlink()
