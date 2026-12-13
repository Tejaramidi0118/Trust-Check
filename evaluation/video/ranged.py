from fetch import *
import time


def run(repo, path, name):
    j = requests.get("https://huggingface.co/api/models/" + repo + "?blobs=true").json()
    row = record(
        repo, j, next(f for f in j["siblings"] if f["rfilename"] == path), name
    )
    Path(name + ".json").write_text(json.dumps(row, indent=2))
    url = "https://huggingface.co/" + repo + "/resolve/" + j["sha"] + "/"
    if name.endswith("safetensors"):
        for f in ["config.json", "preprocessor_config.json"]:
            r = requests.get(url + f)
            r.raise_for_status()
            (cache / ("mae-" + f)).write_bytes(r.content)
    dest = cache / name
    if dest.exists() and hashlib.sha256(dest.read_bytes()).hexdigest() == row["sha"]:
        return
    step = 8 * 1024**2

    def download(i):
        p = cache / (name + "." + str(i))
        end = min(row["size"], i + step) - 1
        if p.exists() and p.stat().st_size == end - i + 1:
            return p
        for a in range(4):
            try:
                with requests.get(
                    url + path,
                    headers={"Range": f"bytes={i}-{end}"},
                    stream=True,
                    timeout=60,
                ) as r:
                    if r.status_code != 206 or not r.headers.get(
                        "Content-Range", ""
                    ).startswith(f"bytes {i}-{end}/"):
                        raise ValueError(str(r.status_code))
                    data = r.content
                    assert len(data) == end - i + 1
                    p.write_bytes(data)
                    return p
            except Exception as e:
                print(i, type(e).__name__, str(e)[:12], flush=True)
                time.sleep(1)
        raise RuntimeError(i)

    with cf.ThreadPoolExecutor(6) as pool:
        parts = list(pool.map(download, range(0, row["size"], step)))
    temp = cache / (name + ".build")
    with temp.open("wb") as out:
        for p in parts:
            out.write(p.read_bytes())
    with temp.open("rb") as src:
        assert hashlib.file_digest(src, "sha256").hexdigest() == row["sha"]
    temp.replace(dest)
    for p in parts:
        p.unlink()
    print("verified", name)


run(*sys.argv[1:])
