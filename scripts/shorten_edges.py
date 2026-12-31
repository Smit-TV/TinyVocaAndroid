"""Some models put half a second of the room's hiss before and after the speech, which delays every short text of a screen reader.
This limits the length of the symbols for the beginning and the end, in the model itself. The speech stays as it is.

Usage: shorten_edges.py MODEL.onnx MODEL.json OUT.onnx FRAMES"""
import json
import sys

import numpy as np
import onnx
from onnx import helper, numpy_helper

source, config, out, frames = sys.argv[1:]
symbols = json.load(open(config, encoding="utf-8"))["symbols"]
most = np.array([float(frames) if s in ("<bos>", "<eos>") else 1e6 for s in symbols], np.float32)
assert (most < 1e6).sum() == 2, "no symbols for the beginning and the end"
model = onnx.load(source)
graph = model.graph
at = next(i for i, n in enumerate(graph.node) if "durations" in n.output)
kind = next(o.type.tensor_type.elem_type for o in graph.output if o.name == "durations")
graph.node[at].output[list(graph.node[at].output).index("durations")] = "edges/predicted"
graph.initializer.append(numpy_helper.from_array(most, "edges/table"))
nodes = [helper.make_node("Gather", ["edges/table", "tokens"], ["edges/most"]),
         helper.make_node("Cast", ["edges/predicted"], ["edges/float"], to=onnx.TensorProto.FLOAT),
         helper.make_node("Min", ["edges/float", "edges/most"], ["edges/least"]),
         helper.make_node("Cast", ["edges/least"], ["durations"], to=kind)]
for k, node in enumerate(nodes):
    graph.node.insert(at + 1 + k, node)
onnx.checker.check_model(model)
onnx.save(model, out)
