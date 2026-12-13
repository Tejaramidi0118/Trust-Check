from cpu import start, rss
import numpy as np
from pathlib import Path
import hashlib, json, time, sys
import io
from PIL import Image, ImageOps

F = Path("../reliability/frontier3")
lock = json.loads((F / "locked.json").read_text())


def prep(im):
    w, h = im.size
    im = im.resize(
        (440 * w // min(w, h), 440 * h // min(w, h)), Image.Resampling.BILINEAR
    )
    l = round((im.width - 384) / 2)
    t = round((im.height - 384) / 2)
    x = np.asarray(im.crop((l, t, l + 384, t + 384)), np.float32) / 255
    return np.ascontiguousarray(
        (
            (x - np.float32([0.485, 0.456, 0.406])) / np.float32([0.229, 0.224, 0.225])
        ).transpose(2, 0, 1)[None]
    )


def classify(x):
    return (
        "Likely real"
        if x < lock["real_below"]
        else "Likely AI" if x > lock["ai_above"] else "Inconclusive"
    )


def main(kind):
    run = start(Path("cache") / (kind + ".onnx"))
    out = Path(kind + ".jsonl")
    with out.open("w") as stream:
        for group in ("folder", "forenroute", "ai2k", "web"):
            rows = json.loads((F / (group + "-scores.json")).read_text())["results"]
            for r in rows:
                p = (
                    Path("../../../1.Image Testing") / r["key"]
                    if group == "folder"
                    else Path("../readiness/data")
                    / ("web-sample" if group == "web" else group)
                    / r["sha256"]
                )
                raw = p.read_bytes()
                assert hashlib.sha256(raw).hexdigest() == r["sha256"]
                for v in ([0, 1] if group in ["forenroute", "ai2k"] else [0]):
                    t = time.perf_counter()
                    with Image.open(io.BytesIO(raw)) as im:
                        im = ImageOps.exif_transpose(im).convert("RGB")
                    if v:
                        b = io.BytesIO()
                        im.save(b, format="JPEG", quality=40)
                        im = Image.open(b).convert("RGB")
                    x = prep(im)
                    ready = time.perf_counter()
                    a = run(x)
                    end = time.perf_counter()
                    row = dict(
                        group=group,
                        view=v,
                        sha=r["sha256"],
                        fake=r["fake"],
                        score=a,
                        label=classify(a),
                        ref=r["labels"][v],
                        delta=abs(a - r["logits"][v]),
                        seconds=end - t,
                        infer=end - ready,
                        rss=rss(),
                    )
                    print(json.dumps(row), file=stream, flush=True)
            print(group, len(rows), rss(), flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
