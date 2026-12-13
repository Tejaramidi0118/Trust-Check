"""Pinned, offline-testable screening implementation."""

import hashlib
import json
import math
from pathlib import Path
from statistics import median

import cv2
import numpy as np
import timm
import torch
from PIL import Image, ImageOps
from safetensors.torch import load_file
from torchvision import transforms as T

import gpttrace

MODELS = json.loads(Path(__file__).with_name("models.json").read_text())


def checkpoint(kind, local=None):
    cfg = MODELS[kind]
    if local is None:
        from huggingface_hub import hf_hub_download

        local = hf_hub_download(
            cfg["repo"], cfg["path"], revision=cfg["revision"], token=False
        )
    with open(local, "rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != cfg["sha"]:
            raise RuntimeError("Unexpected checkpoint")
    return str(local)


def check_file(path):
    if not path or not 0 < Path(path).stat().st_size <= 50_000_000:
        raise ValueError("Select a file up to 50 MB.")


def image_input(path):
    check_file(path)
    with Image.open(path, formats=["JPEG", "PNG", "WEBP", "AVIF"]) as im:
        if (
            im.width * im.height > 40_000_000
            or max(im.size) > 20 * min(im.size)
            or getattr(im, "is_animated", False)
        ):
            raise ValueError("Choose a still image up to 40 MP.")
        rgb = ImageOps.exif_transpose(im).convert("RGB")
    return T.Compose(
        [
            T.Resize(440),
            T.CenterCrop(384),
            T.ToTensor(),
            T.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
        ]
    )(rgb).unsqueeze(0)


def video_input(path):
    check_file(path)
    with open(path, "rb") as stream:
        if stream.read(12)[4:8] != b"ftyp":
            raise ValueError("Select an MP4 file.")
    cap = cv2.VideoCapture(str(path), cv2.CAP_FFMPEG)
    try:
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        w, h = [
            int(cap.get(k))
            for k in (cv2.CAP_PROP_FRAME_WIDTH, cv2.CAP_PROP_FRAME_HEIGHT)
        ]
        if not (
            16 <= n <= 7200
            and 0 < fps <= 120
            and 1 <= n / fps <= 60
            and 0 < w * h <= 4096 * 2160
        ):
            raise ValueError(
                "Select a 1–60 second MP4 with at least 16 frames, up to 4K."
            )
        frames = []
        for i in np.linspace(0, n - 1, 16, dtype=int):
            if not cap.set(cv2.CAP_PROP_POS_FRAMES, int(i)):
                raise ValueError("Cannot seek video.")
            ok, frame = cap.read()
            if not ok:
                raise ValueError("Incomplete video.")
            h, w = frame.shape[:2]
            d = min(h, w)
            y, x = (h - d) // 2, (w - d) // 2
            resized = cv2.resize(
                frame[y : y + d, x : x + d], (448, 448), interpolation=cv2.INTER_AREA
            )
            frames.append(resized[:, :, ::-1].transpose(2, 0, 1))
        return np.ascontiguousarray(frames, dtype=np.float32) / 127.5 - 1
    finally:
        cap.release()


def summarize(scores):
    if len(scores) != 16 or not all(map(math.isfinite, scores)):
        raise ValueError("Invalid frame scores")
    count = sum(float(s) > 2.0797 for s in scores)
    quarters = sum(bool(median(scores[i : i + 4]) > 2.0797) for i in range(0, 16, 4))
    if median(scores) > 2.0797 and quarters >= 3:
        label = "Strong AI-generation signals"
    elif count or median(scores) > -0.0452:
        label = "Inconclusive"
    else:
        label = "No strong AI-generation signals"
    return dict(
        model="GPTTrace",
        label=label,
        flagged=count,
        sampled=16,
        percentage=math.floor(100 * count / 16 + 0.5),
        meaning="Share of sampled frames flagged. This is not an authenticity probability.",
    )


class Detector:
    def __init__(self, device, paths=None):
        self.device = device
        paths = paths or {}
        model = timm.create_model(
            "vit_small_patch16_384.augreg_in21k_ft_in1k",
            pretrained=False,
            num_classes=1,
        )
        model.load_state_dict(load_file(checkpoint("image", paths.get("image"))))
        self.frontier = model.eval().to(device)
        self.frames = gpttrace.load(checkpoint("video", paths.get("video")), device)

    @torch.inference_mode()
    def image(self, data):
        score = self.frontier(data.to(self.device)).item()
        if not math.isfinite(score):
            raise ValueError("Invalid image output")
        cfg = MODELS["image"]
        label = (
            "Likely real"
            if score < cfg["real"]
            else "Likely AI" if score > cfg["ai"] else "Inconclusive"
        )
        return dict(model="Frontier", label=label)

    def video(self, data):
        probe = (
            ((np.arange(3 * 448**2) % 251) / 125 - 1)
            .astype("float32")
            .reshape(1, 3, 448, 448)
        )
        if not abs(float(self.frames(probe)[0]) + 3.55314374) < 0.01:
            raise RuntimeError("Video model check failed")
        return summarize(
            np.concatenate([self.frames(batch) for batch in np.split(data, 4)]).tolist()
        )
