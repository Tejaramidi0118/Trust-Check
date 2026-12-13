"""Exploratory within-clip change model. Uses only pixel statistics."""

from pathlib import Path
import json, hashlib, subprocess
import numpy as np
import cv2
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from collections import Counter


def features(p):
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(p),
            "-vf",
            "fps=8,scale=256:256",
            "-frames:v",
            "32",
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "pipe:1",
        ]
    )
    images = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 256, 256, 3)
    seq = []
    for im in images:
        gray = cv2.cvtColor(im, cv2.COLOR_RGB2GRAY).astype("float32")
        bands = []
        for _ in range(3):
            detail = cv2.Laplacian(gray, cv2.CV_32F)
            residual = np.abs(detail)
            grad = np.abs(np.diff(gray, axis=1))
            bands.extend(
                [
                    residual.mean(),
                    residual.std(),
                    grad.mean(),
                    grad.std(),
                    (residual < 1).mean(),
                ]
            )
            gray = cv2.pyrDown(gray)
        seq.append(bands)
    x = np.log(np.array(seq) + 0.01)
    mid = len(x) // 2
    assert mid >= 2, p
    diff = np.median(x[mid:], 0) - np.median(x[:mid], 0)
    return np.concatenate((diff, abs(diff)))


if __name__ == "__main__":
    cv2.setNumThreads(1)
    model = make_pipeline(StandardScaler(), LogisticRegression(C=0.1, max_iter=1000))
    seen = set()
    results = []
    for group in ["train", "fresh", "clips"]:
        rows = json.loads(Path(group + ".json").read_text())
        if group == "clips":
            rows = [dict(r, label="real") for r in rows if r["name"].startswith("MSVD")]
        ids = {Path(r["path"]).stem for r in rows}
        assert not seen.intersection(ids)
        seen.update(ids)
        X = []
        y = []
        for r in rows:
            p = Path("cache") / r["name"]
            assert hashlib.sha256(p.read_bytes()).hexdigest() == r["sha"]
            X.append(features(p))
            y.append(int(r["label"] == "fake"))
        if group == "train":
            model.fit(X, y)
            continue
        pred = model.predict_proba(X)[:, 1]
        print(group, Counter((a, bool(b > 0.5)) for a, b in zip(y, pred)), flush=True)
        for r, s in zip(rows, pred):
            results.append(
                dict(name=r["name"], label=r["label"], score=float(s), group=group)
            )
    Path("change.json").write_text(json.dumps(results, indent=2))
