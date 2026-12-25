"""Some models give the vowel of a letter or a syllable said alone 10 to 30 ms, too little to hear: they learned from sentences.
This gives the vowels of such a short text a least length, in the model itself, so whoever runs it has it; longer texts stay as they are.

Usage: lengthen_short.py MODEL.onnx MODEL.json OUT.onnx VOWELS FRAMES [FRAMES_OF_TWO ...]
VOWELS: the symbols, separated by spaces, or "from:SYMBOL" for SYMBOL and all after it; FRAMES: for a text of one sound, of two sounds, ..."""
import json
import sys

import numpy as np
import onnx
from onnx import helper, numpy_helper

source, config, out, vowels, *least = sys.argv[1:]
symbols = json.load(open(config, encoding="utf-8"))["symbols"]
first = symbols.index(vowels[5:]) if vowels.startswith("from:") else None
vowel = np.array([i >= first if first is not None else s in vowels.split() for i, s in enumerate(symbols)])
model = onnx.load(source)
graph = model.graph
constants = {n.output[0]: numpy_helper.to_array(n.attribute[0].t) for n in graph.node if n.op_type == "Constant" and n.attribute[0].HasField("t")}
phones = next(constants[n.input[0]] for n in graph.node if n.op_type == "Gather" and n.input[1] == "tokens" and n.input[0] in constants
              and constants[n.input[0]].dtype == bool).copy()
assert len(phones) == len(symbols) and not vowel[~phones].any() and vowel.any(), (len(phones), len(symbols))
at = next(i for i, n in enumerate(graph.node) if "durations" in n.output)
graph.node[at].output[0] = "short/predicted"
table = np.array([0, *map(float, least), 0], np.float32)  # by the number of sounds; the last is for all longer texts
graph.initializer.extend(numpy_helper.from_array(a, f"short/{n}") for n, a in (
    ("phones", phones.astype(np.int64)), ("vowels", vowel.astype(np.float32)), ("table", table), ("last", np.array(len(table) - 1)), ("axis", np.array([1]))))
nodes = [helper.make_node("Gather", ["short/phones", "tokens"], ["short/sounds"]),
         helper.make_node("ReduceSum", ["short/sounds", "short/axis"], ["short/count"], keepdims=1),
         helper.make_node("Min", ["short/count", "short/last"], ["short/row"]),
         helper.make_node("Gather", ["short/table", "short/row"], ["short/frames"]),
         helper.make_node("Gather", ["short/vowels", "tokens"], ["short/here"]),
         helper.make_node("Mul", ["short/here", "short/frames"], ["short/wanted"]),
         helper.make_node("Div", ["short/wanted", "speed"], ["short/at_speed"]),
         helper.make_node("Round", ["short/at_speed"], ["short/rounded"]),
         helper.make_node("Cast", ["short/rounded"], ["short/least"], to=onnx.TensorProto.INT64),
         helper.make_node("Max", ["short/predicted", "short/least"], ["durations"])]
for i, node in enumerate(nodes, at + 1):
    graph.node.insert(i, node)
onnx.checker.check_model(model)
onnx.save(model, out)
