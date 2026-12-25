"""The sound improver of the voice settings: the public Vocos (charactr/vocos-mel-24khz, MIT) as one ONNX file that takes
sound and gives sound, its large matrices in 8 bits. Usage: make_vocos.py pytorch_model.bin FOLDER_OF_WAVS out.onnx
The wavs (24 kHz, 16 bit, any speech) show which numbers are large, so that 8 bits are enough. Needs torch, onnx, onnxruntime."""
import math, os, sys, wave
from pathlib import Path
import numpy as np, onnx, onnxruntime, torch
from onnxruntime.quantization import QuantType, quantize_dynamic
from torch import nn
from torch.nn import functional as F

N, HOP = 1024, 256

class Block(nn.Module):
    def __init__(self):
        super().__init__()
        self.dwconv, self.norm = nn.Conv1d(512, 512, 7, padding=3, groups=512), nn.LayerNorm(512, eps=1e-6)
        self.pwconv1, self.pwconv2, self.gamma = nn.Linear(512, 1536), nn.Linear(1536, 512), nn.Parameter(torch.ones(512))
        self.register_buffer("scale", torch.ones(1536), persistent=False)
    def forward(self, x):
        y = self.pwconv1(self.norm(self.dwconv(x).transpose(1, 2)))
        return x + (self.gamma * self.pwconv2(F.gelu(y) * self.scale)).transpose(1, 2)

class Vocos(nn.Module):
    """The transforms use the symmetries of sine and cosine: a quarter of the multiplications."""
    def __init__(self, path):
        super().__init__()
        b = self.backbone = nn.Module()
        b.embed, b.norm = nn.Conv1d(100, 512, 7, padding=3), nn.LayerNorm(512, eps=1e-6)
        b.convnext, b.final_layer_norm = nn.ModuleList(Block() for _ in range(8)), nn.LayerNorm(512, eps=1e-6)
        self.head = nn.Module(); self.head.out = nn.Linear(512, N + 2)
        state = torch.load(path, map_location="cpu", weights_only=True)
        self.load_state_dict({k: v for k, v in state.items() if k.startswith(("backbone.", "head.out."))})
        self.register_buffer("filters", state["feature_extractor.mel_spec.mel_scale.fb"].clone())
        w = torch.hann_window(N); self.register_buffer("w", w); self.register_buffer("w2", w * w)
        def table(n, k, f): return f(2 * math.pi * torch.remainder(torch.outer(n.double(), k.double()), N) / N).float()
        ev, od, a, c = torch.arange(0, 513, 2), torch.arange(1, 513, 2), torch.arange(257), torch.arange(256)
        for name, t in dict(ce=table(a, ev, torch.cos), co=table(c, od, torch.cos), se=table(c, ev, torch.sin), so=table(a, od, torch.sin)).items():
            self.register_buffer(name, t)
        k = torch.full((513,), 2.); k[0] = k[-1] = 1; self.register_buffer("k", k / N)
    def add(self, f): return sum(F.pad(f[:, HOP * j:HOP * j + HOP], (0, 0, j, 3 - j)) for j in range(4))
    def forward(self, x):
        p = F.pad(x[:, None], (512, 512), mode="reflect").reshape(-1, HOP)
        f = torch.cat((p[:-3], p[1:-2], p[2:-1], p[3:]), 1) * self.w
        r, z, h = f[:, 513:].flip(1), f[:, :1], f[:, 1:512]
        e, o = torch.cat((z, h + r, f[:, 512:513]), 1), torch.cat((z * 0, h - r, z * 0), 1)
        e1, e2, em, o1, o2, om = e[:, :256], e[:, 257:].flip(1), e[:, 256:257], o[:, :256], o[:, 257:].flip(1), o[:, 256:257]
        re, ro = torch.cat((e1 + e2, em), 1) @ self.ce, (e1 - e2) @ self.co
        ie, io = (o1 - o2) @ self.se, torch.cat((o1 + o2, om), 1) @ self.so
        size = lambda a, b: torch.sqrt(a * a + b * b + 1e-12)
        y = torch.log(torch.clamp(size(re, ie) @ self.filters[0::2] + size(ro, io) @ self.filters[1::2], min=1e-7)).T[None]
        b = self.backbone
        y = b.norm(b.embed(y).transpose(1, 2)).transpose(1, 2)
        for block in b.convnext: y = block(y)
        q = self.head.out(b.final_layer_norm(y.transpose(1, 2)))[0]
        g = torch.clamp(torch.exp(q[:, :513]), max=100.) * self.k; a = q[:, 513:]; c, d = g * a.cos(), g * a.sin()
        A, B = c[:, 0::2] @ self.ce.T, c[:, 1::2] @ self.co.T; C, D = d[:, 0::2] @ self.se.T, d[:, 1::2] @ self.so.T
        E = torch.cat((A[:, :256] + B, A[:, 256:], (A[:, :256] - B).flip(1)), 1)
        O = torch.cat((D[:, :256] + C, D[:, 256:], (D[:, :256] - C).flip(1)), 1)
        y = torch.cat((E - O, (E + O)[:, 1:512].flip(1)), 1) * self.w
        return (self.add(y)[2:-2] / self.add(torch.ones_like(y[:, :1]) * self.w2)[2:-2]).reshape(1, -1)

torch.set_num_threads(4)
v = Vocos(sys.argv[1]).eval(); out = sys.argv[3]
sounds = []
for f in sorted(Path(sys.argv[2]).glob("*.wav")):
    x = np.frombuffer(wave.open(str(f)).readframes(10**9), "<i2").astype(np.float32) / 32768
    x = x[:len(x) // HOP * HOP] * (0.7 / np.abs(x).max()); sounds.append(torch.tensor(x)[None])
most, hooks = {}, []
def watch(key):
    def hook(_, i):
        a = i[0].abs().reshape(-1, i[0].shape[-1]).max(0).values; most[key] = torch.maximum(most.get(key, a), a)
    return hook
with torch.inference_mode():
    for i, b in enumerate(v.backbone.convnext):
        hooks += [b.pwconv1.register_forward_pre_hook(watch((i, 1))), b.pwconv2.register_forward_pre_hook(watch((i, 2)))]
    full = [v(x)[0].numpy() for x in sounds]
    [h.remove() for h in hooks]
with torch.no_grad():  # spread the weights over the inputs
    for i, b in enumerate(v.backbone.convnext):
        for j, layer in ((1, b.pwconv1), (2, b.pwconv2)):
            q = (most[(i, j)].clamp(min=1e-4) / layer.weight.abs().max(0).values.clamp(min=1e-5)) ** .5
            q = q / q.log().mean().exp(); layer.weight.mul_(q)
            if j == 1: b.norm.weight.div_(q); b.norm.bias.div_(q)
            else: b.scale.div_(q)
torch.onnx.export(v, (torch.randn(1, HOP * 40),), out + ".32", input_names=["sound"], output_names=["audio"],
                  dynamic_axes={"sound": {1: "n"}, "audio": {1: "m"}}, opset_version=17, dynamo=False)
big = [n.name for n in onnx.load(out + ".32").graph.node if n.op_type == "MatMul" and "pwconv" in n.name]; assert len(big) == 16
quantize_dynamic(out + ".32", out, nodes_to_quantize=big, op_types_to_quantize=["MatMul"], per_channel=True, weight_type=QuantType.QInt8,
                 extra_options={"MatMulConstBOnly": True})
os.remove(out + ".32")
s = onnxruntime.InferenceSession(out)
db = [10 * np.log10(((s.run(None, {"sound": x.numpy()})[0][0] - y) ** 2).mean() / (y ** 2).mean()) for x, y in zip(sounds, full)]
print(f"{os.path.getsize(out) / 1e6:.1f} MB; against the full model {np.median(db):.0f} dB, worst {max(db):.0f} dB")
