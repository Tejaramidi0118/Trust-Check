from pathlib import Path
import statistics as st
import json
from collections import Counter
from hashlib import sha256


def manifest(group):
    return json.loads(Path(group + ".json").read_text())


def counts(pred):
    return Counter((r["label"], r["flag"]) for r in pred)


def show(method, rows):
    c = counts(rows)
    print(
        f"| {method} | {c['fake',True]}/{sum(r['label']=='fake' for r in rows)} | {c['real',True]}/{sum(r['label']=='real' for r in rows)} |"
    )


def aggregate(x):
    return max(st.median(x[i : i + 4]) for i in range(0, 16, 4))


seen = set()
digests = set()
for group, n in [("pairs", 12), ("fresh", 24), ("train", 60), ("final", 40)]:
    data = manifest(group)
    ids = Counter(Path(r["path"]).stem for r in data)
    assert len(ids) == n and set(ids.values()) == {2} and seen.isdisjoint(ids)
    seen.update(ids)
    for r in data:
        assert r["sha"] not in digests
        digests.add(r["sha"])
        assert sha256((Path("cache") / r["name"]).read_bytes()).hexdigest() == r["sha"]
scores = list(map(json.loads, Path("mixed.jsonl").read_text().splitlines()))
assert len(scores) == 72
print("# Mixed video check\n")
for group in ["pairs", "fresh", "final"]:
    print(
        "## "
        + dict(
            pairs="Earlier diagnostic videos",
            fresh="New matched pairs",
            final="Additional holdout for spectral changes",
        )[group]
        + "\n"
    )
    print(
        "| Method | AI continuations detected | Real clips falsely flagged |\n|---|---:|---:|"
    )
    inputs = {r["name"]: r for r in manifest(group)}
    if group != "final":
        subset = [r for r in scores if r["group"] == group]
        assert {r["name"] for r in subset} == set(inputs)
        assert all(
            len(r["scores"]) == 16 and r["sha"] == inputs[r["name"]]["sha"]
            for r in subset
        )
        for title, method in [
            ("Whole median", st.median),
            ("Highest quarter median", aggregate),
        ]:
            show(title, [dict(r, flag=method(r["scores"]) > 2.0797) for r in subset])
    if group != "pairs":
        for name in (["change", "spectral"] if group == "fresh" else ["spectral"]):
            subset = [r for r in manifest(name) if r["group"] == group]
            assert {r["name"] for r in subset} == set(inputs)
            show(name.title(), [dict(r, flag=r["score"] > 0.5) for r in subset])
    print()
print("## Other real footage\n")
for method in ["change", "spectral"]:
    sub = [r for r in manifest(method) if r["group"] == "clips"]
    assert len(sub) == 40
    print(
        f"- {method.title()} false flags on MSVD: {sum(r['score']>.5 for r in sub)}/40"
    )
