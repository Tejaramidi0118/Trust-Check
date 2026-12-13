from cpu import video, rss
from pathlib import Path
import time, sys, json

if sys.argv[1] == "video":
    video("original")
else:
    sys.path.insert(0, "../../backend")
    import frontier, torch

    t = time.perf_counter()
    frontier.load_model()
    torch.set_num_threads(2)
    print("load", time.perf_counter() - t, rss(), flush=True)
    rows = list(map(json.loads, open("image.jsonl")))
    with open("torch.jsonl", "w") as output:
        for r in [r for r in rows if r["group"] == "forenroute" and not r["view"]][:20]:
            b = (Path("../readiness/data/forenroute") / r["sha"]).read_bytes()
            start_at = time.perf_counter()
            z = frontier.classify(b)
            print(
                json.dumps(
                    dict(
                        seconds=time.perf_counter() - start_at,
                        rss=rss(),
                        correct=z["label"] == r["ref"],
                    )
                ),
                file=output,
                flush=True,
            )
