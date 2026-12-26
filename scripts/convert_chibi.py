"""A chibi-tts voice (Japanese; its code continues tiny-voca's) as the ONNX model this app runs: the inputs and outputs of tiny-voca's
own export, whose vocoder (tiny_voca/export.py, "optimized") is used here. What chibi-tts does differently is written below: a model
without masks for one utterance, phase noise in the harmonics of some voices, and silent edges.

Usage: convert_chibi.py CHIBI_TTS_SRC TINY_VOCA_PARENT MODEL_DIR_OR_GGUF OUT_DIR [BASE_MODEL_DIR]
Compares the result with chibi-tts itself, given the same noise."""
import dataclasses
import json
import math
import struct
import sys
import types
from pathlib import Path

import numpy as np
import torch
from torch.nn import functional as F

source, voca, folder, out = map(Path, sys.argv[1:5])
sys.path[:0] = [str(source), str(voca)]
if (source / "chibi_cn_tts").is_dir():  # chibi-cn-tts, the same network for Chinese (its folder src)
    import chibi_cn_tts
    sys.modules["chibi_tts"] = chibi_cn_tts
from chibi_tts import config as checkpoint, infer, model as network, text  # noqa: E402
from tiny_voca import export  # noqa: E402


def read_gguf(path):
    """(metadata, {name: tensor}) of a GGUF file; weights of 8 and 4 bits (Q8_0, Q4_0, Q4_1) become floats."""
    data, at = path.read_bytes(), 0

    def take(form):
        nonlocal at
        values = struct.unpack_from("<" + form, data, at)
        at += struct.calcsize("<" + form)
        return values[0] if len(values) == 1 else values

    def string():
        nonlocal at
        size = take("Q")
        at += size
        return data[at - size:at].decode("utf-8")

    def value(kind):
        if kind == 8:
            return string()
        if kind == 9:
            inner, size = take("I"), take("Q")
            return [value(inner) for _ in range(size)]
        return take({0: "B", 1: "b", 2: "H", 3: "h", 4: "I", 5: "i", 6: "f", 7: "?", 10: "Q", 11: "q", 12: "d"}[kind])

    assert take("4s") == b"GGUF" and take("I") == 3
    tensors, pairs = take("QQ")
    meta = {}
    for _ in range(pairs):
        name = string()
        meta[name] = value(take("I"))
    infos = []
    for _ in range(tensors):
        name, dims = string(), take("I")
        shape = [take("Q") for _ in range(dims)][::-1]
        infos.append((name, shape, take("I"), take("Q")))
    align = meta.get("general.alignment", 32)
    start, weights = -(-at // align) * align, {}
    for name, shape, kind, offset in infos:
        count, begin = math.prod(shape), start + offset
        if kind in (0, 1):
            array = np.frombuffer(data, ("<f4", "<f2")[kind], count, begin).astype(np.float32)
        elif kind == 8:
            blocks = np.frombuffer(data, np.dtype([("d", "<f2"), ("q", "i1", 32)]), count // 32, begin)
            array = blocks["q"] * blocks["d"].astype(np.float32)[:, None]
        elif kind == 2:
            blocks = np.frombuffer(data, np.dtype([("d", "<f2"), ("q", "u1", 16)]), count // 32, begin)
            q = np.concatenate((blocks["q"] & 15, blocks["q"] >> 4), 1).astype(np.float32) - 8
            array = q * blocks["d"].astype(np.float32)[:, None]
        elif kind == 3:
            blocks = np.frombuffer(data, np.dtype([("d", "<f2"), ("m", "<f2"), ("q", "u1", 16)]), count // 32, begin)
            q = np.concatenate((blocks["q"] & 15, blocks["q"] >> 4), 1).astype(np.float32)
            array = q * blocks["d"].astype(np.float32)[:, None] + blocks["m"].astype(np.float32)[:, None]
        else:
            raise ValueError(f"{name}: type {kind}")
        weights[name] = torch.from_numpy(array.reshape(shape).copy())
    return meta, weights


if folder.suffix == ".gguf":
    meta, weights = read_gguf(folder)
    if "--show" in sys.argv:
        for k, v in meta.items():
            print(k, "=", str(v)[:300])
        for k, v in weights.items():
            print(k, tuple(v.shape))
        sys.exit()
    fields = {f.split(".", 1)[1]: v for f, v in meta.items() if f.startswith("chibi-tts.")}
    assert fields["input.layout"] == text.LAYOUT and fields.get("input.devoice", "none") == text.DEVOICE and tuple(fields["input.symbols"]) == text.SYMBOLS
    known = {f.name for f in dataclasses.fields(checkpoint.Config)}
    values = {f: tuple(v) if isinstance(v, list) else v for f, v in fields.items() if f in known}
    print("left at their defaults:", sorted(known - values.keys()))
    reference = network.ChibiTTS(checkpoint.Config(**values)).eval()
    shapes = {name: tensor.shape for name, tensor in reference.state_dict().items()}
    for name, tensor in weights.items():
        if tensor.shape != shapes[name] and ".conv" in name:  # a kernel is stored position by position
            size, channels, width = shapes[name]
            weights[name] = tensor.reshape(size, width, channels).transpose(1, 2)
    reference.load_state_dict({name: tensor.reshape(shapes[name]).contiguous() for name, tensor in weights.items()})
    if len(sys.argv) > 5:  # the model it was trained from: the weights must be near
        base = infer.load(Path(sys.argv[5])).state_dict()
        near = {name: float(torch.nn.functional.cosine_similarity(tensor.flatten(), base[name].flatten(), 0))
                for name, tensor in reference.state_dict().items() if tensor.shape == base[name].shape and tensor.dtype.is_floating_point}
        print("least like the base model:", sorted(near.items(), key=lambda x: x[1])[:6])
else:
    reference = infer.load(folder)
c = reference.config


def attention(self, x, mask, table):
    b, t, width = x.shape
    q, k, v = self.qkv(x).view(b, t, 3, self.heads, width // self.heads).permute(2, 0, 3, 1, 4)
    q, k = network.rotate(q, table), network.rotate(k, table)
    y = torch.softmax(q @ k.transpose(-1, -2) / math.sqrt(width // self.heads), -1) @ v
    return self.out(y.transpose(1, 2).reshape(b, t, width))


def block(self, x, mask, table):
    x = x + self.attention(self.norm1(x), mask, table)
    y = self.depthwise(self.norm2(x).transpose(1, 2)).transpose(1, 2)
    return x + self.project(F.gelu(self.expand(y)))


def stack(self, x, mask):
    table = network.rotary_table(x.shape[1], self.width, x.device)
    for b in self.blocks:
        x = b(x, mask, table)
    return self.norm(x)


def predictor(self, x, mask):
    x = self.norm1(F.gelu(self.conv1(x.transpose(1, 2)).transpose(1, 2)))
    return self.out(self.norm2(F.gelu(self.conv2(x.transpose(1, 2)).transpose(1, 2))))


class Chibi(export.Exportable):
    def __init__(self, model, external_noise):
        super().__init__(model, external_noise, optimized=True)
        self.register_buffer("depth", torch.tensor(c.phase_noise, dtype=torch.float32), persistent=False)
        self.rough = any(c.phase_noise)
        smooth, bins = c.phase_noise_smooth, c.synth_fft // 2 + 1
        kernel = torch.hann_window(2 * smooth + 3, dtype=torch.float64)[1:-1]
        self.register_buffer("smoothing", (kernel / kernel.norm()).float()[None, None, :, None].contiguous(), persistent=False)
        hz = torch.arange(bins) * (c.sample_rate / c.synth_fft)
        self.register_buffer("rise", ((hz - c.phase_noise_start) / (c.phase_noise_full - c.phase_noise_start)).clamp(0, 1), persistent=False)

    def _packed_response(self, cepstrum, name, fft):
        amplitude, angle = (cepstrum @ getattr(self, f"{name}_response")).split(fft // 2 + 1, dim=-1)
        if name == "harmonic" and self.rough:
            rows = cepstrum.shape[1]
            size = rows + 2 * c.phase_noise_smooth
            if self.white is None:
                white = torch.randn_like(torch.zeros(1, 1, fft // 2 + 1).expand(1, size, -1))
            else:
                white = self.white.index_select(1, torch.arange(size))
            angle = angle + F.conv2d(white[:, None], self.smoothing)[:, 0] * self.voice_depth * self.rise
        magnitude = torch.exp(amplitude.clamp(-14, 6))
        return magnitude * torch.cos(angle), magnitude * torch.sin(angle)

    def forward(self, tokens, stress, voice, speed, pitch_shift, pitch_range, noise=None, white=None):
        m = self.model
        self.white, self.voice_depth = white, self.depth[voice][:, None, None]
        hidden = m.encoder(m.tokens(tokens) + m.stress(stress) + m.voices(voice)[:, None], None)
        output = m.duration(hidden, None)
        frames = torch.round((torch.exp(output[..., 0].clamp(0, math.log1p(400))) - 1) / speed).long().clamp_min(1)
        present = m.phone_tokens[tokens] | m.edge_tokens[tokens] | (output[..., 1] > 0)
        durations = torch.where(present, frames, torch.zeros_like(frames))
        ends = durations.cumsum(1)
        total = ends[0, -1]
        frame = torch.arange(total, device=tokens.device)[None]
        index = export._FrameOwners.apply(ends, frame)
        owned = durations.gather(1, index).clamp_min(1)
        offset = frame - (ends.gather(1, index) - durations.gather(1, index))
        relative = (offset.to(hidden.dtype) + 0.5) / owned
        features = torch.stack((relative, 1 - relative, torch.log1p(owned.to(hidden.dtype)) / 4), dim=-1)
        expanded = hidden.gather(1, index[..., None].expand(-1, -1, hidden.shape[-1]))
        expanded = expanded + m.frame_position(features) + m.frame_voices(voice)[:, None]
        prosody_hidden = m.prosody_stack(expanded, None)
        prosody = m.prosody_head(prosody_hidden)
        vowel = m.vowel_tokens[tokens].gather(1, index)
        voiced = (torch.where(vowel, prosody[..., 1].clamp_min(2.0), prosody[..., 1]) > 0).to(prosody.dtype)
        mean = (prosody[..., 0] * voiced).sum(1, keepdim=True) / voiced.sum(1, keepdim=True).clamp_min(1)
        pitch = mean + (prosody[..., 0] - mean) * pitch_range
        condition = torch.stack((pitch.clamp(-2.0, 1.8), voiced, prosody[..., 2].clamp(-4.5, 3.0)), dim=-1)
        acoustic = m.acoustic_stack(prosody_hidden + m.prosody_projection(condition), None)
        f0 = (c.pitch_reference_hz * torch.exp(pitch + pitch_shift)).clamp(c.f0_min, c.f0_max)
        wave = self._vocoder(acoustic, f0, total, noise)
        # The first and the last quarter of the silence at the edges is silent, the quarters next to them fade.
        position = torch.arange(c.hop * total, device=tokens.device).to(wave.dtype)[None]
        lead, trail = (durations[:, i:i + 1 or None].to(wave.dtype) * c.hop / 4 for i in (0, -1))
        up = ((position - lead) / lead).clamp(0, 1)
        down = (((total * c.hop).to(wave.dtype) - trail - position) / trail).clamp(0, 1)
        return wave * (0.5 - 0.5 * torch.cos(math.pi * up)) * (0.5 - 0.5 * torch.cos(math.pi * down)), durations


plain = network.ChibiTTS(c).eval()
plain.load_state_dict(reference.state_dict())
for module in plain.modules():
    for kind, forward in ((network.Attention, attention), (network.Block, block), (network.Stack, stack), (network.Predictor, predictor)):
        if isinstance(module, kind):
            module.forward = types.MethodType(forward, module)
for name in ("voicing_gate", "pulsed_noise"):  # of tiny-voca; the vocoder asks for them
    object.__setattr__(c, name, False)

out.mkdir(parents=True, exist_ok=True)
bins = c.synth_fft // 2 + 1
for name, given in (("compare.onnx", True), ("model.onnx", False)):
    inputs, names = list(export.example_inputs()), list(export.INPUTS)
    inputs[0] = inputs[0] % len(text.SYMBOLS)  # its sounds are those of the English symbols
    inputs[0][0, 0], inputs[0][0, -1] = 1, 2
    axes = {"tokens": {1: "tokens"}, "stress": {1: "tokens"}, "audio": {1: "samples"}, "durations": {1: "tokens"}}
    if given:
        inputs.append(torch.randn(1, c.hop * c.max_frames))
        names.append("noise")
        axes["noise"] = {1: "noise_samples"}
        if any(c.phase_noise):
            inputs.append(torch.randn(1, 2 * c.max_frames + 7, bins))
            names.append("white")
            axes["white"] = {1: "rows"}
    with torch.no_grad():
        torch.onnx.export(Chibi(plain, given).eval(), tuple(inputs), str(out / name), input_names=names, output_names=list(export.OUTPUTS),
                          dynamic_axes=axes, opset_version=17, do_constant_folding=True, dynamo=False)

json.dump({"sample_rate": c.sample_rate, "hop": c.hop, "voices": list(c.voices), "symbols": list(text.SYMBOLS), "max_tokens": c.max_tokens,
           "max_frames": c.max_frames, "layout": text.LAYOUT, "devoice": text.DEVOICE, "inputs": list(export.INPUTS), "outputs": list(export.OUTPUTS)},
          open(out / "model.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

import onnxruntime as ort  # noqa: E402

session = ort.InferenceSession(str(out / "compare.onnx"))
rng, phones, worst = torch.Generator().manual_seed(1), sorted(text.PHONE_IDS), 0.0
for n in (4, 12, 60, 200):
    ids = torch.tensor([[1] + [phones[int(torch.randint(len(phones) - 1, (1,), generator=rng))] if i % 5 else 3 for i in range(1, n)] + [2]])
    pitch = torch.where(ids > 7, torch.randint(1, text.PITCH_VALUES, ids.shape, generator=rng), 0)
    for voice in range(len(c.voices)):
        for speed in (1.0, 2.0):
            a = infer.synthesize(reference, ids, pitch, torch.tensor([voice]), torch.tensor([ids.shape[1]]), speed=speed, seed=5)
            total = a["frame_lengths"]
            feed = {"tokens": ids.numpy(), "stress": pitch.numpy(), "voice": np.array([voice]), "speed": np.array([speed], np.float32),
                    "pitch_shift": np.zeros(1, np.float32), "pitch_range": np.ones(1, np.float32), "noise": infer.noise(total, c.hop, 5).numpy()}
            if any(c.phase_noise):
                feed["white"] = infer.phase_noise_white(total, int(total[0]), c, 5).numpy()
            w, lengths = session.run(None, feed)
            other = int((lengths != a["durations"].numpy()).sum())
            difference = float(np.abs(w[0] - a["wave"][0].numpy()).max() / np.abs(w).max()) if not other else None
            print(f"{n} symbols, {c.voices[voice]}, speed {speed}: {other} lengths differ, sound differs by {difference}")
(out / "compare.onnx").unlink()
print(list(c.voices), c.phase_noise, (out / "model.onnx").stat().st_size)
