"""The expressive English model parlando-5m (DanielSuncost, Apache-2.0) with the six inputs of every tiny-voca model: the others (style,
lengths, pauses, glides, curves) are fixed to what its config.json calls neutral.  neutral_inputs.py MODEL.onnx OUT.onnx"""
import sys

import numpy as np
import onnx
from onnx import helper as h, numpy_helper as nh, TensorProto as T

m = onnx.load(sys.argv[1])
g = m.graph
SHAPES = {"duration_scale": (1.0, 0), "pauses": (-1.0, 0), "word_offsets": (0.0, 2), "word_mask": (0.0, 0), "voice_quality": (0.0, 3), "glides": (0.0, 3), "curves": (0.0, 16)}
kept = [i for i in g.input if i.name not in SHAPES and i.name != "style"]
assert {i.name for i in g.input} - {i.name for i in kept} == {*SHAPES, "style"}
del g.input[:]
g.input.extend(kept)
g.initializer.append(nh.from_array(np.zeros((1, 8), np.float32), "style"))
nodes = [h.make_node("Shape", ["tokens"], ["_size"])]
for name, (value, depth) in SHAPES.items():
    shape = "_size"
    if depth:
        g.initializer.append(nh.from_array(np.array([depth], np.int64), f"_{name}_depth"))
        nodes.append(h.make_node("Concat", ["_size", f"_{name}_depth"], [f"_{name}_shape"], axis=0))
        shape = f"_{name}_shape"
    nodes.append(h.make_node("ConstantOfShape", [shape], [name], value=h.make_tensor("v", T.FLOAT, [1], [value])))
old = list(g.node)
del g.node[:]
g.node.extend(nodes + old)
onnx.checker.check_model(m)
onnx.save(m, sys.argv[2])
