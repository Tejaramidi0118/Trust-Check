from pathlib import Path
import sys, hashlib, json
import numpy as np
import onnx
from onnx import helper as h, numpy_helper as nh

C = Path("cache")


def compress(src, dst, weight_only=False):
    graph = onnx.load(str(src))
    init = {w.name: w for w in graph.graph.initializer}
    casts = {
        n.output[0]: n
        for n in graph.graph.node
        if n.op_type == "Cast" and n.input[0] in init
    }
    remove = set()
    nodes = []
    added = []
    count = 0
    for node in graph.graph.node:
        if node.op_type != "MatMul":
            nodes.append(node)
            continue
        x, w = node.input
        original = casts[w].input[0] if w in casts else w
        if (
            original not in init
            or len(init[original].dims) != 2
            or min(init[original].dims) < 64
        ):
            nodes.append(node)
            continue
        a = nh.to_array(init[original]).astype(np.float32)
        scale = np.maximum(abs(a).max(axis=0) / 127, 1e-12)
        q = np.rint(a / scale).clip(-127, 127).astype(np.int8)
        k = f"int8_{count}_"
        count += 1
        remove.add(original)
        if w in casts:
            remove.add(w)
        for key, val in [
            ("weight", q),
            ("scale", scale),
            ("zero", np.zeros(scale.shape if weight_only else (), dtype=np.int8)),
        ]:
            added.append(nh.from_array(val, k + key))
        if weight_only:
            nodes.append(
                h.make_node(
                    "DequantizeLinear",
                    [k + "weight", k + "scale", k + "zero"],
                    [w],
                    axis=1,
                )
            )
            remove.discard(w)
            nodes.append(node)
            continue
        nodes.extend(
            [
                h.make_node(
                    "DynamicQuantizeLinear", [x], [k + "x", k + "xs", k + "xz"]
                ),
                h.make_node(
                    "MatMulInteger",
                    [k + "x", k + "weight", k + "xz", k + "zero"],
                    [k + "raw"],
                ),
                h.make_node(
                    "Cast", [k + "raw"], [k + "float"], to=onnx.TensorProto.FLOAT
                ),
                h.make_node("Mul", [k + "xs", k + "scale"], [k + "s"]),
                h.make_node("Mul", [k + "float", k + "s"], list(node.output)),
            ]
        )
    if weight_only:
        nodes = [n for n in nodes if not (n.op_type == "Cast" and n.input[0] in remove)]
    del graph.graph.node[:]
    graph.graph.node.extend(n for n in nodes if n.output[0] not in remove)
    del graph.graph.initializer[:]
    graph.graph.initializer.extend(v for k, v in init.items() if k not in remove)
    graph.graph.initializer.extend(added)
    assert count > 0
    onnx.save(graph, str(dst))
    onnx.checker.check_model(str(dst))
    print(dst, count, dst.stat().st_size, flush=True)


if __name__ == "__main__":
    if sys.argv[1] in ("video", "weight"):
        p = Path("../video/cache/frames.onnx")
        with p.open("rb") as f:
            assert (
                hashlib.file_digest(f, "sha256").hexdigest()
                == json.load(open("../video/frames.onnx.json"))["sha"]
            )
        if sys.argv[1] == "weight":
            compress(p, C / "video-weight.onnx", True)
        else:
            compress(p, C / "video-int8.onnx")
    else:
        sys.path.insert(0, "../../backend")
        import frontier, torch

        m, _, _ = frontier.load_model()
        for block in m.blocks:
            block.attn.fused_attn = False
        p = C / "image.onnx"
        torch.onnx.export(
            m,
            torch.zeros(1, 3, 384, 384),
            p,
            input_names=["pixels"],
            output_names=["score"],
            opset_version=17,
            dynamo=False,
        )
        compress(p, C / "image-int8.onnx")
