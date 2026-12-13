from pathlib import Path
import concurrent.futures as cf, requests, hashlib, random, json, urllib.parse, sys

cache = Path("cache")


def get(row):
    p = cache / row["name"]
    for attempt in range(3):
        try:
            if p.exists() and hashlib.sha256(p.read_bytes()).hexdigest() == row["sha"]:
                return True
            url = (
                "https://huggingface.co/"
                + row["repo"]
                + "/resolve/"
                + (row["revision"] if attempt == 0 else "main")
                + "/"
                + urllib.parse.quote(row["path"])
            )
            with requests.get(url, stream=True, timeout=90) as r:
                r.raise_for_status()
                h = hashlib.sha256()
                with p.with_suffix(".part").open("wb") as out:
                    for b in r.iter_content(1024 * 256):
                        h.update(b)
                        out.write(b)
                assert h.hexdigest() == row["sha"]
                p.with_suffix(".part").replace(p)
                return True
        except Exception as e:
            print(
                row["name"],
                attempt,
                type(e).__name__,
                getattr(getattr(e, "response", None), "status_code", None),
                flush=True,
            )
    return False


def record(repo, j, f, name):
    return dict(
        repo=repo,
        revision=j["sha"],
        path=f["rfilename"],
        name=name,
        sha=f["lfs"]["sha256"],
        size=f["size"],
    )


if __name__ == "__main__":
    if len(sys.argv) > 1:
        repo, path, name = sys.argv[1:]
        j = requests.get(
            "https://huggingface.co/api/models/" + repo + "?blobs=true"
        ).json()
        row = record(
            repo, j, next(f for f in j["siblings"] if f["rfilename"] == path), name
        )
        Path(name + ".json").write_text(json.dumps(row, indent=2))
        print(name, get(row))
    else:
        repo = "datasets/OmerXYZ/comgenvid"
        j = requests.get("https://huggingface.co/api/" + repo + "?blobs=true").json()
        rng = random.Random(12132026)
        rows = []
        for g, count in [("MSVD", 40), ("Sora", 20), ("VEO3", 20)]:
            files = [
                f
                for f in j["siblings"]
                if "/" + g + "/" in f["rfilename"] and f["size"] <= 2500000
            ]
            rng.shuffle(files)
            ids = set()
            for f in files:
                key = (
                    f["rfilename"].split("/")[-1][:11]
                    if g == "MSVD"
                    else f["rfilename"]
                )
                if key in ids:
                    continue
                rows.append(record(repo, j, f, g + str(len(ids)) + ".mp4"))
                ids.add(key)
                if len(ids) == count:
                    break
        rng.shuffle(rows)
        Path("clips.json").write_text(json.dumps(rows, indent=2))
        print(len(rows), sum(r["size"] for r in rows), flush=True)
        with cf.ThreadPoolExecutor(7) as pool:
            print("clips ok", sum(pool.map(get, rows)))
