"""A tiny-voca model with one input more than the six this app gives, which stays at one value ("formant" of Jahnavi, the Malayalam voice, at 1).
fixed_input.py MODEL.onnx OUT.onnx NAME VALUE"""
import sys

import numpy as np
import onnx
from onnx import numpy_helper as nh

m = onnx.load(sys.argv[1])
g, name = m.graph, sys.argv[3]
kept = [i for i in g.input if i.name != name]
assert len(kept) == len(g.input) - 1
del g.input[:]
g.input.extend(kept)
g.initializer.append(nh.from_array(np.array([float(sys.argv[4])], np.float32), name))
onnx.checker.check_model(m)
onnx.save(m, sys.argv[2])
