"""Erdapfel-TinyVoca (apptor, CC BY 4.0) as one acoustic model for the app: web/models/erdapfel-encoder.onnx and -decoder.onnx
with what web/erdapfel.js does between them (the style of the voice with the Austrian one, the frames of each sound, the noise).
Its outputs mel, f0 and uv are those of Kartoffel's acoustic.onnx; kartoffel-vocoder.onnx makes the sound of them.
Usage: convert_erdapfel.py FOLDER_OF_WEB_MODELS OUT.onnx"""
import json
import sys
from pathlib import Path

import numpy as np
import onnx
from onnx import TensorProto as T, compose, helper as h, numpy_helper

ACCENT = 1.6  # as the author's page has it; 0 is Kartoffel's own German
folder, out = Path(sys.argv[1]), Path(sys.argv[2])
meta = json.loads((folder / "erdapfel.json").read_text(encoding="utf-8"))
tables = np.fromfile(folder / "voices.bin", dtype="<f4").reshape(2, len(meta["speakers"]), meta["channels"])
at = meta["speakers"].index("AT")
style = tables[0] + ACCENT * (tables[0][at] - tables[0])
phones = np.zeros(len(meta["symbols"]), dtype=bool)
phones[meta["phone_ids"]] = True

encoder = compose.add_prefix(onnx.load(folder / "erdapfel-encoder.onnx"), "enc/")
decoder = compose.add_prefix(onnx.load(folder / "erdapfel-decoder.onnx"), "dec/")
nodes, constants = [], []


def const(name, value, dtype):
    constants.append(numpy_helper.from_array(np.asarray(value, dtype=dtype), name))
    return name


def node(op, inputs, output, **attributes):
    nodes.append(h.make_node(op, inputs, [output], name=output, **attributes))
    return output


const("styles", style[:at], np.float32), const("frame_voices", tables[1][:at], np.float32), const("phones", phones, bool)
for name, value in dict(zero=0, one=1, two=2, m1=-1).items():
    const(name, value, np.int64)
for name, value in dict(f0_=0, f1=1, half=.5, four=4, longest=np.log1p(400)).items():
    const(name, value, np.float32)
const("ax0", [0], np.int64), const("ax1", [1], np.int64), const("flat", [-1], np.int64)

node("Gather", ["styles", "speaker"], "enc/style"), node("Gather", ["frame_voices", "speaker"], "dec/frame_voice")
node("Identity", ["tokens"], "enc/tokens"), node("Identity", ["stress"], "enc/stress")
before, nodes = nodes, []

# the frames of each sound: max(round(expm1(d) / speed), 1), and none for a mark that is not to be a pause
node("Squeeze", ["enc/duration", "ax0"], "d")
node("Gather", ["d", "zero"], "d0", axis=1), node("Gather", ["d", "one"], "d1", axis=1)
node("Clip", ["d0", "f0_", "longest"], "dc"), node("Exp", ["dc"], "de"), node("Sub", ["de", "f1"], "dm"), node("Div", ["dm", "speed"], "ds")
node("Round", ["ds"], "dr"), node("Max", ["dr", "f1"], "frames")
node("Reshape", ["tokens", "flat"], "ids"), node("Gather", ["phones", "ids"], "is_phone"), node("Greater", ["d1", "f0_"], "paused")
node("Or", ["is_phone", "paused"], "heard"), node("Where", ["heard", "frames", "f0_"], "dur")
# frame -> its sound, how far into it, and how long it is
node("CumSum", ["dur", "zero"], "ends"), node("Sub", ["ends", "dur"], "starts")
node("ReduceSum", ["dur"], "total_f", keepdims=0), node("Cast", ["total_f"], "total", to=T.INT64)
node("Range", ["zero", "total", "one"], "at_i"), node("Cast", ["at_i"], "at", to=T.FLOAT)
node("Unsqueeze", ["at", "ax1"], "at_"), node("Unsqueeze", ["ends", "ax0"], "ends_"), node("LessOrEqual", ["ends_", "at_"], "past")
node("Cast", ["past"], "past_i", to=T.INT64), node("ReduceSum", ["past_i", "ax1"], "index", keepdims=0)
node("Gather", ["starts", "index"], "start"), node("Gather", ["dur", "index"], "length")
node("Sub", ["at", "start"], "into"), node("Add", ["into", "half"], "into_"), node("Div", ["into_", "length"], "rel"), node("Sub", ["f1", "rel"], "left")
node("Add", ["length", "f1"], "l1"), node("Log", ["l1"], "ll"), node("Div", ["ll", "four"], "lf")
for name in ("rel", "left", "lf"):
    node("Unsqueeze", [name, "ax1"], name + "_")
node("Concat", ["rel_", "left_", "lf_"], "features", axis=1)
node("Unsqueeze", ["features", "ax0"], "dec/features"), node("Unsqueeze", ["index", "ax0"], "dec/index")
node("Unsqueeze", ["total", "ax0"], "total_"), const("noise_shape", [1, 8], np.int64), node("Concat", ["noise_shape", "total_"], "shape", axis=0)
node("ConstantOfShape", ["shape"], "empty", value=h.make_tensor("v", T.FLOAT, [1], [0.0])), node("RandomNormalLike", ["empty"], "dec/z")
node("Identity", ["enc/hidden"], "dec/hidden")
after = [h.make_node("Identity", ["dec/" + n], [n], name="out/" + n) for n in ("mel", "f0", "uv")] + [
    h.make_node("Unsqueeze", ["dur", "ax0"], ["durations_f"]), h.make_node("Cast", ["durations_f"], ["durations"], to=T.INT64)]

graph = h.make_graph([*before, *encoder.graph.node, *nodes, *decoder.graph.node, *after], "erdapfel",
    [h.make_tensor_value_info("tokens", T.INT64, [1, "tokens"]), h.make_tensor_value_info("stress", T.INT64, [1, "tokens"]),
     h.make_tensor_value_info("speaker", T.INT64, [1]), h.make_tensor_value_info("speed", T.FLOAT, [1])],
    [h.make_tensor_value_info("mel", T.FLOAT, [1, "frames", 80]), h.make_tensor_value_info("f0", T.FLOAT, [1, "frames"]),
     h.make_tensor_value_info("uv", T.FLOAT, [1, "frames"]), h.make_tensor_value_info("durations", T.INT64, [1, "tokens"])],
    [*constants, *encoder.graph.initializer, *decoder.graph.initializer])
model = h.make_model(graph, opset_imports=[h.make_opsetid("", 17)], ir_version=8, producer_name="tinyvoca-android")
onnx.checker.check_model(model, full_check=True)
onnx.save(model, out)
