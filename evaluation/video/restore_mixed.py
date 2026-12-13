"""Restore only the pinned clips in our three small follow-up manifests."""

import concurrent.futures
import hashlib
import io
import json
from pathlib import Path
import struct
import zipfile
import zlib
import requests

cache = Path("cache")
cache.mkdir(exist_ok=True)
rows = [
    item
    for group in ("fresh", "train", "final")
    for item in json.loads(Path(group + ".json").read_text())
]
repo = "datasets/hafsasalman02/RealOrFake"
revision = "34dcb014374c0b962d2ed7d709ea244e0b010c92"
url = f"https://huggingface.co/{repo}/resolve/{revision}/videos.zip"


def read_range(start, count):
    for _ in range(3):
        with requests.get(
            url,
            headers={"Range": f"bytes={start}-{start+count-1}"},
            stream=True,
            timeout=45,
        ) as response:
            if (
                response.status_code == 206
                and response.headers.get("Content-Range", "").startswith(
                    f"bytes {start}-"
                )
                and len(response.content) == count
            ):
                return response.content
    raise IOError(f"Could not retrieve byte range at {start}")


def restore(item):
    assert item["revision"] == revision and item["repo"] == repo
    assert item["name"] == Path(item["name"]).name
    dest = cache / item["name"]
    if dest.is_file() and hashlib.sha256(dest.read_bytes()).hexdigest() == item["sha"]:
        return
    info = index.getinfo(item["path"])
    pos = info.header_offset + size - len(tail)
    raw = read_range(pos, min(info.compress_size + 1024, size - pos))
    assert raw[:4] == b"PK\x03\x04"
    start = 30 + sum(struct.unpack("<HH", raw[26:30]))
    content = raw[start : start + info.compress_size]
    if info.compress_type == zipfile.ZIP_DEFLATED:
        content = zlib.decompress(content, -15)
    if hashlib.sha256(content).hexdigest() != item["sha"]:
        raise ValueError(item["name"])
    dest.write_bytes(content)


if __name__ == "__main__":
    response = requests.get(
        f"https://huggingface.co/api/{repo}/revision/{revision}?blobs=true", timeout=30
    )
    response.raise_for_status()
    size = next(
        f["size"] for f in response.json()["siblings"] if f["rfilename"] == "videos.zip"
    )
    tail = read_range(size - 500000, 500000)
    index = zipfile.ZipFile(io.BytesIO(tail))
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        list(pool.map(restore, rows))
