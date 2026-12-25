"""Two published ONNX models with a small change, their sound untouched:
  bn-shobdo  muhib-karim/shobdo: its input "weight" gets the name all other models have, "stress"
  es-latam   marcosmaceo/tiny-voca-es with the voices of tiny-voca-latam: two more rows in its tables of voices, as published

Usage: convert_small_changes.py KIND MODEL.onnx MODEL.json OUT_DIR [ae-F1.json ae-M1.json]"""
import hashlib, json, sys
from pathlib import Path
import numpy as np, onnx
from onnx import numpy_helper

kind, model, config, out, *recipes = sys.argv[1:]
data, settings = Path(model).read_bytes(), json.loads(Path(config).read_text(encoding="utf-8"))
graph = onnx.load_from_string(data)
if kind == "bn-shobdo":
    assert not any("stress" in n.input or "stress" in n.output for n in graph.graph.node)
    next(i for i in graph.graph.input if i.name == "weight").name = "stress"
    for node in graph.graph.node:
        for i, name in enumerate(node.input):
            if name == "weight":
                node.input[i] = "stress"
    settings["inputs"] = ["stress" if i == "weight" else i for i in settings["inputs"]]
    settings = {k: v for k, v in settings.items() if k not in ("input", "output")}  # folders of the author's computer
else:
    recipes = [json.loads(Path(r).read_text(encoding="utf-8")) for r in recipes]
    for r in recipes:
        assert r["base_model"]["onnx_sha256"] == hashlib.sha256(data).hexdigest()
    for table in ("model.voices.weight", "model.frame_voices.weight"):
        tensor = next(t for t in graph.graph.initializer if t.name == table)
        rows = np.concatenate([numpy_helper.to_array(tensor), *[np.array([r["rows"][table]], np.float32) for r in recipes]])
        tensor.CopyFrom(numpy_helper.from_array(rows, table))
    settings["voices"] = [*settings["voices"], *[r["id"] for r in recipes]]
onnx.checker.check_model(graph)
Path(out).mkdir(parents=True, exist_ok=True)
onnx.save(graph, Path(out) / "model.onnx")
(Path(out) / "model.json").write_text(json.dumps(settings, ensure_ascii=False, indent=1), encoding="utf-8")
print(kind, [i.name for i in graph.graph.input], settings["voices"])
