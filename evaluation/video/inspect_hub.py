import requests, concurrent.futures as cf, sys


def inspect(name):
    try:
        k = "datasets" if name.startswith("d:") else "models"
        name = name.split(":")[-1]
        r = requests.get(
            "https://huggingface.co/api/" + k + "/" + name + "?blobs=true", timeout=15
        )
        j = r.json()
        files = j["siblings"]
        print(
            name,
            j["sha"][:8],
            len(files),
            [(f["rfilename"], round(f.get("size", 0) / 1e6, 2)) for f in files[:8]],
            flush=True,
        )
    except Exception as e:
        print(name, str(e)[:70])


with cf.ThreadPoolExecutor(8) as pool:
    list(pool.map(inspect, sys.argv[1:]))
