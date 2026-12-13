from pathlib import Path
import sys, subprocess as sp, time, hashlib, json, resource
import numpy as np
from fractions import Fraction

C = Path("cache")


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def cases():
    rows = json.loads(Path("clips.json").read_text())
    assert len(set(r["sha"] for r in rows)) == 80
    for n, g in [
        ("fakeasteriod.mp4", "synthetic-example"),
        ("realvideo.mp4", "real-example"),
    ]:
        yield Path("../../../2.Video Testing") / n, g, "local"
    for r in rows:
        p = C / r["name"]
        assert digest(p) == r["sha"]
        yield p, r["path"].split("/")[2], "original"
    for g, n in [("MSVD", 12), ("Sora", 6), ("VEO3", 6)]:
        for i in range(n):
            p = C / f"{g}{i}.mp4"
            q = C / ("low-" + p.name)
            if not q.exists():
                sp.run(
                    [
                        "ffmpeg",
                        "-loglevel",
                        "error",
                        "-i",
                        str(p),
                        "-vf",
                        "scale='if(gt(iw,ih),-2,360)':'if(gt(iw,ih),360,-2)'",
                        "-an",
                        "-c:v",
                        "libx264",
                        "-threads",
                        "3",
                        "-preset",
                        "veryfast",
                        "-crf",
                        "32",
                        str(q),
                    ],
                    check=True,
                )
            yield q, g, "compressed"
    for r in json.loads(Path("pairs.json").read_text()):
        p = C / r["name"]
        assert digest(p) == r["sha"]
        yield p, "Cosmos" if r["label"] == "fake" else "Golden", "paired"


def frames(p, n):
    import cv2

    cap = cv2.VideoCapture(str(p))
    try:
        count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        if count < 1:
            raise ValueError("empty")
        idx = np.linspace(0, count - 1, n).astype(int)
        out = []
        for i in range(count):
            if not cap.grab():
                break
            if i in idx:
                ok, f = cap.retrieve()
                if not ok:
                    raise ValueError("bad frame")
                out.extend([cv2.cvtColor(f, cv2.COLOR_BGR2RGB)] * int((idx == i).sum()))
        assert len(out) == n
        return out
    finally:
        cap.release()


def middle(p):
    j = json.loads(
        sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=width,height,avg_frame_rate:format=duration",
                "-of",
                "json",
                str(p),
            ]
        )
    )
    st = j["streams"][0]
    d = float(j["format"]["duration"])
    fps = float(Fraction(st["avg_frame_rate"]))
    w, h = st["width"], st["height"]
    scale = 448 / min(w, h)
    w, h = [2 * round(k * scale / 2) for k in [w, h]]
    out = []
    for start, filter_ in [((d - 8 / fps - 0.1) / 2, ""), ((d - 2) / 2, "fps=4,")]:
        data = sp.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-ss",
                f"{max(0,start):.3f}",
                "-i",
                str(p),
                "-vf",
                filter_ + f"scale={w}:{h}",
                "-frames:v",
                "8",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "pipe:1",
            ]
        )
        a = np.frombuffer(data, np.uint8).reshape(-1, h, w, 3)
        x, y = (w - 448) // 2, (h - 448) // 2
        out.extend(a[:, y : y + 448, x : x + 448])
        out.extend([a[-1, y : y + 448, x : x + 448]] * (8 - len(a)))
    return out


def setup(kind):
    if kind == "frontier":
        sys.path.insert(0, "../../backend")
        import frontier, torch
        from PIL import Image

        m, prep, cfg = frontier.load_model()

        @torch.inference_mode()
        def run(p):
            s = float(
                np.median(
                    m(
                        torch.stack([prep(Image.fromarray(f)) for f in frames(p, 5)])
                    ).numpy()
                )
            )
            return s, (
                "AI"
                if s > cfg["ai_above"]
                else "real" if s < cfg["real_below"] else "uncertain"
            )

        return run
    name = "mae.safetensors" if kind == "mae" else "frames.onnx"
    assert digest(C / name) == json.loads(Path(name + ".json").read_text())["sha"]
    if kind == "mae":
        from transformers import (
            VideoMAEConfig,
            VideoMAEForVideoClassification,
            VideoMAEImageProcessor,
        )
        from safetensors.torch import load_file
        import torch

        torch.set_num_threads(4)
        cfg = VideoMAEConfig.from_json_file(str(C / "mae-config.json"))
        assert cfg.id2label[0] == "ai_generated"
        m = VideoMAEForVideoClassification(cfg)
        state = load_file(str(C / name))
        if any(k.endswith(".query.bias") for k in m.state_dict()):
            state = {
                k.replace(".q_bias", ".query.bias").replace(".v_bias", ".value.bias"): v
                for k, v in state.items()
            }
        m.load_state_dict(state)
        m.eval()
        prep = VideoMAEImageProcessor.from_dict(
            json.loads((C / "mae-preprocessor_config.json").read_text())
        )

        @torch.inference_mode()
        def run(p):
            batch = prep(frames(p, 16), return_tensors="pt")
            s = float(m(**batch).logits.softmax(-1)[0, 0])
            return s, "AI" if s > 0.5 else "real"

        return run
    import onnxruntime as ort

    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 4
    opts.inter_op_num_threads = 1
    session = ort.InferenceSession(
        str(C / name), opts, providers=["CPUExecutionProvider"]
    )

    def predict(x):
        return session.run(None, {"pixel_values": x})[0].item()

    test = predict(
        ((np.arange(3 * 448**2) % 251) / 125 - 1)
        .astype("float32")
        .reshape(1, 3, 448, 448)
    )
    print("probe", test, flush=True)
    assert abs(test + 3.55314374) < 0.01

    def run(p):
        s = float(
            np.median(
                [
                    predict(
                        np.ascontiguousarray(
                            a.transpose(2, 0, 1)[None], dtype="float32"
                        )
                        / 127.5
                        - 1
                    )
                    for a in middle(p)
                ]
            )
        )
        return s, "AI" if s > 2.0797 else "real"

    return run


if __name__ == "__main__":
    kind = sys.argv[1]
    assert kind in ("mae", "frontier", "gpt")
    run = setup(kind)
    path = Path(kind + ".jsonl")
    done = (
        {r["name"] for r in map(json.loads, path.read_text().splitlines())}
        if path.exists()
        else set()
    )
    for p, g, split in cases():
        if p.name in done:
            continue
        t = time.monotonic()
        s, label = run(p)
        assert np.isfinite(s)
        row = dict(
            name=p.name,
            group=g,
            split=split,
            score=s,
            label=label,
            seconds=round(time.monotonic() - t, 3),
            rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            sha=digest(p),
        )
        with path.open("a") as f:
            print(json.dumps(row), file=f)
        print(p.name, label, row["seconds"], flush=True)
