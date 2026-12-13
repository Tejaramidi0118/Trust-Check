"""Estimate incremental memory and CPU seconds with the current demo imports. No public listener."""

from images import prep, classify
from cpu import start, rss
import sys, time, json, io
from pathlib import Path
from PIL import Image, ImageOps

sys.path.insert(0, "../../backend")
import main

print("app with ORT", rss(), flush=True)
run = start(Path("cache/image.onnx"))
data = list(map(json.loads, open("image.jsonl")))
with open("app-memory.jsonl", "w") as out:
    for r in [
        x for x in data if x["view"] == 0 and x["group"] in ("forenroute", "ai2k")
    ]:
        raw = (Path("../readiness/data") / r["group"] / r["sha"]).read_bytes()
        t = time.process_time()
        with Image.open(io.BytesIO(raw)) as im:
            img = ImageOps.exif_transpose(im).convert("RGB")
        a = run(prep(img))
        del img
        print(
            json.dumps(
                dict(
                    cpu=time.process_time() - t,
                    peak=rss(),
                    match=classify(a) == r["ref"],
                )
            ),
            file=out,
            flush=True,
        )
