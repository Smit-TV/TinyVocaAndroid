"""The voice George of github.com/lucasavila00/aula-voice (release v0.0.7-george) with the equalizer of its config.json in the model
itself: its author leaves it to the program that speaks. The filters (Audio EQ Cookbook) as one short filter over the sound.

Usage: equalize_george.py MODEL.onnx config.json OUT.onnx"""
import json
import math
import sys

import numpy as np
import onnx
from onnx import helper, numpy_helper

LENGTH = 1024
source, config, out = sys.argv[1:]
config = json.load(open(config, encoding="utf-8"))
rate, eq = config["sample_rate"], config["student_config"]["eq"]


def biquad(f):
    a, w = 10 ** (f["db"] / 40), 2 * math.pi * f["hz"] / rate
    c, s = math.cos(w), math.sin(w)
    if f["type"] == "peaking":
        alpha = s / (2 * f["q"])
        return (1 + alpha * a, -2 * c, 1 - alpha * a), (1 + alpha / a, -2 * c, 1 - alpha / a)
    assert f["type"] == "highshelf", f
    beta = 2 * math.sqrt(a) * s / 2 * math.sqrt(2)  # a slope of 1
    return ((a * (a + 1 + (a - 1) * c + beta), -2 * a * (a - 1 + (a + 1) * c), a * (a + 1 + (a - 1) * c - beta)),
            (a + 1 - (a - 1) * c + beta, 2 * (a - 1 - (a + 1) * c), a + 1 - (a - 1) * c - beta))


answer = np.zeros(LENGTH)
answer[0] = 10 ** (eq["gain"] / 20)
for f in eq["filters"]:
    b, a = biquad(f)
    x, y = answer, np.zeros(LENGTH)
    for n in range(LENGTH):
        y[n] = (sum(b[k] * x[n - k] for k in range(3) if n >= k) - sum(a[k] * y[n - k] for k in (1, 2) if n >= k)) / a[0]
    answer = y
assert np.abs(answer[-64:]).max() < 1e-6
for hz in (300, 1367, 3000, 11000):
    print(hz, "Hz", round(20 * math.log10(abs(np.sum(answer * np.exp(-2j * math.pi * hz / rate * np.arange(LENGTH))))), 2), "dB")

model = onnx.load(source)
graph = model.graph
at = next(i for i, n in enumerate(graph.node) if "audio" in n.output)
graph.node[at].output[list(graph.node[at].output).index("audio")] = "eq/before"
for node in graph.node:
    for i, name in enumerate(node.input):
        if name == "audio":
            node.input[i] = "eq/before"
graph.initializer.extend((numpy_helper.from_array(answer[::-1].astype(np.float32).reshape(1, 1, -1).copy(), "eq/filter"),
                          numpy_helper.from_array(np.array([1]), "eq/axis")))
for i, node in enumerate((helper.make_node("Unsqueeze", ["eq/before", "eq/axis"], ["eq/in"]),
                          helper.make_node("Conv", ["eq/in", "eq/filter"], ["eq/out"], pads=[LENGTH - 1, 0]),
                          helper.make_node("Squeeze", ["eq/out", "eq/axis"], ["audio"])), at + 1):
    graph.node.insert(i, node)
onnx.checker.check_model(model)
onnx.save(model, out)
