"""Loopback demo. Fetch only canonical public posts and approved platform CDNs."""

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
import time
from urllib.parse import parse_qs, urlsplit

import requests
from fastapi import APIRouter, Form, HTTPException, Request, Response
from fastapi.responses import FileResponse

router = APIRouter()
ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "evaluation/video/cache/frames.onnx"
SHA = "ef347d40d026370900653ab707e1dd66087af5686593eecb0b19a6b1c5d90819"
ORT = ROOT / "node_modules/onnxruntime-web/dist"
LIMIT = 50 * 1024 * 1024
lock = threading.Lock()
verified = None
CDNS = {
    "instagram": ("cdninstagram.com", "fbcdn.net"),
    "youtube": ("googlevideo.com",),
    "x": ("video.twimg.com",),
}


def local(request):
    if (
        os.getenv("TRUSTCHECK_VIDEO_LOCAL") != "1"
        or request.url.hostname not in ("localhost", "127.0.0.1")
        or request.client.host not in ("127.0.0.1", "::1")
    ):
        raise HTTPException(503, "Video checks are unavailable on this server.")


@router.get("/video-assets/{name}")
def assets(name: str, request: Request):
    global verified
    local(request)
    if name == "frames.onnx":
        if not MODEL.is_file():
            raise HTTPException(503, "Video model is missing.")
        stat = MODEL.stat()
        version = (stat.st_size, stat.st_mtime_ns)
        if verified != version:
            with MODEL.open("rb") as f:
                if hashlib.file_digest(f, "sha256").hexdigest() != SHA:
                    raise HTTPException(503, "Model integrity check failed.")
            verified = version
        path = MODEL
    elif name in {
        "ort.webgpu.min.js",
        "ort-wasm-simd-threaded.jsep.mjs",
        "ort-wasm-simd-threaded.jsep.wasm",
        "ort-wasm-simd-threaded.asyncify.mjs",
        "ort-wasm-simd-threaded.asyncify.wasm",
        "ort-wasm-simd-threaded.jspi.mjs",
        "ort-wasm-simd-threaded.jspi.wasm",
    }:
        path = ORT / name
    else:
        raise HTTPException(404)
    if not path.is_file():
        raise HTTPException(503, "Video runtime is unavailable.")
    return FileResponse(
        path,
        headers={
            "Cache-Control": "private, max-age=86400",
            "Cross-Origin-Resource-Policy": "same-origin",
        },
    )


def canonical(value):
    error = HTTPException(
        422, "Enter a public YouTube video, Instagram Reel or post, or X post URL."
    )
    try:
        u = urlsplit(value.strip())
        if u.scheme != "https" or u.username is not None or u.port is not None:
            raise error
    except ValueError:
        raise error
    host = (u.hostname or "").removeprefix("www.")
    path = u.path.rstrip("/")
    if host in {"youtube.com", "m.youtube.com", "youtu.be"}:
        vid = ""
        if host == "youtu.be":
            vid = path[1:]
        elif path == "/watch":
            vid = parse_qs(u.query).get("v", [""])[0]
        elif re.fullmatch(r"/(shorts|embed|live)/[\w-]+", path):
            vid = path.split("/")[-1]
        if re.fullmatch(r"[A-Za-z0-9_-]{11}", vid):
            return "youtube", "https://www.youtube.com/watch?v=" + vid
    if host in {"instagram.com", "instagr.am"} and re.fullmatch(
        r"/(reel|p|tv)/[A-Za-z0-9_-]{5,32}", path
    ):
        return "instagram", "https://www.instagram.com" + path + "/"
    if host in {"x.com", "twitter.com", "mobile.twitter.com"}:
        match = re.fullmatch(
            r"/(?:[A-Za-z0-9_]{1,30}|i/web)/status/(\d{5,22})(?:/video/\d+)?", path
        )
        if match:
            return "x", "https://x.com/i/status/" + match[1]
    raise error


def resolve(platform, post):
    args = [
        sys.executable,
        "-m",
        "yt_dlp",
        "--ignore-config",
        "--no-playlist",
        "--no-cache-dir",
        "--no-warnings",
        "--socket-timeout",
        "7",
        "--retries",
        "0",
        "--extractor-retries",
        "0",
        "--skip-download",
        "-J",
        "-f",
        "best[protocol=https][ext=mp4][height<=1080]/best[protocol=https][ext=mp4]/bestvideo[protocol=https][ext=mp4]",
        post,
    ]
    env = {
        k: os.environ[k]
        for k in ("PATH", "HOME", "LANG", "TMPDIR", "SSL_CERT_FILE")
        if k in os.environ
    }
    result = subprocess.run(
        args,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        timeout=27,
        check=True,
        env=env,
    )
    data = json.loads(result.stdout)
    link = data["url"]
    u = urlsplit(link)
    if (
        u.scheme != "https"
        or u.username is not None
        or u.port is not None
        or not any(
            u.hostname == d or (u.hostname or "").endswith("." + d)
            for d in CDNS[platform]
        )
    ):
        raise ValueError("Unsupported stream")
    return link


def retrieve(link):
    deadline = time.monotonic() + 30
    with requests.get(link, timeout=(6, 8), allow_redirects=False, stream=True) as r:
        if r.status_code != 200:
            raise ValueError("Stream unavailable")
        content = bytearray()
        for block in r.iter_content(131072):
            if len(content) + len(block) > LIMIT:
                raise HTTPException(413, "Video exceeds 50 MB. Choose a shorter file.")
            if time.monotonic() > deadline:
                raise TimeoutError()
            content.extend(block)
    if content[4:8] != b"ftyp":
        raise ValueError("Unsupported container")
    return bytes(content)


@router.post("/analyze/public-video")
def public_video(request: Request, url: str = Form(..., max_length=2048)):
    local(request)
    if request.headers.get("X-TrustCheck") != "video" or request.headers.get(
        "origin"
    ) != str(request.base_url).rstrip("/"):
        raise HTTPException(403, "Open the local TrustCheck app.")
    platform, post = canonical(url)
    if not lock.acquire(blocking=False):
        raise HTTPException(429, "Another video is loading. Try again shortly.")
    try:
        return Response(
            retrieve(resolve(platform, post)),
            media_type="video/mp4",
            headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            422,
            "Could not access a public MP4 for this post. It may require sign-in or restrict downloads. Choose a video file you have permission to use.",
        ) from None
    finally:
        lock.release()
