"""The model of a package for the scripts, as Engine.kt runs it: one ONNX file, one with a vocoder, or the four of the Sakhiya voices. Every part takes by name
what it needs from the input and from all parts before it."""
from pathlib import Path

import numpy as np
import onnxruntime as ort

PARTS = ("model.onnx", "lengths.onnx", "decoder.onnx", "vocoder.onnx")


class Chain:
    def __init__(self, folder):
        files = [Path(folder) / name for name in PARTS]
        self.sessions = [ort.InferenceSession(str(f), providers=["CPUExecutionProvider"]) for f in files if f.exists()]
        self.marked = len(self.sessions) == len(PARTS)

    def get_inputs(self):
        return self.sessions[0].get_inputs()

    def run(self, _, feed):
        made = dict(feed)
        if self.marked:
            made.update(stress=feed["stress"] & 3, marks=feed["stress"] >> 2)
        for session in self.sessions:
            given = {i.name: made[i.name].reshape(()) if not i.shape and made[i.name].ndim else made[i.name] for i in session.get_inputs()}
            result = session.run(None, given)
            made.update(zip((o.name for o in session.get_outputs()), result))
        return result
