"""bgmtts3-fast (monydochev, Глас БГ; CC BY 4.0) as one model for the app: text.fp16.onnx and sound.fp16.onnx with what its tts.py
does between them (the frames of each sound, where each frame is in its sound, the noise). Compared with tts.py's own arithmetic.
Usage: convert_bulgarian.py FOLDER_OF_THE_REPOSITORY OUT.onnx"""
import sys
from pathlib import Path

import numpy as np
import onnx
from onnx import TensorProto as T, compose, helper as h, numpy_helper

folder, out = Path(sys.argv[1]), sys.argv[2]
text, sound = (compose.add_prefix(onnx.load(folder / f"{name}.fp16.onnx"), name + "/") for name in ("text", "sound"))
nodes, constants = [], []


def const(name, value, dtype):
    constants.append(numpy_helper.from_array(np.asarray(value, dtype=dtype), name))


def node(op, inputs, output, **attributes):
    nodes.append(h.make_node(op, inputs, [output], name=output, **attributes))


for name, value in dict(zero=0, one=1).items():
    const(name, value, np.int64)
for name, value in dict(f0=0, f1=1, four=4, longest=5.5, pi=np.pi).items():
    const(name, value, np.float32)
const("ax0", [0], np.int64), const("ax1", [1], np.int64), const("flat", [-1], np.int64), const("one_", [1], np.int64), const("hop", [256], np.int64)

node("Identity", ["tokens"], "text/tokens"), node("Identity", ["voice"], "text/voice")
before, nodes = nodes, []
node("Squeeze", ["text/dout", "ax0"], "d"), node("Gather", ["d", "zero"], "d0", axis=1), node("Gather", ["d", "one"], "d1", axis=1)
node("Clip", ["d0", "f0", "longest"], "dc"), node("Exp", ["dc"], "de"), node("Sub", ["de", "f1"], "dm"), node("Div", ["dm", "speed"], "ds")
node("Round", ["ds"], "dr"), node("Max", ["dr", "f1"], "frames"), node("Greater", ["d1", "f0"], "heard")
# the first one is the start, which is there always
node("Shape", ["d1"], "size"), node("Sub", ["size", "one_"], "rest"), node("ConstantOfShape", ["rest"], "falses", value=h.make_tensor("v", T.BOOL, [1], [False]))
const("true", [True], bool), node("Concat", ["true", "falses"], "first", axis=0), node("Or", ["heard", "first"], "kept"), node("Where", ["kept", "frames", "f0"], "dur0")
node("Not", ["heard"], "unheard"), node("And", ["first", "unheard"], "start_only"), node("Where", ["start_only", "f1", "dur0"], "dur")
node("CumSum", ["dur", "zero"], "ends"), node("Sub", ["ends", "dur"], "starts")
node("ReduceSum", ["dur"], "total_f", keepdims=0), node("Cast", ["total_f"], "total", to=T.INT64)
node("Range", ["zero", "total", "one"], "at_i"), node("Cast", ["at_i"], "at", to=T.FLOAT)
node("Unsqueeze", ["at", "ax1"], "at_"), node("Unsqueeze", ["ends", "ax0"], "ends_"), node("LessOrEqual", ["ends_", "at_"], "past")
node("Cast", ["past"], "past_i", to=T.INT64), node("ReduceSum", ["past_i", "ax1"], "index", keepdims=0)
node("Gather", ["starts", "index"], "start"), node("Gather", ["dur", "index"], "length")
node("Sub", ["at", "start"], "into"), node("Div", ["into", "length"], "rel"), node("Sub", ["f1", "rel"], "left")
node("Mul", ["rel", "pi"], "angle"), node("Sin", ["angle"], "arch"), node("Add", ["length", "f1"], "l1"), node("Log", ["l1"], "ll"), node("Div", ["ll", "four"], "lf")
for name in ("rel", "left", "arch", "lf"):
    node("Unsqueeze", [name, "ax1"], name + "_")
node("Concat", ["rel_", "left_", "arch_", "lf_"], "sound/pos", axis=1), node("Identity", ["index"], "sound/idx")
node("Reshape", ["total", "flat"], "total_"), node("Mul", ["total_", "hop"], "samples"), node("Concat", ["one_", "samples"], "shape", axis=0)
node("ConstantOfShape", ["shape"], "empty", value=h.make_tensor("v", T.FLOAT, [1], [0.0])), node("RandomNormalLike", ["empty"], "sound/noise")
node("Identity", ["text/h"], "sound/h"), node("Identity", ["text/style"], "sound/style")
after = [h.make_node("Identity", ["sound/wav"], ["audio"]), h.make_node("Unsqueeze", ["dur", "ax0"], ["durations_f"]), h.make_node("Cast", ["durations_f"], ["durations"], to=T.INT64)]

graph = h.make_graph([*before, *text.graph.node, *nodes, *sound.graph.node, *after], "bgmtts3-fast",
    [h.make_tensor_value_info("tokens", T.INT64, [1, "tokens"]), h.make_tensor_value_info("voice", T.INT64, [1]), h.make_tensor_value_info("speed", T.FLOAT, [1])],
    [h.make_tensor_value_info("audio", T.FLOAT, [1, "samples"]), h.make_tensor_value_info("durations", T.INT64, [1, "tokens"])],
    [*constants, *text.graph.initializer, *sound.graph.initializer])
model = h.make_model(graph, opset_imports=[h.make_opsetid("", 17)], ir_version=8, producer_name="tinyvoca-android")
onnx.checker.check_model(model)
onnx.save(model, out)

import onnxruntime as ort
whole, a = ort.InferenceSession(out), ort.InferenceSession(str(folder / "text.fp16.onnx"))
rng = np.random.default_rng(1)
for n in (3, 20, 90):
    for voice in range(6):
        for speed in (1.0, 1.7):
            tokens = np.array([[0, *rng.integers(1, 60, n)]], np.int64)
            dout = a.run(None, {"tokens": tokens, "voice": np.array([voice])})[2]
            raw = np.expm1(np.clip(dout[0, :, 0], 0, 5.5)) / speed  # as in tts.py
            dur = np.where(dout[0, :, 1] > 0, np.maximum(np.round(raw), 1), 0).astype(np.int64)
            dur[0] = max(dur[0], 1)
            audio, durations = whole.run(None, {"tokens": tokens, "voice": np.array([voice]), "speed": np.array([speed], np.float32)})
            assert (durations[0] == dur).all() and audio.shape == (1, dur.sum() * 256) and np.isfinite(audio).all(), (n, voice, speed)
print("the lengths of all sounds are the same")
