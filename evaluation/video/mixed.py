from accelerated import load
from bench import digest, frames, C, Path, json, np, time

infer = load()
done = set()
out = Path("mixed.jsonl")
if out.exists():
    done = {json.loads(r)["name"] for r in out.read_text().splitlines()}
for group in ["pairs", "fresh"]:
    for r in json.loads(Path(group + ".json").read_text()):
        p = C / r["name"]
        if p.name in done:
            continue
        assert digest(p) == r["sha"]
        t = time.monotonic()
        import cv2

        arr = []
        for a in frames(p, 16):
            h, w = a.shape[:2]
            k = 448 / min(w, h)
            x = cv2.resize(
                a, (round(w * k), round(h * k)), interpolation=cv2.INTER_LINEAR
            )
            y, z = (x.shape[0] - 448) // 2, (x.shape[1] - 448) // 2
            arr.append(x[y : y + 448, z : z + 448])
        a = (
            np.ascontiguousarray(np.stack(arr).transpose(0, 3, 1, 2), dtype="float32")
            / 127.5
            - 1
        )
        scores = np.concatenate([infer(a[i : i + 4]) for i in range(0, 16, 4)])
        assert np.isfinite(scores).all()
        with out.open("a") as f:
            print(
                json.dumps(
                    dict(
                        name=p.name,
                        group=group,
                        label=r["label"],
                        sha=r["sha"],
                        scores=scores.tolist(),
                        seconds=time.monotonic() - t,
                    )
                ),
                file=f,
            )
