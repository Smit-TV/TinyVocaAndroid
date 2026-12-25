"""The large weights of an ONNX model in 16 bits instead of 32 (made 32 again when it is loaded), so the file is half as big.
Usage: halve.py MODEL.onnx OUT.onnx"""
import onnx, numpy as np, sys
from onnx import numpy_helper as nh, helper as h, TensorProto as T
src,dst=sys.argv[1:]
m=onnx.load(src); g=m.graph
new=[];n=0;keep=0
inits=list(g.initializer); del g.initializer[:]
for t in inits:
    a=nh.to_array(t)
    if a.dtype==np.float32 and a.size>=1024 and np.abs(a).max()<60000:
        b=a.astype(np.float16)
        g.initializer.append(nh.from_array(b,t.name+"_h"))
        new.append(h.make_node("Cast",[t.name+"_h"],[t.name],to=T.FLOAT,name=t.name+"_cast")); n+=1
    else: g.initializer.append(t); keep+=a.nbytes
nodes=list(g.node); del g.node[:]; g.node.extend(new+nodes)
onnx.checker.check_model(m); onnx.save(m,dst); print(n,"tensors halved, left",keep)
