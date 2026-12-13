import numpy as np
import onnx
from onnx import helper as h, numpy_helper as nh

g = onnx.load("cache/image.onnx")
casts = []
for w in g.graph.initializer:
    if w.data_type == onnx.TensorProto.FLOAT and np.prod(w.dims) > 4096:
        name = w.name
        w.CopyFrom(nh.from_array(nh.to_array(w).astype(np.float16), name + "_16"))
        casts.append(h.make_node("Cast", [w.name], [name], to=onnx.TensorProto.FLOAT))
nodes = list(g.graph.node)
del g.graph.node[:]
g.graph.node.extend(casts + nodes)
onnx.checker.check_model(g)
onnx.save(g, "cache/image-half.onnx")
