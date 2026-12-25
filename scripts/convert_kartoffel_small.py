"""Kartoffel-TinyVoca-Small v0.6 (Sebastian Bodza, CC BY 4.0) as an acoustic model for the app, calm voice only: its synthesize() up
to mel, f0 and uv, of which the author's onnx/vocoder.onnx makes the sound. Compared with the author's code.
Usage: convert_kartoffel_small.py FOLDER_OF_THE_REPOSITORY OUT.onnx     Needs torch, safetensors, onnxruntime."""
import json, math, sys, types
import numpy as np, torch
from torch import nn

folder, out = sys.argv[1:]
sys.path.insert(0, folder)
package = types.ModuleType("tiny_voca"); package.__path__ = [folder + "/src/tiny_voca"]; sys.modules["tiny_voca"] = package  # not an installed one
import kartoffel_tinyvoca_v6 as published
torch.set_num_threads(4)
model = published.KartoffelTinyVocaV6.from_pretrained(folder)


class Acoustic(nn.Module):
    def __init__(self, noisy=True):
        super().__init__()
        self.m, self.noisy = model, noisy

    def forward(self, tokens, stress, speaker, speed, pitch_shift, pitch_range):
        m = self.m
        style = m.style_mlp(m.voices(speaker))  # the calm voice: no change by an emotion
        everything = torch.ones_like(tokens, dtype=torch.bool)
        h = m.tokens(tokens) + m.stress(stress)
        for block in m.encoder:
            h = block(h, everything, style)
        x = h.transpose(1, 2)
        for block in m.dur_blocks:
            x = block(x, style)
        d = m.dur_head(x.transpose(1, 2))
        frames = torch.round((torch.exp(d[..., 0].clamp(0.0, 5.5)) - 1.0) / speed).clamp_min(1.0)
        durations = torch.where(m.phone_tokens[tokens] | (d[..., 1] > 0), frames, torch.zeros_like(frames)).long()
        ends = durations.cumsum(1)
        frame = torch.arange(ends[0, -1])
        index = (ends[0][None] <= frame[:, None]).sum(-1)
        length = durations[0][index].float()
        rel = (frame - (ends[0] - durations[0])[index]).float() / length
        x = h[:, index] + m.pos_proj(torch.stack((rel, 1.0 - rel, torch.sin(math.pi * rel), torch.log1p(length) / 4.0), -1))[None]
        everything = torch.ones_like(frame, dtype=torch.bool)[None]
        for block in m.prosody_blocks:
            x = block(x, everything, style)
        p = m.prosody_head(x)
        uv = torch.sigmoid(p[..., 1])
        voiced = (uv > 0.5).float()
        mean = (p[..., 0] * voiced).sum(1, keepdim=True) / voiced.sum(1, keepdim=True).clamp_min(1.0)
        pitch = p[..., 0] + (p[..., 0] - mean) * (pitch_range - 1.0) + pitch_shift
        x = x + m.prosody_proj(torch.stack((pitch.clamp(-2.0, 1.5), uv, p[..., 2].clamp(-4.5, 3.0)), -1))
        for block in m.decoder:
            x = block(x, everything, style)
        start = m.mel_head(x)
        if self.noisy:
            start = start + m.default_noise_scale * torch.randn_like(start)
        mel = (start + m.flow.velocity(start, torch.zeros(1), x, style)) * 5.0 - 5.0
        f0 = (m.cfg.pitch_reference_hz * torch.exp(pitch)).clamp(m.cfg.f0_min, m.cfg.f0_max)
        return mel, f0, uv, durations


assert model.default_flow_steps == 1
one = lambda v: torch.tensor([v], dtype=torch.float32)
phones = [i for i in range(17, model.cfg.vocab_size)]
rng = np.random.default_rng(1)


def example(n, voice):
    ids = [1] + [int(rng.choice(phones)) if i % 5 else 3 for i in range(1, n)] + [2]
    return torch.tensor([ids]), torch.tensor([[int(rng.integers(3)) if i in phones else 0 for i in ids]]), torch.tensor([voice]), one(1.), one(0.), one(1.)


INPUTS, OUTPUTS = ["tokens", "stress", "speaker", "speed", "pitch_shift", "pitch_range"], ["mel", "f0", "uv", "durations"]


def save(noisy, path):
    axes = {n: {1: "tokens"} for n in ("tokens", "stress", "durations")} | {n: {1: "frames"} for n in ("mel", "f0", "uv")}
    with torch.no_grad():
        torch.onnx.export(Acoustic(noisy).eval(), example(30, 0), path, input_names=INPUTS, output_names=OUTPUTS, dynamic_axes=axes, opset_version=17, dynamo=False)


import onnxruntime as ort
save(False, out)
session, got = ort.InferenceSession(out), {}
model.vocoder.forward = lambda mel, f0, uv: got.update(mel=mel, f0=f0, uv=uv) or torch.zeros(1, 8)
model.default_noise_scale, scale = 0.0, model.default_noise_scale
for n in (4, 20, 80, 200):
    for voice in (0, 40, len(model.cfg.speakers) - 1):
        x = example(n, voice)
        phonemized = type("P", (), {"ids": x[0][0].tolist(), "stress": x[1][0].tolist()})
        published.tv_text.phonemize = lambda text: phonemized
        model.synthesize("", voice=model.cfg.speakers[voice])
        w = dict(zip(OUTPUTS, session.run(None, {k: v.numpy() for k, v in zip(INPUTS, x)})))
        print(n, "symbols", model.cfg.speakers[voice], {k: float(np.abs(w[k] - got[k].numpy()).max()) if w[k].shape == got[k].shape else "other length" for k in got})
model.default_noise_scale = scale
save(True, out)
print(len(model.cfg.speakers), "voices", len(published.tv_text.SYMBOLS), "symbols"); json.dump(list(published.tv_text.SYMBOLS), open(out + ".symbols", "w"), ensure_ascii=False)
