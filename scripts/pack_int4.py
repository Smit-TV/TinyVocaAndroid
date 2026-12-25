"""The weights of a voice published as a GGUF file with 4-bit weights, kept in 4 bits in the ONNX model convert_chibi.py made of it:
about 4 MB instead of 21, with exactly the same numbers. ONNX Runtime unpacks them once, when it prepares the model.

Usage: pack_int4.py MODEL.gguf MODEL.onnx OUT.onnx
Compares the unpacked weights and the sound with those of MODEL.onnx."""
import math, struct, sys
import numpy as np, onnx, onnxruntime as ort
from onnx import helper as h, numpy_helper as nh, TensorProto as T

gguf, source, out = sys.argv[1:]


def blocks(path):
    """{name: (shape, scales, offsets, packed)} of the 4-bit tensors (Q4_0, Q4_1), 32 values to a block."""
    data, at = open(path, "rb").read(), 0

    def take(form):
        nonlocal at
        v = struct.unpack_from("<" + form, data, at); at += struct.calcsize("<" + form)
        return v[0] if len(v) == 1 else v

    def string():
        nonlocal at
        n = take("Q"); at += n
        return data[at - n:at].decode()

    def value(kind):
        if kind == 8: return string()
        if kind == 9:
            inner, n = take("I"), take("Q")
            return [value(inner) for _ in range(n)]
        return take({0: "B", 1: "b", 2: "H", 3: "h", 4: "I", 5: "i", 6: "f", 7: "?", 10: "Q", 11: "q", 12: "d"}[kind])
    assert take("4s") == b"GGUF"
    take("I"); tensors, pairs = take("QQ"); align = 32
    for _ in range(pairs):
        k = string(); v = value(take("I"))
        if k == "general.alignment": align = v
    infos = []
    for _ in range(tensors):
        name, dims = string(), take("I")
        infos.append((name, [take("Q") for _ in range(dims)][::-1], take("I"), take("Q")))
    start, found = -(-at // align) * align, {}
    for name, shape, kind, offset in infos:
        n = math.prod(shape) // 32
        if kind == 2:
            b = np.frombuffer(data, np.dtype([("d", "<f2"), ("q", "u1", 16)]), n, start + offset)
            found[name] = shape, b["d"], None, b["q"]
        elif kind == 3:
            b = np.frombuffer(data, np.dtype([("d", "<f2"), ("m", "<f2"), ("q", "u1", 16)]), n, start + offset)
            found[name] = shape, b["d"], b["m"], b["q"]
    return found


def full(shape, d, m, q):
    v = np.concatenate((q & 15, q >> 4), 1).astype(np.float32)
    v = (v if m is not None else v - 8) * d.astype(np.float32)[:, None]
    return (v if m is None else v + m.astype(np.float32)[:, None]).reshape(shape)


packed = {k: (v, full(*v)) for k, v in blocks(gguf).items()}
model = onnx.load(source); g = model.graph
new, inits, consts = [], [], {}


def const(name, a):
    inits.append(nh.from_array(np.asarray(a), name)); return name


const("p4_16", np.int32(16)); const("p4_8", np.float32(8))


def unpack(target, layout, key):
    (shape, d, m, q), _ = packed[key]
    p = target + "_p4"
    node = lambda op, i, o, **a: (new.append(h.make_node(op, i, [o], **a)), o)[1]
    whole = node("Cast", [const(p + "q", q)], p + "i", to=T.INT32)
    v = node("Cast", [node("Concat", [node("Mod", [whole, "p4_16"], p + "l"), node("Div", [whole, "p4_16"], p + "h")], p + "c", axis=1)], p + "f", to=T.FLOAT)
    if m is None: v = node("Sub", [v, "p4_8"], p + "s")
    v = node("Mul", [v, node("Cast", [const(p + "d", d[:, None])], p + "e", to=T.FLOAT)], p + "m")
    if m is not None: v = node("Add", [v, node("Cast", [const(p + "o", m[:, None])], p + "n", to=T.FLOAT)], p + "a")
    first, order, last = layout
    v = node("Reshape", [v, const(p + "r", np.array(first, np.int64))], p + "z" if order or last else target)
    if order: v = node("Transpose", [v], p + "t" if last else target, perm=order)
    if last: node("Reshape", [v, const(p + "y", np.array(last, np.int64))], target)


def place(a):
    """Which 4-bit tensor an array is, and how it was turned."""
    for key, (_, v) in packed.items():
        if v.size != a.size: continue
        if v.shape == a.shape and np.array_equal(v, a): return key, (v.shape, None, None)
        if a.ndim == 2 and v.ndim == 2 and v.shape == a.shape[::-1] and np.array_equal(v.T, a): return key, (v.shape, [1, 0], None)
        if np.array_equal(v.ravel(), a.ravel()): return key, (a.shape, None, None)
        if a.ndim == 3:  # a kernel, stored position by position
            size, channels, width = a.shape
            if np.array_equal(v.reshape(size, width, channels).transpose(0, 2, 1), a): return key, ((size, width, channels), [0, 2, 1], None)
    return None


def shrink(name, a):
    if a.dtype != np.float32 or a.size < 1000: return False
    seen = a.shape, a.tobytes()
    if seen in consts:
        new.append(h.make_node("Identity", [consts[seen]], [name])); return True
    consts[seen] = name
    at = place(a)
    if at: unpack(name, at[1], at[0])
    elif a.size < 40000: inits.append(nh.from_array(a, name))  # small ones as they are: the pitch hears a rounded one
    else: new.append(h.make_node("Cast", [const(name + "_h", a.astype(np.float16))], [name], to=T.FLOAT)); left.append((name, a.shape))
    return True


left = []
for t in list(g.initializer):
    if not shrink(t.name, nh.to_array(t)): inits.append(t)
nodes = []
for n in g.node:
    if n.op_type == "Constant" and n.attribute[0].name == "value" and shrink(n.output[0], nh.to_array(n.attribute[0].t)): continue
    nodes.append(n)
del g.initializer[:]; g.initializer.extend(inits)
del g.node[:]; g.node.extend(new + nodes)
del g.value_info[:]
onnx.checker.check_model(model)
onnx.save(model, out)

# the same sound: with the noise fixed the two must agree
def run(path):
    m = onnx.load(path)
    for n in m.graph.node:
        if n.op_type.startswith("Random") and not any(a.name == "seed" for a in n.attribute): n.attribute.append(h.make_attribute("seed", 3.0))
    s = ort.InferenceSession(m.SerializeToString())
    ids = np.array([[1] + [8 + (7 * i) % 30 for i in range(60)] + [2]], np.int64)
    return s.run(None, dict(tokens=ids, stress=(ids > 8).astype(np.int64), voice=np.array([0]), speed=np.ones(1, np.float32),
                            pitch_shift=np.zeros(1, np.float32), pitch_range=np.ones(1, np.float32)))
a, b = run(source), run(out)
assert np.array_equal(a[1], b[1]), "other lengths"
import os
print(os.path.getsize(out), "bytes; in 16 bits:", left, "; sound differs by", float(np.abs(a[0] - b[0]).max() / np.abs(a[0]).max()))
