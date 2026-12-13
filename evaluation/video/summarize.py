import json, statistics as st, collections
from pathlib import Path


def rows(name):
    return [json.loads(x) for x in Path(name + ".jsonl").read_text().splitlines()]


def ci(h, n):
    z = 1.96
    p = h / n
    t = z * z / n
    d = z * (p * (1 - p) / n + t / (4 * n)) ** 0.5
    return "–".join(f"{100*(p+t/2+s*d)/(1+t):.1f}%" for s in (-1, 1))


def report():
    print("# Local video pilot results\n")
    reference = None
    for name in ("frontier", "mae", "gpt", "gpt-balanced"):
        data = rows("gpu" if name.startswith("gpt") else name)
        keys = {(r["name"], r["sha"]) for r in data}
        assert len(keys) == len(data) == 130
        if reference is not None:
            assert reference == keys
        reference = keys
        if name == "gpt-balanced":
            for r in data:
                r["label"] = "AI" if r["score"] > -0.0452 else "real"
        print(
            "## "
            + {
                "frontier": "Frontier image baseline",
                "mae": "VideoMAE",
                "gpt": "GPTTrace v8 served",
                "gpt-balanced": "GPTTrace v8 balanced",
            }[name]
            + "\n"
        )
        print("| Set | Source | AI flag | Negative | Uncertain | Total |")
        print("|---|---|---:|---:|---:|---:|")
        for split, group in dict.fromkeys((r["split"], r["group"]) for r in data):
            c = collections.Counter(
                r["label"] for r in data if (r["split"], r["group"]) == (split, group)
            )
            print(
                f"| {split} | {group} | {c['AI']} | {c['real']} | {c['uncertain']} | {sum(c.values())} |"
            )
        print()
        for split in ["original", "compressed", "paired"]:
            real = [
                r
                for r in data
                if r["split"] == split and r["group"] in ("MSVD", "Golden")
            ]
            gen = [
                r
                for r in data
                if r["split"] == split and r["group"] not in ("MSVD", "Golden")
            ]
            auc = st.mean(
                (a["score"] > b["score"]) + 0.5 * (a["score"] == b["score"])
                for a in gen
                for b in real
            )
            print(f"- {split} AUC {auc:.3f}")
            if split == "original":
                for desc, items in [("False flags", real), ("AI detection", gen)]:
                    h = sum(r["label"] == "AI" for r in items)
                    print(
                        f"- {desc} {h}/{len(items)} (95% Wilson interval {ci(h,len(items))})"
                    )
        print(
            f"- Median local wall time {st.median(r['seconds'] for r in data):.2f} s per clip including decoding, excluding initialization. Peak process RSS {max(r['rss'] for r in data)/2**20:.0f} MiB on macOS.\n"
        )


if __name__ == "__main__":
    report()
