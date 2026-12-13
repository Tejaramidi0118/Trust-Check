from fetch import *
import zipfile, io, struct, zlib

repo = "datasets/hafsasalman02/RealOrFake"
j = requests.get("https://huggingface.co/api/" + repo + "?blobs=true").json()
base = "https://huggingface.co/" + repo + "/resolve/" + j["sha"] + "/"
size = next(f["size"] for f in j["siblings"] if f["rfilename"] == "videos.zip")


def chunk(i, n):
    for _ in range(3):
        with requests.get(
            base + "videos.zip",
            headers={"Range": f"bytes={i}-{i+n-1}"},
            stream=True,
            timeout=40,
        ) as r:
            if (
                r.status_code == 206
                and r.headers["Content-Range"].startswith(f"bytes {i}-")
                and len(r.content) == n
            ):
                return r.content
    raise ValueError(i)


tail = chunk(size - 500000, 500000)
index = zipfile.ZipFile(io.BytesIO(tail))
print(index.namelist()[:2], flush=True)
data = list(map(json.loads, requests.get(base + "test.jsonl").text.splitlines()))
rng = random.Random(12132026)
ids = [
    i
    for cat in sorted(set(r["top"] for r in data))
    for i in rng.sample(sorted({r["video_id"] for r in data if r["top"] == cat}), 2)
]
rows = [r for r in data if r["video_id"] in ids]
assert len(rows) == 24


def load(r):
    f = index.getinfo(r["video"])
    pos = f.header_offset + size - len(tail)
    raw = chunk(pos, min(f.compress_size + 1024, size - pos))
    assert raw[:4] == b"PK\x03\x04"
    offset = 30 + sum(struct.unpack("<HH", raw[26:30]))
    b = raw[offset : offset + f.compress_size]
    if f.compress_type == 8:
        b = zlib.decompress(b, -15)
    assert zlib.crc32(b) == f.CRC
    name = r["label"] + str(ids.index(r["video_id"])) + ".mp4"
    (cache / name).write_bytes(b)
    return dict(
        name=name,
        repo=repo,
        revision=j["sha"],
        path=r["video"],
        category=r["top"],
        label=r["label"],
        sha=hashlib.sha256(b).hexdigest(),
    )


with cf.ThreadPoolExecutor(5) as pool:
    Path("pairs.json").write_text(json.dumps(list(pool.map(load, rows)), indent=2))
