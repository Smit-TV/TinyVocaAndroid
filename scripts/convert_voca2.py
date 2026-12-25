"""ONNX copies of two more models published only as PyTorch weights, compared with the author's model:
  hi  RL10x/tiny-voca-hindi (tiny-voca of 9.7 million parameters with the author's limit on jumps of the pitch)
  fi  the Finnish tiny-voca whose sound is made by Vocos (tiny-voca, a small bridge and Vocos)

Usage: convert_voca2.py KIND TINY_VOCA_SRC AUTHOR_SRC CHECKPOINT OUT_DIR   (folders with the package tiny_voca)
Needs torch, onnx and onnxruntime. Weights are read with weights_only. Read the author's code first, and run without network."""
import importlib, json, math, sys, types
from pathlib import Path
import numpy as np, onnxruntime as ort, torch
from torch import nn
from torch.nn import functional as F

kind, upstream, author, checkpoint, out = sys.argv[1:]
out = Path(out); out.mkdir(parents=True, exist_ok=True)
torch.set_num_threads(4); torch.manual_seed(0)
package = types.ModuleType("author"); package.__path__ = [str(Path(author) / "tiny_voca")]; sys.modules["author"] = package
own, front = importlib.import_module("author.model"), importlib.import_module("author.text")
state = torch.load(checkpoint, map_location="cpu", weights_only=True)
weights = state["model" if kind == "hi" else "tiny_model"]
reference = own.TinyVoca(importlib.import_module("author.config").Config.from_dict(state["config"]))
reference.load_state_dict(weights, strict=True); reference.eval()
sys.path.insert(0, upstream)
importlib.import_module("tiny_voca.config").Config.__post_init__ = lambda self: None  # it compares with the symbols of the English front end
text, base, export = (importlib.import_module(f"tiny_voca.{name}") for name in ("text", "model", "export"))
for module in (text, base, export):
    for name in ("SYMBOLS", "SYMBOL_TO_ID", "PHONE_IDS", "VOWELS"):
        if hasattr(module, name):
            setattr(module, name, getattr(front, name))
model = base.TinyVoca(importlib.import_module("tiny_voca.config").Config.from_dict(state["config"]))
model.load_state_dict(weights, strict=True); model.eval()
c = model.config
SEMITONE = math.log(2) / 12


class Bridge(nn.Module):
    def __init__(self):
        super().__init__()
        block = lambda: nn.Sequential(nn.GELU(), nn.Conv1d(256, 256, 5, padding=2), nn.GELU(), nn.Conv1d(256, 256, 5, padding=2))
        self.proj_in, self.block1, self.block2, self.proj_out = nn.Conv1d(192, 256, 5, padding=2), block(), block(), nn.Conv1d(256, 100, 1)

    def forward(self, x):
        x = self.proj_in(x.transpose(1, 2))
        x = x + self.block1(x)
        return self.proj_out(x + self.block2(x))


class Block(nn.Module):
    def __init__(self):
        super().__init__()
        self.dwconv, self.norm = nn.Conv1d(512, 512, 7, padding=3, groups=512), nn.LayerNorm(512, eps=1e-6)
        self.pwconv1, self.pwconv2, self.gamma = nn.Linear(512, 1536), nn.Linear(1536, 512), nn.Parameter(torch.ones(512))

    def forward(self, x):
        y = self.pwconv1(self.norm(self.dwconv(x).transpose(1, 2)))
        return x + (self.gamma * self.pwconv2(F.gelu(y))).transpose(1, 2)


class Vocos(nn.Module):
    """Mel to sound, as in make_vocos.py, with the tone control of the author's program (its two filters go both ways, so they only
    change the size of each frequency)."""
    def __init__(self, state, tone=True):
        super().__init__()
        from scipy.signal import butter, sosfreqz
        b = self.backbone = nn.Module()
        b.embed, b.norm = nn.Conv1d(100, 512, 7, padding=3), nn.LayerNorm(512, eps=1e-6)
        b.convnext, b.final_layer_norm = nn.ModuleList(Block() for _ in range(8)), nn.LayerNorm(512, eps=1e-6)
        self.head = nn.Module(); self.head.out = nn.Linear(512, 1026)
        self.load_state_dict({k: v for k, v in state.items() if k.startswith(("backbone.", "head.out."))})
        w = torch.hann_window(1024); self.register_buffer("w", w); self.register_buffer("w2", w * w)
        table = lambda n, k, f: f(2 * math.pi * torch.remainder(torch.outer(n.double(), k.double()), 1024) / 1024).float()
        ev, od, a, d = torch.arange(0, 513, 2), torch.arange(1, 513, 2), torch.arange(257), torch.arange(256)
        for name, t in dict(ce=table(a, ev, torch.cos), co=table(d, od, torch.cos), se=table(d, ev, torch.sin), so=table(a, od, torch.sin)).items():
            self.register_buffer(name, t)
        k = torch.full((513,), 2.); k[0] = k[-1] = 1
        size = lambda hz, side: np.abs(sosfreqz(butter(2, hz, side, fs=24000, output="sos"), np.arange(513) * 24000 / 1024, fs=24000)[1]) ** 2
        if tone:
            k = k * torch.tensor(1 + 0.14 * size(220, "low") - 0.18 * size(6500, "high"), dtype=torch.float32)
        self.register_buffer("k", k / 1024)

    def add(self, f):
        return sum(F.pad(f[:, 256 * j:256 * j + 256], (0, 0, j, 3 - j)) for j in range(4))

    def forward(self, y):
        b = self.backbone
        y = b.norm(b.embed(y).transpose(1, 2)).transpose(1, 2)
        for block in b.convnext:
            y = block(y)
        q = self.head.out(b.final_layer_norm(y.transpose(1, 2)))[0]
        g = torch.clamp(torch.exp(q[:, :513]), max=100.) * self.k
        a = q[:, 513:]
        r, i = g * a.cos(), g * a.sin()
        A, B = r[:, 0::2] @ self.ce.T, r[:, 1::2] @ self.co.T
        C, D = i[:, 0::2] @ self.se.T, i[:, 1::2] @ self.so.T
        E = torch.cat((A[:, :256] + B, A[:, 256:], (A[:, :256] - B).flip(1)), 1)
        O = torch.cat((D[:, :256] + C, D[:, 256:], (D[:, :256] - C).flip(1)), 1)
        y = torch.cat((E - O, (E + O)[:, 1:512].flip(1)), 1) * self.w
        return (self.add(y)[2:-2] / self.add(torch.ones_like(y[:, :1]) * self.w2)[2:-2]).reshape(1, -1)


class Voice(export.Exportable):
    plain = False  # True: without the end of the melody, to compare

    def forward(self, tokens, stress, voice, speed, pitch_shift, pitch_range, noise=None):
        m = self.model
        hidden = m.encoder(m.tokens(tokens) + m.stress(stress) + m.voices(voice)[:, None], None)
        output = m.duration(hidden, None)
        frames = torch.round((torch.exp(output[..., 0].clamp(0, math.log1p(400))) - 1) / speed).long().clamp_min(1)
        durations = torch.where(m.phone_tokens[tokens] | (output[..., 1] > 0), frames, torch.zeros_like(frames))
        ends = durations.cumsum(1)
        total = ends[0, -1]
        frame = torch.arange(total)[None]
        index = export._FrameOwners.apply(ends, frame)
        owned = durations.gather(1, index).clamp_min(1)
        relative = ((frame - (ends.gather(1, index) - durations.gather(1, index))).to(hidden.dtype) + 0.5) / owned
        x = hidden.gather(1, index[..., None].expand(-1, -1, hidden.shape[-1]))
        x = x + m.frame_position(torch.stack((relative, 1 - relative, torch.log1p(owned.to(hidden.dtype)) / 4), dim=-1)) + m.frame_voices(voice)[:, None]
        spoken = m.prosody_stack(x, None)
        prosody = m.prosody_head(spoken)
        voicing = torch.where(m.vowel_tokens[tokens].gather(1, index), prosody[..., 1].clamp_min(2.0), prosody[..., 1])
        voiced, pitch = (voicing > 0).to(prosody.dtype), prosody[..., 0]
        if kind == "hi":  # octave_fix of the author's synthesize()
            order = torch.sort(torch.where(voicing > 0, pitch, torch.full_like(pitch, 1e4)), dim=1).values
            count = (voicing > 0).long().sum(1, keepdim=True)
            middle = order.gather(1, torch.div(count - 1, 2, rounding_mode="floor").clamp_min(0))
            middle = torch.where(count > 0, middle, torch.zeros_like(middle))
            limit, above = math.log(1.6), pitch - middle
            pitch = torch.where(above > 0, middle + limit * torch.tanh(above / limit), pitch)
        mean = (pitch * voiced).sum(1, keepdim=True) / voiced.sum(1, keepdim=True).clamp_min(1)
        pitch = mean + (pitch - mean) * pitch_range * (1.25 if kind == "fi" else 1.0)
        if kind == "fi" and not self.plain:  # the end of the melody, by the author's synthesize.py: up in a question, else down
            tail = torch.div(total, 4, rounding_mode="floor").clamp_max(18)
            way = torch.where((tokens == front.SYMBOL_TO_ID["?"]).any(), 0.7 * SEMITONE, -0.75 * SEMITONE)
            pitch = pitch + ((frame - (total - tail)).to(pitch.dtype) / (tail - 1).clamp_min(1)).clamp_min(0) * way
        condition = torch.stack(((pitch + (pitch_shift if kind == "fi" else 0)).clamp(-2.0, 1.5), voiced, prosody[..., 2].clamp(-4.5, 3.0)), dim=-1)
        acoustic = m.acoustic_stack(spoken + m.prosody_projection(condition), None)
        if kind == "fi":
            mel = self.bridge(acoustic)
            return self.vocos(torch.cat((mel, mel[:, :, -1:]), 2)), durations
        f0 = (c.pitch_reference_hz * torch.exp(pitch + pitch_shift)).clamp(c.f0_min, c.f0_max)
        return self._vocoder(acoustic, f0, total, noise), durations


def sentences(count):
    rng, phones = torch.Generator().manual_seed(1), sorted(front.PHONE_IDS)
    for n in count:
        yield torch.tensor([[1] + [phones[int(torch.randint(len(phones) - 1, (1,), generator=rng))] if i % 5 else 3 for i in range(1, n)] + [2]])


def inputs(ids, voice, speed, noise=None):
    d = {"tokens": ids, "stress": torch.zeros_like(ids), "voice": torch.tensor([voice]), "speed": torch.tensor([speed], dtype=torch.float32),
         "pitch_shift": torch.zeros(1), "pitch_range": torch.ones(1)}
    return d if noise is None else {**d, "noise": noise}


def save(module, path, external):
    example = inputs(next(sentences([24])), 0, 1.0, torch.randn(1, c.hop * c.max_frames) if external else None)
    axes = {"tokens": {1: "t"}, "stress": {1: "t"}, "audio": {1: "samples"}, "durations": {1: "t"}, **({"noise": {1: "n"}} if external else {})}
    with torch.no_grad():
        torch.onnx.export(module, tuple(example.values()), str(path), input_names=list(example), output_names=["audio", "durations"], dynamic_axes=axes,
                          opset_version=17, do_constant_folding=True, dynamo=False)


db = lambda a, b: 10 * math.log10(((a - b) ** 2).mean() / (b ** 2).mean() + 1e-20)
if kind == "hi":
    save(Voice(model, True, True).eval(), out / "compare.onnx", True)
    save(Voice(model, False, True).eval(), out / "model.onnx", False)
    session = ort.InferenceSession(str(out / "compare.onnx"))
    for ids in sentences((4, 12, 60, 200)):
        for voice in range(len(c.speakers)):
            a, _, d = reference.synthesize(ids, torch.zeros_like(ids), torch.tensor([ids.shape[1]]), torch.tensor([voice]), speed=1.0, seed=5, octave_fix=1.6)
            noise = torch.randn(int(d["durations"].sum()) * c.hop, generator=torch.Generator().manual_seed(5))[None]
            w, lengths = session.run(None, {k: v.numpy() for k, v in inputs(ids, voice, 1.0, noise).items()})
            same = bool((lengths == d["durations"].numpy()).all())
            print(ids.shape[1], "symbols, voice", voice, "lengths", "same," if same else "differ,", f"difference {db(w[0], a[0].numpy()):.0f} dB" if same else "")
    (out / "compare.onnx").unlink()
else:
    voice = Voice(model, False, True)
    voice.bridge, voice.vocos = Bridge(), Vocos(state["vocos"])
    voice.bridge.load_state_dict(state["bridge"]); voice.eval()
    voice.plain = True

    @torch.no_grad()
    def original(ids, speaker):
        """the author's steps, with his classes, without the changes of single words and the random wobble"""
        lengths, mask_of = torch.tensor([ids.shape[1]]), torch.tensor([speaker])
        hidden, mask = reference.encode(ids, torch.zeros_like(ids), lengths, mask_of)
        durations = reference.predict_durations(hidden, mask, ids, 1.0)
        frames, frame_mask, _ = reference.expand(hidden, durations, mask, mask_of)
        spoken, prosody = reference.predict_prosody(frames, frame_mask)
        owner = torch.searchsorted(durations.cumsum(1), torch.arange(frames.shape[1])[None].contiguous(), right=True).clamp(max=ids.shape[1] - 1)
        vowel = reference.vowel_tokens[ids].gather(1, owner)
        prosody = torch.cat((prosody[..., :1], torch.where(vowel, prosody[..., 1].clamp_min(2.0), prosody[..., 1])[..., None], prosody[..., 2:]), -1)
        prosody = reference.widen_pitch(prosody, frame_mask, 1.25)
        mel = voice.bridge(reference.decode(spoken, reference.hard_prosody(prosody), frame_mask))
        y = F.pad(mel, (0, 1), mode="replicate")
        b = tone_free.backbone
        y = b.norm(b.embed(y).transpose(1, 2)).transpose(1, 2)
        for block in b.convnext:
            y = block(y)
        q = tone_free.head.out(b.final_layer_norm(y.transpose(1, 2)))
        s = torch.polar(torch.exp(q[..., :513]).clamp(max=100.), q[..., 513:]).transpose(1, 2)
        return torch.istft(s, 1024, 256, 1024, torch.hann_window(1024), center=True)[0], durations
    toned, tone_free = voice.vocos, Vocos(state["vocos"], tone=False).eval()
    voice.vocos = tone_free
    for ids in sentences((4, 12, 60, 200)):
        for speaker in range(len(c.speakers)):
            a, d = original(ids, speaker)
            with torch.no_grad():
                b, e = voice(*inputs(ids, speaker, 1.0).values())
            print(ids.shape[1], "symbols, voice", speaker, "lengths", "same" if bool((d == e).all()) else "differ", f"difference {db(b[0].numpy(), a.numpy()):.0f} dB")
    voice.vocos, voice.plain = toned, False
    save(voice, out / "model.onnx", False)
    session = ort.InferenceSession(str(out / "model.onnx"))
    for ids in sentences((20, 90)):
        x = inputs(ids, 0, 1.0)
        with torch.no_grad():
            y = voice(*x.values())[0][0].numpy()
        print("ONNX, difference", round(db(session.run(None, {k: v.numpy() for k, v in x.items()})[0][0], y)), "dB")
json.dump({"sample_rate": c.sample_rate, "hop": c.hop, "voices": list(c.speakers), "symbols": list(front.SYMBOLS), "max_tokens": c.max_tokens, "max_frames": c.max_frames,
           "frontend_fingerprint": front.frontend_fingerprint(), "inputs": list(export.INPUTS), "outputs": list(export.OUTPUTS)},
          open(out / "model.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(kind, (out / "model.onnx").stat().st_size / 1e6, "MB", list(c.speakers))
