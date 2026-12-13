"""Optional local-only Frontier screening. Never fall back to the legacy detector."""
import hashlib
import io
import json
import math
import os
from functools import lru_cache
from pathlib import Path
from threading import Lock

from fastapi import APIRouter, HTTPException, Request
from starlette.concurrency import run_in_threadpool

router = APIRouter()
evaluation = Path(__file__).resolve().parents[1] / "evaluation"
weights = evaluation / "readiness/model-cache/trial-model.safetensors"
calibration = evaluation / "reliability/frontier3/locked.json"
limit = 50 * 1024 * 1024
busy = Lock()


def enabled():
    return (os.getenv("FRONTIER_LOCAL") == "1" and weights.is_file()
            and calibration.is_file())


@lru_cache(maxsize=1)
def load_model():
    import timm
    import torch
    from torchvision import transforms as T
    from safetensors.torch import load_file

    config = json.loads(calibration.read_text())
    manifest = json.loads((evaluation / "reliability/comparison/model.safetensors.json").read_text())
    with weights.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != manifest["file"]["lfs"]["sha256"] or config["model"] != manifest["revision"]:
        raise RuntimeError("Frontier checkpoint mismatch")
    torch.set_num_threads(4)
    model = timm.create_model("vit_small_patch16_384.augreg_in21k_ft_in1k",
                              pretrained=False, num_classes=1)
    model.load_state_dict(load_file(str(weights)))
    prep = T.Compose([T.Resize(440), T.CenterCrop(384), T.ToTensor(),
                      T.Normalize([.485, .456, .406], [.229, .224, .225])])
    return model.eval(), prep, config


def classify(raw):
    from PIL import Image, ImageOps
    try:
        with Image.open(io.BytesIO(raw), formats=["JPEG", "PNG", "WEBP", "AVIF"]) as src:
            if (src.width * src.height > 40000000 or max(src.size) > 20 * min(src.size)
                    or getattr(src, "is_animated", False)):
                raise HTTPException(422, "Choose a still image up to 40 megapixels with a standard aspect ratio.")
            image = ImageOps.exif_transpose(src).convert("RGB")
    except (OSError, ValueError, Image.DecompressionBombError, SyntaxError) as exc:
        raise HTTPException(422, "Choose a readable JPEG, PNG, WebP or AVIF image.") from exc
    import torch
    model, prep, config = load_model()
    with torch.inference_mode():
        score = model(prep(image).unsqueeze(0)).item()
    if not math.isfinite(score):
        raise RuntimeError("Invalid model output")
    label = "Inconclusive"
    if score < config["real_below"]:
        label = "Likely real"
    elif score > config["ai_above"]:
        label = "Likely AI"
    return {"model": "Frontier", "label": label}


@router.post("/analyze/frontier")
async def screen(request: Request):
    if not enabled():
        raise HTTPException(503, "Frontier is unavailable on this server.")
    if (request.url.hostname not in {"localhost", "127.0.0.1"}
            or request.headers.get("X-TrustCheck") != "image"
            or request.headers.get("origin", str(request.base_url).rstrip("/")) != str(request.base_url).rstrip("/")):
        raise HTTPException(403, "Use the local TrustCheck app to check an image.")
    if not busy.acquire(blocking=False):
        raise HTTPException(429, "Another image is being checked. Try again shortly.")
    try:
        raw = bytearray()
        async for chunk in request.stream():
            if len(raw) + len(chunk) > limit:
                raise HTTPException(413, "Choose an image up to 50 MB.")
            raw.extend(chunk)
        return await run_in_threadpool(classify, raw)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(503, "Frontier could not run. No prediction was made.") from exc
    finally:
        busy.release()
