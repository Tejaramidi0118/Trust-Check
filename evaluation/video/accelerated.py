"""Evaluate the pinned GPTTrace ONNX frame graph with batched PyTorch operations on Apple Silicon."""

from bench import *
import torch, onnx
import torch.nn.functional as F


def load():
    p = C / "frames.onnx"
    assert digest(p) == json.loads(Path("frames.onnx.json").read_text())["sha"]
    graph = onnx.load(str(p)).graph

    def tensor(a):
        return torch.from_numpy(onnx.numpy_helper.to_array(a).copy()).float().to("mps")

    w = {a.name.removesuffix("__fp16"): tensor(a) for a in graph.initializer}
    for n in graph.node:
        if n.op_type == "MatMul" and n.input[1] in w:
            key = (
                "m."
                + ("backbone." if "/blocks." in n.name else "")
                + n.name[1:].split("/MatMul")[0].replace("/", ".")
            )
            w[key + ".weight"] = w[n.input[1]].T
        if n.name in ["/blocks.0/attn/Constant_13", "/blocks.0/attn/Constant_25"]:
            w[n.name[-2:]] = tensor(n.attribute[0].t)

    def norm(x, k):
        return F.layer_norm(x, (x.shape[-1],), w[k + ".weight"], w[k + ".bias"])

    def linear(x, k):
        return F.linear(x, w[k + ".weight"], w[k + ".bias"])

    def rope(x):
        t = x[:, :, 1:]
        rot = torch.stack((-t[..., 1::2], t[..., ::2]), -1).flatten(-2)
        return torch.cat((x[:, :, :1], t * w["13"] + rot * w["25"]), 2)

    @torch.inference_mode()
    def infer(frames):
        x = torch.from_numpy(frames).to("mps")
        b = len(x)
        x = (
            F.conv2d(x, w["m.backbone.patch_embed.proj.weight"], stride=14)
            .flatten(2)
            .transpose(1, 2)
        )
        x = torch.cat((w["m.backbone.cls_token"].expand(b, -1, -1), x), 1)
        x = norm(x + w["m.backbone.pos_embed"], "m.backbone.norm_pre")
        out = 0
        for i in range(24):
            k = f"m.backbone.blocks.{i}."
            q, keys, v = (
                linear(norm(x, k + "norm1"), k + "attn.qkv")
                .reshape(b, 1025, 3, 16, 64)
                .permute(2, 0, 3, 1, 4)
                .unbind()
            )
            z = F.scaled_dot_product_attention(rope(q), rope(keys), v)
            x = x + linear(z.transpose(1, 2).reshape(b, 1025, 1024), k + "attn.proj")
            x = x + linear(
                F.gelu(linear(norm(x, k + "norm2"), k + "mlp.fc1")), k + "mlp.fc2"
            )
            if i >= 20:
                out = out + w["onnx::Mul_" + str(6804 + 5 * (i - 20))] * norm(
                    x, "m.lns." + str(i - 20)
                )
        patches = out[:, 1:]
        attention = linear(patches, "m.attn").softmax(1)
        pool = torch.cat([out[:, 0], patches.mean(1), (attention * patches).sum(1)], 1)
        return linear(norm(pool, "m.fnorm").relu(), "m.ffc").flatten().cpu().numpy()

    return infer


if __name__ == "__main__":
    infer = load()
    probe = infer(
        ((np.arange(3 * 448**2) % 251) / 125 - 1)
        .astype("float32")
        .reshape(1, 3, 448, 448)
    )
    print("probe", probe, flush=True)
    assert abs(probe[0] + 3.55314374) < 0.01
    ref = {r["name"]: r["score"] for r in map(json.loads, open("gpt.jsonl"))}
    done = (
        {json.loads(r)["name"] for r in Path("gpu.jsonl").read_text().splitlines()}
        if Path("gpu.jsonl").exists()
        else set()
    )
    with open("gpu.jsonl", "a") as f:
        for p, g, split in cases():
            if p.name in done:
                continue
            t = time.monotonic()
            a = (
                np.ascontiguousarray(
                    np.stack(middle(p)).transpose(0, 3, 1, 2), dtype="float32"
                )
                / 127.5
                - 1
            )
            s = float(
                np.median(
                    np.concatenate([infer(a[i : i + 4]) for i in range(0, 16, 4)])
                )
            )
            assert np.isfinite(s)
            delta = abs(s - ref[p.name]) if p.name in ref else None
            print(p.name, s, time.monotonic() - t, delta, flush=True)
            if delta is not None:
                assert delta < 0.01
            row = dict(
                name=p.name,
                group=g,
                split=split,
                score=s,
                label="AI" if s > 2.0797 else "real",
                seconds=round(time.monotonic() - t, 3),
                rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                sha=digest(p),
            )
            print(json.dumps(row), file=f, flush=True)
