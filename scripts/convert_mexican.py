"""The voice MX1 of github.com/larsboesen-prog/tiny-speech, tiny-voca with the sounds of Mexican Spanish and a third voice, published
only as a file for tiny-voca's JavaScript engine, as the ONNX model this app runs. Only MX1 is kept; the first 76 of its symbols are
those of English, so the same model is an English voice too. Compares the result with tiny-voca's own network, given the same noise.

Usage: convert_mexican.py TINY_VOCA_SRC MODEL.gguf OUT_DIR       (writes model.onnx, model.json and, for English, english.json)"""
import importlib
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np
import onnxruntime as ort
import torch

upstream, source, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
torch.set_num_threads(4)
data, at = source.read_bytes(), 0


def take(form):
    global at
    values = struct.unpack_from("<" + form, data, at)
    at += struct.calcsize("<" + form)
    return values[0] if len(values) == 1 else values


def value(kind):
    global at
    if kind == 8:
        size = take("Q")
        at += size
        return data[at - size:at].decode("utf-8")
    if kind == 9:
        inner, size = take("I"), take("Q")
        if inner < 2:
            at += size
            return data[at - size:at]
        return [value(inner) for _ in range(size)]
    return take({2: "H", 3: "h", 4: "I", 5: "i", 6: "f", 7: "?", 10: "Q", 11: "q", 12: "d"}[kind])


assert take("4s") == b"GGUF" and take("I") == 3
tensors, pairs = take("QQ")
meta = {}
for _ in range(pairs):
    name = value(8)
    meta[name] = value(take("I"))
infos = [(value(8), [take("Q") for _ in range(take("I"))][::-1], take("I"), take("Q")) for _ in range(tensors)]
align = meta.get("general.alignment", 32)
start, weights = -(-at // align) * align, {}
for name, shape, kind, offset in infos:
    if not name.startswith("model/"):  # its English reading model
        continue
    count = math.prod(shape)
    if kind == 0:
        array = np.frombuffer(data, "<f4", count, start + offset)
    else:
        assert kind == 8, (name, kind)
        blocks = np.frombuffer(data, np.dtype([("d", "<f2"), ("q", "i1", 32)]), -(-count // 32), start + offset)
        array = (blocks["q"] * blocks["d"].astype(np.float32)[:, None]).reshape(-1)[:count]
    weights[name[6:]] = torch.from_numpy(array.reshape(shape).copy())
places = meta["audiocpp.embedded_files.offsets"]
at_config = meta["audiocpp.embedded_files.names"].index("config.json")
settings = json.loads(meta["audiocpp.embedded_files.data"][places[at_config]:places[at_config + 1]])
symbols, config = list(settings["vocab"]), settings["model"]
assert list(settings["vocab"].values()) == list(range(87))

sys.path.insert(0, upstream)
text = importlib.import_module("tiny_voca.text")
assert symbols[:76] == list(text.SYMBOLS) and symbols[-1] == "<es>"
text.VOWELS = tuple(text.VOWELS) + ("a", "e", "o", "u")
text.PHONES = tuple(symbols[17:86])
text.SYMBOLS = tuple(symbols)
text.SYMBOL_TO_ID = {s: i for i, s in enumerate(symbols)}
text.PHONE_IDS = frozenset(text.PHONE_IDS) | frozenset(range(76, 86))
base, export = (importlib.import_module(f"tiny_voca.{name}") for name in ("model", "export"))
for module in (base, export):  # they took the tables of English when the package was loaded: a sound that is not in them may last no time at all
    for name in ("VOWELS", "PHONE_IDS", "SYMBOL_TO_ID", "SYMBOLS", "PHONES"):
        if hasattr(module, name):
            setattr(module, name, getattr(text, name))
voice = config["speakers"].index("MX1")
for name in ("voices.weight", "frame_voices.weight"):
    weights[name] = weights[name][voice:voice + 1]
config["speakers"] = ("MX1",)
model = base.TinyVoca(importlib.import_module("tiny_voca.config").Config.from_dict(config))
shapes = {name: tensor.shape for name, tensor in model.state_dict().items()}
missing = model.load_state_dict(weights, strict=False)
print("missing", missing.missing_keys, "unexpected", missing.unexpected_keys)
assert not missing.unexpected_keys and not [k for k in missing.missing_keys if k.split(".")[-1] == "weight"]
assert model.phone_tokens.nonzero().flatten().tolist() == [symbols.index("<unk>"), *range(17, 86)]
assert [symbols[i] for i in model.vowel_tokens.nonzero().flatten()][-4:] == ["a", "e", "o", "u"] and not model.vowel_tokens[80:].any()
model.eval()
c = model.config
export.export(model, out / "compare.onnx", external_noise=True, optimized=True)
export.export(model, out / "model.onnx", optimized=True)
session = ort.InferenceSession(str(out / "compare.onnx"))
rng, phones = torch.Generator().manual_seed(1), sorted(text.PHONE_IDS)
for n in (4, 12, 60, 200):
    ids = torch.tensor([[1, 86] + [phones[int(torch.randint(len(phones) - 1, (1,), generator=rng))] if i % 5 else 3 for i in range(1, n)] + [2]])
    stress = torch.randint(2, ids.shape, generator=rng)
    a, _, d = model.synthesize(ids, stress, torch.tensor([ids.shape[1]]), torch.tensor([0]), seed=5)
    noise = torch.randn(int(d["durations"].sum()) * c.hop, generator=torch.Generator().manual_seed(5))[None]
    w, lengths = session.run(None, {"tokens": ids.numpy(), "stress": stress.numpy(), "voice": np.array([0]), "speed": np.ones(1, np.float32),
                                    "pitch_shift": np.zeros(1, np.float32), "pitch_range": np.ones(1, np.float32), "noise": noise.numpy()})
    a = a[0].numpy()
    same = (lengths == d["durations"].numpy()).all()
    print(ids.shape[1], "symbols, lengths", "same," if same else "differ,", f"difference {10 * np.log10(((w[0] - a) ** 2).mean() / (a ** 2).mean()):.0f} dB")
(out / "compare.onnx").unlink()
for name, known in (("model", symbols), ("english", symbols[:76])):
    json.dump({"sample_rate": c.sample_rate, "hop": c.hop, "voices": ["MX1"], "symbols": known, "max_tokens": c.max_tokens, "max_frames": c.max_frames,
               "frontend": "tiny-speech" if name == "model" else "dizione", "inputs": list(export.INPUTS), "outputs": list(export.OUTPUTS)},
              open(out / f"{name}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
