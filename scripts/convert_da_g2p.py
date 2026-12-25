"""The package da-g2p for the Danish voice (gowombat/tiny-voca-da): its reading model, a DeepPhonemizer transformer, as two
ONNX files with 8-bit weights, and its pronunciation dictionary (NST, CC0) as a sorted text file that is searched on the disk.

Usage: convert_da_g2p.py DEEP_PHONEMIZER_SRC MODEL.pt NST_JSON_GZ OUT_DIR
Needs torch, onnx and onnxruntime. Weights are read with weights_only; run without network."""
import gzip, json, random, sys, time
from pathlib import Path
import numpy as np
import torch

source, checkpoint, dictionary, out = sys.argv[1:]
out = Path(out)
out.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, source)
from dp.model.model import AutoregressiveTransformer  # noqa: E402
from dp.preprocessing.text import Preprocessor  # noqa: E402
import onnxruntime as ort  # noqa: E402
from onnxruntime.quantization import QuantType, quantize_dynamic  # noqa: E402

torch.set_num_threads(4)
state = torch.load(checkpoint, map_location="cpu", weights_only=True)
config = state["config"]
model = AutoregressiveTransformer.from_config(config)
model.load_state_dict(state["model"])
model.eval()
tokens = Preprocessor.from_config(config)


LONGEST = 100  # letters or sounds of a word


def attend(layer, x, y, causal=False):
    """torch's MultiheadAttention without padding, for any length: its own export keeps the length of the example."""
    size, heads = layer.embed_dim, layer.num_heads
    q, k, v = (torch.nn.functional.linear(z, w, b).view(-1, heads, size // heads).transpose(0, 1) for z, w, b in
               zip((x, y, y), layer.in_proj_weight.chunk(3), layer.in_proj_bias.chunk(3)))
    score = q @ k.transpose(1, 2) / (size // heads) ** 0.5
    if causal:
        n = torch.arange(x.shape[0])
        score = score.masked_fill(n[None, :] > n[:, None], float("-inf"))
    return layer.out_proj((score.softmax(-1) @ v).transpose(0, 1).reshape(-1, size))


def placed(embedding, position, ids):
    return embedding(ids[0]) + position.scale * position.pe[:LONGEST + 2, 0][:ids.shape[1]]


class Encoder(torch.nn.Module):
    def forward(self, text):
        x = placed(model.encoder, model.pos_encoder, text)
        for l in model.transformer.encoder.layers:
            x = l.norm1(x + attend(l.self_attn, x, x))
            x = l.norm2(x + l.linear2(torch.relu(l.linear1(x))))
        return model.transformer.encoder.norm(x)


class Decoder(torch.nn.Module):
    def forward(self, phones, memory):
        x = placed(model.decoder, model.pos_decoder, phones)
        for l in model.transformer.decoder.layers:
            x = l.norm1(x + attend(l.self_attn, x, x, causal=True))
            x = l.norm2(x + attend(l.multihead_attn, x, memory))
            x = l.norm3(x + l.linear2(torch.relu(l.linear1(x))))
        return model.fc_out(model.transformer.decoder.norm(x)[-1:]).argmax(-1)


encoder, decoder = Encoder().eval(), Decoder().eval()
encoder.model = decoder.model = model
for tensor in model.parameters():
    tensor.requires_grad_(False)
model.pos_encoder.pe.data = model.pos_encoder.pe.data[:LONGEST + 2].clone()
model.pos_decoder.pe.data = model.pos_decoder.pe.data[:LONGEST + 2].clone()
text = torch.tensor([tokens.text_tokenizer("familieretshuset", "da")])
memory = encoder(text)
phones = torch.tensor([[1, 5, 6, 7]])
torch.onnx.export(encoder, (text,), str(out / "enc.onnx"), input_names=["text"], output_names=["memory"], opset_version=17,
                  dynamic_axes={"text": {1: "n"}, "memory": {0: "n"}}, dynamo=False)
torch.onnx.export(decoder, (phones, memory), str(out / "dec.onnx"), input_names=["phones", "memory"], output_names=["next"], opset_version=17,
                  dynamic_axes={"phones": {1: "m"}, "memory": {0: "n"}}, dynamo=False)
for part in ("enc", "dec"):
    quantize_dynamic(str(out / f"{part}.onnx"), str(out / f"{dict(enc='encoder', dec='decoder')[part]}.onnx"), weight_type=QuantType.QInt8, per_channel=True)
    (out / f"{part}.onnx").unlink()
pre = config["preprocessing"]
(out / "g2p.json").write_text(json.dumps({"letters": pre["text_symbols"], "phones": pre["phoneme_symbols"]}, ensure_ascii=False))

entries = json.loads(gzip.open(dictionary).read())["entries"]
# "key TAB spelling TAB sounds", sorted by the key's bytes; of spellings alike but for capitals the author's choice comes first
rows = sorted(((k.casefold(), k != k.casefold(), k, v[0]) for k, v in entries.items()), key=lambda r: (r[0].encode(), r[1], r[2]))
(out / "nst.tsv").write_text("".join(f"{key}\t{'' if spelling == key else spelling}\t{sounds}\n" for key, _, spelling, sounds in rows), encoding="utf-8")

options = ort.SessionOptions()
options.intra_op_num_threads = 1
enc, dec = (ort.InferenceSession(str(out / f"{n}.onnx"), options, providers=["CPUExecutionProvider"]) for n in ("encoder", "decoder"))


def read(word):
    memory = enc.run(None, {"text": np.array([tokens.text_tokenizer(word, "da")])})[0]
    said = [1]
    while said[-1] != 2 and len(said) < 101:
        said.append(int(dec.run(None, {"phones": np.array([said]), "memory": memory})[0][0]))
    return said


model.eval()  # the export leaves it in training
words = [w for w in random.Random(1).sample([k for k in entries if " " not in k and k.isalpha()], 120)]
words += [a + b.casefold() for a, b in zip(words[:60], words[60:])]
same, spent = 0, 0
for word in words:
    batch = {"text": torch.tensor([tokens.text_tokenizer(word, "da")]), "start_index": torch.tensor([1])}
    with torch.no_grad():
        want = model.generate(batch)[0][0].tolist()
    start = time.time(); got = read(word); spent += time.time() - start
    same += got == want
print(len(words), "words,", same, "as the author's model;", f"{1000 * spent / len(words):.0f} ms a word;", len(rows), "entries")
