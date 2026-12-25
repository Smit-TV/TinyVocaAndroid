"""Tiny Voca Fast for Android: the reading model of tiny-voca-da for words that are not in its dictionary, run by ONNX Runtime
(the published file runs it with DeepPhonemizer and torch). The files come as the package da-g2p, made by scripts/convert_da_g2p.py."""
import json
from functools import lru_cache
from pathlib import Path

import numpy as np

DIRECTORY = Path()
_START, _END, _FIRST = 1, 2, 3


@lru_cache(maxsize=1)
def _model():
    import onnxruntime
    options = onnxruntime.SessionOptions()
    options.intra_op_num_threads = 1
    known = json.loads((DIRECTORY / "g2p.json").read_text(encoding="utf-8"))
    pairs = json.loads((DIRECTORY / "symbols.json").read_text(encoding="utf-8"))["pairs"]
    decode = {char: (phone, stress) for phone, stress, char in pairs}
    encoder, decoder = (onnxruntime.InferenceSession(str(DIRECTORY / name), options, providers=["CPUExecutionProvider"])
                        for name in ("encoder.onnx", "decoder.onnx"))
    return encoder, decoder, {c: i + _FIRST for i, c in enumerate(known["letters"])}, [decode.get(c) for c in known["phones"]]


@lru_cache(maxsize=4096)
def predict(word):
    """One word -> tuple of (NST phone, stress) pairs, or None."""
    encoder, decoder, letters, phones = _model()
    word = word.casefold()
    if not any(c.isalpha() for c in word) or not all(c in letters for c in word) or len(word) > 98:
        return None
    memory = encoder.run(None, {"text": np.array([[_START, *(letters[c] for c in word), _END]], np.int64)})[0]
    said = [_START]
    while len(said) < 100:
        following = int(decoder.run(None, {"phones": np.array([said], np.int64), "memory": memory})[0][0])
        if following == _END:
            break
        said.append(following)
    return tuple(phones[i - _FIRST] for i in said[1:] if i >= _FIRST and phones[i - _FIRST]) or None
