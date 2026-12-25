"""Jata-Talk-Mini is one ONNX file with two models in it, the voice and the one that adds the vowel marks, and all its inputs are optional,
which Android's ONNX Runtime cannot feed. This writes them as two files with inputs of their own; the numbers in them are not changed.
Usage: split_jata.py jata-talk-mini.onnx OUT_DIR"""
import json, sys
from pathlib import Path
import numpy as np
import onnx
from onnx import TensorProto as T, helper
import onnxruntime as ort

source, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
model = onnx.load(source)
known = {i.name: i for i in model.graph.input}
makers = {name: node for node in model.graph.node for name in node.output}
weights = {i.name: i for i in model.graph.initializer}


def inner(node):
    """Names a node reads, those of its branches included."""
    names = list(node.input)
    for a in node.attribute:
        for g in ([a.g] if a.HasField("g") else []) + list(a.graphs):
            for n in g.node:
                names += inner(n)
            names += [o.name for o in g.output]
    return names


def part(outputs, inputs, path, props=None):
    wanted, seen, used = list(outputs), set(), set()
    while wanted:
        name = wanted.pop()
        if name in seen or name in inputs:
            continue
        seen.add(name)
        if name in weights:
            used.add(name)
        elif name in makers:
            wanted += inner(makers[name])
    nodes = [n for n in model.graph.node if any(o in seen for o in n.output)]
    outs = [o for o in model.graph.output if o.name in outputs]
    graph = helper.make_graph(nodes, "g", [known[i] if i in known else helper.make_tensor_value_info(i, weights[i].data_type, None) for i in inputs],
                              outs, [i for i in model.graph.initializer if i.name in used])
    new = helper.make_model(graph, opset_imports=model.opset_import, ir_version=model.ir_version)
    for k, v in (props or {}).items():
        entry = new.metadata_props.add()
        entry.key, entry.value = k, v
    onnx.checker.check_model(new)
    onnx.save(new, path)


meta = json.loads({p.key: p.value for p in model.metadata_props}["jata_talk_mini"])
VOICE = ["tokens", "stress", "voice", "speed", "pitch_shift", "pitch_range"]
part(["audio", "durations"], VOICE, out / "model.onnx")
part(["vowel_logits"], ["chars"], out / "vowels.onnx")
json.dump({**meta["tts"], "vowels": meta["vowels"]}, open(out / "model.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

whole = ort.InferenceSession(str(source))
voice, vowels = (ort.InferenceSession(str(out / n)) for n in ("model.onnx", "vowels.onnx"))
feed = {"tokens": np.array([[1, 20, 74, 30, 75, 6, 2]]), "stress": np.zeros((1, 7), np.int64), "voice": np.array([1]), "speed": np.ones(1, np.float32),
        "pitch_shift": np.zeros(1, np.float32), "pitch_range": np.ones(1, np.float32)}
a, b = (s.run(["audio", "durations"], feed) for s in (whole, voice))
print("same lengths", (a[1] == b[1]).all(), a[0].shape, "sound differs by", float(np.abs(a[0] - b[0]).max()), "of", float(np.abs(a[0]).max()))
chars = {"chars": np.arange(1, 30)[None]}
print("same vowels", np.array_equal(whole.run(["vowel_logits"], chars)[0], vowels.run(None, chars)[0]))
