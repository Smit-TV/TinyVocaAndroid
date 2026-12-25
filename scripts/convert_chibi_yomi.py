"""The package ja-yomi: chibi-yomi, which gives Japanese sentences their readings and accents, as two ONNX files with 8-bit weights
(reading.onnx: characters -> their features and the kana of each slot; accent.onnx: moras and features -> falls, boundaries, long
vowels), with its tables and its dictionary of English words.

Usage: convert_chibi_yomi.py CHIBI_YOMI_SRC MODEL_DIR OUT_DIR SENTENCES.txt
SENTENCES: one a line, to compare the result with chibi-yomi itself. Run without network."""
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn

source, folder, out, sentences = map(Path, sys.argv[1:5])
sys.path.insert(0, str(source))
import chibi_yomi  # noqa: E402

torch.set_num_threads(4)
reader = chibi_yomi.load(folder)
reader.set_dictionary(folder / "words.tsv")
model = reader.model


def attend(layer, x, memory):
    """nn.MultiheadAttention for one sentence, with lengths that stay free in the exported model."""
    d, heads = layer.embed_dim, layer.num_heads
    w, b = layer.in_proj_weight, layer.in_proj_bias
    q, k, v = (nn.functional.linear(y, w[i * d:(i + 1) * d], b[i * d:(i + 1) * d]).reshape(1, -1, heads, d // heads).transpose(1, 2)
               for i, y in enumerate((x, memory, memory)))
    y = torch.softmax(q @ k.transpose(-1, -2) / math.sqrt(d // heads), -1) @ v
    return layer.out_proj(y.transpose(1, 2).reshape(1, -1, d))


def feed(layer, x):
    return layer.linear2(torch.relu(layer.linear1(x)))


def encoder(layers, x):
    for layer in layers:
        y = layer.norm1(x)
        x = x + attend(layer.self_attn, y, y)
        x = x + feed(layer, layer.norm2(x))
    return x


class Reading(nn.Module):
    def __init__(self):
        super().__init__()
        self.model = model

    def forward(self, chars):
        m, places = self.model, torch.arange(chars.shape[1])
        memory = encoder(m.encoder.layers, m.embed(chars) + m.pos(places)[None])
        y = m.expand(memory).reshape(1, -1, m.k, m.pos.embedding_dim) + m.slot(torch.arange(m.k))
        y = encoder(m.slot_encoder.layers, y.reshape(1, -1, m.pos.embedding_dim))
        return memory, m.out(m.norm(y)).argmax(-1)


class Accent(nn.Module):
    def __init__(self):
        super().__init__()
        self.accent = model.accent

    def forward(self, moras, memory):
        a = self.accent
        y = a.embed(moras) + a.pos(torch.arange(moras.shape[1]))[None]
        for layer in a.decoder.layers:
            z = layer.norm1(y)
            y = y + attend(layer.self_attn, z, z)
            y = y + attend(layer.multihead_attn, layer.norm2(y), memory)
            y = y + feed(layer, layer.norm3(y))
        y = a.norm(y)
        return a.fall(y).argmax(-1), a.boundary(y).argmax(-1), a.long(y).argmax(-1)


out.mkdir(parents=True, exist_ok=True)
chars, moras = torch.randint(2, 500, (1, 11)), torch.randint(2, 100, (1, 17))
memory = torch.randn(1, 11, model.pos.embedding_dim)
for wrapper, name, inputs, names, outputs in ((Reading(), "reading", (chars,), ["chars"], ["memory", "kana"]),
                                              (Accent(), "accent", (moras, memory), ["moras", "memory"], ["falls", "boundaries", "longs"])):
    axes = {"chars": {1: "chars"}, "moras": {1: "moras"}, "memory": {1: "chars"}, "kana": {1: "slots"}, **{n: {1: "moras"} for n in ("falls", "boundaries", "longs")}}
    with torch.no_grad():
        torch.onnx.export(wrapper.eval(), inputs, str(out / f"{name}.full.onnx"), input_names=names, output_names=outputs,
                          dynamic_axes={n: axes[n] for n in names + outputs}, opset_version=17, dynamo=False)
model.eval()

from onnxruntime.quantization import QuantType, quantize_dynamic  # noqa: E402

import onnx  # noqa: E402

for name in ("reading", "accent"):
    # Left as they are: the layers that widen the characters, give the kana and end each attention (3 MB more, and no kana differs).
    exact = [n.name for n in onnx.load(out / f"{name}.full.onnx").graph.node if name == "reading" and n.name.startswith(("/out", "/expand"))]
    quantize_dynamic(out / f"{name}.full.onnx", out / f"{name}.onnx", per_channel=True, weight_type=QuantType.QInt8, nodes_to_exclude=exact,
                     op_types_to_quantize=["MatMul", "Gemm", "Gather"])
config = reader.config
json.dump({key: config[key] for key in ("layout", "k", "max_chars", "accent_max_moras", "chars", "tokens", "moras", "boundaries", "name", "version", "license")},
          open(out / "yomi.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
(out / "words.tsv").write_bytes((folder / "words.tsv").read_bytes())

import onnxruntime as ort  # noqa: E402

options = ort.SessionOptions()
options.intra_op_num_threads = 4


class Session:
    """The stages of chibi-yomi's Reader, by the ONNX files."""

    def __init__(self, end):
        self.reading, self.accents = (ort.InferenceSession(str(out / f"{n}{end}"), options) for n in ("reading", "accent"))

    def kana_log_probs(self, memory, mask):
        best = torch.from_numpy(self.kana)
        return nn.functional.one_hot(best, len(config["tokens"])).float(), torch.ones_like(best, dtype=torch.bool)

    def encode(self, ids, mask):
        self.memory, self.kana = self.reading.run(None, {"chars": ids.numpy()})
        return torch.from_numpy(self.memory)

    def accent(self, ids, mask, memory, memory_mask):
        said = self.accents.run(None, {"moras": ids.numpy(), "memory": self.memory})
        return [nn.functional.one_hot(torch.from_numpy(x), 3).float() for x in said]


texts = [t for t in sentences.read_text(encoding="utf-8").splitlines() if t.strip()]


def readings():
    said = []
    for text in texts:
        try:
            r = reader.read(text)
            said.append((r.kana, tuple(r.symbols), tuple(r.pitch)))
        except ValueError:
            said.append(None)
    return said


own = readings()
for end in (".full.onnx", ".onnx"):
    session = Session(end)
    for stage in ("encode", "kana_log_probs", "accent"):
        setattr(reader, stage, getattr(session, stage))
    start = time.time()
    got = readings()
    print(f"{end}: of {len(texts)} sentences {sum(a and a[0] == b[0] for a, b in zip(own, got) if a)} have the same reading, "
          f"{sum(a == b for a, b in zip(own, got))} also the same accents; {(time.time() - start) / len(texts) * 1000:.0f} ms each; "
          f"{[(out / (n + end)).stat().st_size for n in ('reading', 'accent')]}")
    print([(t, a[0], b[0]) for t, a, b in zip(texts, own, got) if a and b and a[0] != b[0]][:5])
for name in ("reading", "accent"):
    (out / f"{name}.full.onnx").unlink()
