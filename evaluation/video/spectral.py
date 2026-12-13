"""Test whether within-clip shifts in the spectrum generalize to unseen scene pairs."""

import json, hashlib
from pathlib import Path
import cv2
import numpy as np
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from collections import Counter

freq = np.fft.fftfreq(256)
bins = np.minimum(31, (np.hypot(freq[:, None], freq[None, :]) * 48).astype(int)).ravel()
counts = np.bincount(bins)
window = cv2.createHanningWindow((256, 256), cv2.CV_32F)


def descriptor(frame):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).astype("float32")
    real, imag = cv2.split(
        cv2.dft((gray - gray.mean()) * window, flags=cv2.DFT_COMPLEX_OUTPUT)
    )
    power = np.bincount(bins, weights=(real * real + imag * imag).ravel()) / counts
    spectrum = np.log(power[2:] + 1e-5)
    residual = cv2.Laplacian(gray, cv2.CV_32F)
    scale = (residual**2).mean() + 1e-5
    corr = [
        (residual[:, k:] * residual[:, :-k]).mean() / scale for k in [1, 2, 3, 4, 6, 8]
    ]
    return np.r_[spectrum - spectrum.mean(), corr, np.log(scale)]


def features(p):
    cap = cv2.VideoCapture(str(p))
    try:
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        end = min(n, round(cap.get(cv2.CAP_PROP_FPS) * 4))
        indices = np.linspace(0, end - 1, 32).astype(int)
        seq = []
        for i in range(end):
            if not cap.grab():
                break
            if i in indices:
                ok, image = cap.retrieve()
                assert ok
                if image.shape[:2] != (256, 256):
                    image = cv2.resize(image, (256, 256), interpolation=cv2.INTER_AREA)
                seq.extend([descriptor(image)] * int((indices == i).sum()))
    finally:
        cap.release()
    quarters = np.median(np.array(seq).reshape(4, 8, -1), axis=1)
    delta = np.diff(quarters, axis=0)
    shifts = np.abs(delta)
    return np.r_[
        np.median(quarters[2:], axis=0) - np.median(quarters[:2], axis=0),
        shifts.max(0),
        shifts[1] - (shifts[0] + shifts[2]) / 2,
    ]


if __name__ == "__main__":
    cv2.setNumThreads(1)
    model = make_pipeline(StandardScaler(), LogisticRegression(C=0.1, max_iter=2000))
    seen = set()
    results = []
    for group in ["train", "fresh", "final", "clips"]:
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
    Path("spectral.json").write_text(json.dumps(results, indent=2))
