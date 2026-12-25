"""Converts WariHima's Mean-Style Tiny-VOCA (Japanese, https://huggingface.co/WariHima/Mean-Style_Tiny-VOCA) to one ONNX model per voice.

    python scripts/convert_mean_style.py REPOSITORY EMBEDDING.pt VOICE OUT

What differs from the published model: its encoder adds a vector made from the sentence by a sentence model of its own, which
runs only on a CUDA graphics card; here it is always that of one plain sentence,
明日の会議は午後三時から始まります。 (EMBEDDING.pt: the 32 numbers which embed_60k gives for it). The silence and
breath before and after a sentence, up to a second each, are short, and a single word, which the model whispers, is as loud
as a sentence. The accent of a sound and the end of its phrase come packed into `stress` (tvf/frontends/ja_ms/adapter.py)."""
import json
import math
import sys
from pathlib import Path

import torch
from torch import nn

repository, embedding, voice, out = sys.argv[1:]
sys.path.insert(0, str(Path(repository) / "src"))
from tiny_voca import japanese  # noqa: E402
from tiny_voca.config import Config  # noqa: E402
from tiny_voca.export import Exportable  # noqa: E402
from tiny_voca.model import TinyVoca  # noqa: E402

NAMES = ["tokens", "stress", "voice", "speed", "pitch_shift", "pitch_range"]


class Encoder(nn.Module):
    def __init__(self, encoder, style):
        super().__init__()
        self.encoder = encoder
        self.register_buffer("style", style)

    def forward(self, x, mask):
        return self.encoder(x, mask) + self.style


class Edges(nn.Module):
    """The durations with at most 9 frames (0.1 s) of silence at each end."""

    def __init__(self, duration):
        super().__init__()
        self.duration = duration

    def forward(self, hidden, mask):
        output = self.duration(hidden, mask)
        most = math.log1p(9)
        return torch.cat((output[:, :1].clamp_max(most), output[:, 1:-1], output[:, -1:].clamp_max(most)), 1)


def louder(audio, hop, level=0.07, most=8.0):
    """Quiet speech brought up to `level` (RMS of its louder half), without clipping."""
    power = audio.reshape(-1, hop).pow(2).mean(1)
    loud = (power > 0.1 * power.max()).to(audio.dtype)
    now = torch.sqrt((power * loud).sum() / loud.sum().clamp_min(1) + 1e-9)
    return audio * torch.minimum((level / now).clamp(1.0, most), 0.9 / audio.abs().max().clamp_min(1e-4))


class Packed(Exportable):
    def forward(self, tokens, stress, voice, speed, pitch_shift, pitch_range):
        part = lambda size, count: torch.remainder(torch.div(stress, size, rounding_mode="floor"), count)
        accent = torch.stack((part(1, 100) - 50, part(100, 100), part(10000, 100)), -1)
        audio, durations = super().forward(tokens, torch.zeros_like(tokens), voice, speed, pitch_shift, pitch_range,
                                           accent=accent, phrase_boundary=part(1000000, 2))
        return louder(audio, self.model.config.hop), durations


state = torch.load(Path(repository) / f"runs/jvnv_{voice}_gan_5e-4/inference.pt", map_location="cpu", weights_only=True)
config = Config(**{**state["config"], "speakers": tuple(state["config"]["speakers"])})
style = state["mean_embedding"]
model = TinyVoca(config, mean_embedding_dim=style["embedding_dim"], mean_embedding_scale=style["initial_scale"])
model.load_state_dict(state["model"])
model.eval().requires_grad_(False)
model.encoder = Encoder(model.encoder, model.nil_model(torch.load(embedding, weights_only=True)[None])[:, None])
model.duration = Edges(model.duration)
n = 24
example = (torch.randint(5, len(japanese.SYMBOLS), (1, n)), torch.full((1, n), 50 + 100 + 10000), torch.tensor([0]),
           torch.tensor([1.0]), torch.tensor([0.0]), torch.tensor([1.0]))
Path(out).mkdir(parents=True, exist_ok=True)
with torch.no_grad():
    torch.onnx.export(Packed(model).eval(), example, f"{out}/model.onnx", input_names=NAMES, output_names=["audio", "durations"], opset_version=17,
                      dynamo=False, dynamic_axes={"tokens": {1: "tokens"}, "stress": {1: "tokens"}, "audio": {1: "samples"}, "durations": {1: "tokens"}})
Path(out, "model.json").write_text(json.dumps({
    "sample_rate": config.sample_rate, "hop": config.hop, "voices": [f"jvnv_{voice}"], "symbols": list(japanese.SYMBOLS), "max_tokens": config.max_tokens,
    "max_frames": config.max_frames, "step": state["step"], "inputs": NAMES, "outputs": ["audio", "durations"],
    "source": "https://huggingface.co/WariHima/Mean-Style_Tiny-VOCA, converted to ONNX with a fixed sentence vector",
    "license": "CC BY-SA 4.0"}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
