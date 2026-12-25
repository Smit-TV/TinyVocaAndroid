"""Tiny Voca Fast for Android: chibi-yomi's Reader (its infer.py, one sentence at a time), run by ONNX Runtime instead of torch.
The files come as the package ja-yomi, made by scripts/convert_chibi_yomi.py."""
import json

import numpy as np

from .words import Words, load_dictionary, take_accents, take_kana
from .yomi import assemble, layer1, normalize, split_moras


class Reader:
    def __init__(self, folder):
        import onnxruntime
        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = 1
        self.config = config = json.loads((folder / "yomi.json").read_text(encoding="utf-8"))
        self.reading, self.accent = (onnxruntime.InferenceSession(str(folder / name), options, providers=["CPUExecutionProvider"])
                                     for name in ("reading.onnx", "accent.onnx"))
        self.chars = {c: i for i, c in enumerate(config["chars"])}
        self.moras = {m: i for i, m in enumerate(config["moras"])}
        self.words = Words(load_dictionary(folder / "words.tsv"))

    def knows(self, char):
        return char in self.chars

    def read(self, sentence, words=()):
        """A sentence -> layer 1, (symbols, pitch); `words`: (word, kana) of this sentence. Raises yomi.NothingToRead when its
        reading has no kana."""
        text, spans = (self.words.with_words(words) if words else self.words).find(normalize(sentence))
        unknown = self.chars["<unk>"]
        memory, slots = self.reading.run(None, {"chars": np.array([[self.chars.get(c, unknown) for c in text] or [unknown]], np.int64)})
        previous, kana = 0, []
        for slot, token in enumerate(slots[0].astype(int).tolist()):  # a kana for each slot, without repeats and blanks
            sound = self.config["tokens"][token]
            if token != previous and token and (sound != "ー" or kana and kana[-1][0] != "ッ"):  # ー needs a vowel to lengthen
                kana.append((sound, slot // self.config["k"]))
            previous = token
        kana, places = take_kana(kana, spans)
        moras = split_moras(kana)
        if not moras:
            return layer1(text, "", [])  # says that there is nothing to read
        ids = np.array([[self.moras.get(m, self.moras["<unk>"]) for m in moras]], np.int64)
        falls, bounds, longs = (x[0].astype(int).tolist() for x in self.accent.run(None, {"moras": ids, "memory": memory}))
        take_accents(moras, spans, places, falls, bounds, longs, self.config["boundaries"])
        for j, mora in enumerate(moras[1:]):
            if mora == "ー":
                bounds[j] = 0
        self.kana = assemble(moras, falls, bounds, self.config["boundaries"])
        return layer1(text, self.kana, [bool(x) for x in longs])
