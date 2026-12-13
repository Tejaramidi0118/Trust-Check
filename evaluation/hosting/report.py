"""Summarize local benchmark records without loading weights or accessing the network."""

import json
from statistics import median
from pathlib import Path
from collections import Counter


def rows(name):
    return [json.loads(line) for line in Path(name + ".jsonl").read_text().splitlines()]


def stats(data, time, memory):
    return round(median(r[time] for r in data), 3), max(r[memory] for r in data)


for name in ("image", "image-half", "image-int8"):
    data = rows(name)
    assert len(data) == len({(r["sha"], r["view"]) for r in data}) == 684
    print(name, stats(data, "seconds", "rss"))
    for tag, n in [("original", 260), ("jpeg", 260), ("web", 160), ("folder", 4)]:
        subset = [
            r
            for r in data
            if (
                r["group"]
                if r["group"] in ("web", "folder")
                else "jpeg" if r["view"] else "original"
            )
            == tag
        ]
        assert len(subset) == n
        counts = Counter((r["fake"], r["label"]) for r in subset)
        print(
            tag,
            [
                [
                    counts[i, label]
                    for label in ("Likely AI", "Likely real", "Inconclusive")
                ]
                for i in (1, 0)
            ],
            "changed",
            sum(r["label"] != r["ref"] for r in subset),
        )
    for f in sorted(Path().glob(name + "-w*jsonl")):
        meta, *samples = rows(f.stem)
        assert len(samples) == 36
        print(
            f.stem,
            round(meta["load"]),
            round(median(r["ms"] for r in samples), 1),
            sum(r["ref"] != r["label"] for r in samples),
        )
print(
    "app",
    stats(rows("app-memory"), "cpu", "peak"),
    "torch",
    stats(rows("torch"), "seconds", "rss"),
)
for kind in ("original", "int8", "weight"):
    name = "video-" + kind
    data = rows(name)
    assert len(data) == (16 if kind == "int8" else 2)
    print(
        name,
        stats(data, "seconds", "rss"),
        stats(data[:2], "seconds", "rss"),
        sum((r["reference"] > 2.0797) != (r["actual"] > 2.0797) for r in data),
    )
    meta, probe, *samples = rows(name + "-webgpu")
    print(
        round(meta["load"]),
        probe,
        [
            (r["id"], round(r["ms"]), sum(x > 2.0797 for x in r["scores"]))
            for r in samples
            if "scores" in r
        ],
    )
for n in ("network", "network-repeat", "repeat"):
    print(n, [round(r["load"]) for r in rows(n) if "load" in r])
