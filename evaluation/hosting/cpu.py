import time, json, sys, resource, hashlib
from pathlib import Path
import numpy as np
import onnxruntime as ort


def rss():
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1048576, 1)


def start(p):
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    opts.inter_op_num_threads = 1
    opts.add_session_config_entry("session.intra_op.allow_spinning", "0")
    t = time.perf_counter()
    sess = ort.InferenceSession(str(p), opts, providers=["CPUExecutionProvider"])
    print("load", p, round(time.perf_counter() - t, 3), rss(), flush=True)

    def run(a):
        result = sess.run(None, {sess.get_inputs()[0].name: a})[0].item()
        assert np.isfinite(result)
        return result

    return run


def video(kind):
    sys.path.insert(0, "../video")
    from bench import middle

    p = (
        Path("cache/video-" + kind + ".onnx")
        if kind in ("weight", "int8")
        else Path("../video/cache/frames.onnx")
    )
    run = start(p)
    rows = list(map(json.loads, open("../video/gpu.jsonl")))
    targets = rows[:2] + [
        next(r for r in rows if r["name"] == n + ".mp4")
        for n in (
            "MSVD0",
            "Sora0",
            "MSVD1",
            "VEO30",
            "low-MSVD0",
            "low-Sora0",
            "low-MSVD1",
            "low-VEO30",
            "real10",
            "fake10",
            "real0",
            "fake0",
            "real11",
            "fake11",
        )
    ]
    if kind in ("original", "weight"):
        targets = targets[:2]
    out = Path("video-" + kind + ".jsonl")
    done = (
        {r["name"] for r in map(json.loads, out.read_text().splitlines())}
        if out.exists()
        else set()
    )
    for r in targets:
        if r["name"] in done:
            continue
        f = (
            Path("../../../2.Video Testing")
            if r["split"] == "local"
            else Path("../video/cache")
        ) / r["name"]
        assert hashlib.sha256(f.read_bytes()).hexdigest() == r["sha"]
        t = time.perf_counter()
        a = middle(f)
        scores = [
            run(
                np.ascontiguousarray(x.transpose(2, 0, 1)[None], dtype=np.float32)
                / 127.5
                - 1
            )
            for x in a
        ]
        elapsed = time.perf_counter() - t
        row = dict(
            name=r["name"],
            group=r["group"],
            split=r["split"],
            reference=r["score"],
            actual=float(np.median(scores)),
            seconds=elapsed,
            rss=rss(),
            scores=scores,
        )
        with out.open("a") as stream:
            print(json.dumps(row), file=stream)
        print(r["name"], round(row["actual"], 3), round(elapsed, 2), rss(), flush=True)


if __name__ == "__main__":
    video(sys.argv[1])
