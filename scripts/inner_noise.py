"""tiny-voca models exported with external noise (an input "noise", as AI Maid K2-3481 of uezo has) with the six inputs of every tiny-voca
model: the noise is drawn inside, as in the usual export.  inner_noise.py MODEL.onnx OUT.onnx"""
import sys

import numpy as np
import onnx
from onnx import helper as h, numpy_helper as nh, TensorProto as T

m = onnx.load(sys.argv[1])
g = m.graph
users = [n for n in g.node if "noise" in n.input]
assert len(users) == 1 and users[0].op_type == "Gather" and users[0].input[0] == "noise", users
taken = users[0]  # noise[:, 0..samples]
kept = [i for i in g.input if i.name != "noise"]
assert len(kept) == len(g.input) - 1
del g.input[:]
g.input.extend(kept)
g.initializer.append(nh.from_array(np.array([0], np.int64), "_noise_axis"))
at = list(g.node).index(taken)
new = [h.make_node("Cast", [taken.input[1]], ["_noise_range"], to=T.FLOAT), h.make_node("Unsqueeze", ["_noise_range", "_noise_axis"], ["_noise_shape"]),
       h.make_node("RandomNormalLike", ["_noise_shape"], [taken.output[0]], dtype=T.FLOAT)]
nodes = list(g.node)
nodes[at:at + 1] = new
del g.node[:]
g.node.extend(nodes)
onnx.checker.check_model(m)
onnx.save(m, sys.argv[2])
