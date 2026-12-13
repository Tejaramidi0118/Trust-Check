import json
from collections import Counter
from local import root
from engine import summarize, checkpoint
from tempfile import NamedTemporaryFile

with NamedTemporaryFile() as f:
    for model in ["image", "video"]:
        try:
            checkpoint(model, f.name)
        except RuntimeError:
            continue
        raise AssertionError("Checkpoint mismatch accepted")

for values in [[], [float("nan")] * 16, [float("inf")] * 16, [0] * 15]:
    try:
        summarize(values)
    except ValueError:
        continue
    raise AssertionError("Invalid output accepted")

rows = [
    json.loads(r) for r in (root.parent / "video/mixed.jsonl").read_text().splitlines()
]
for label, counts in [("real", [1, 6, 17]), ("fake", [5, 7, 12])]:
    outcomes = Counter(
        summarize(r["scores"])["label"]
        for r in rows
        if r["group"] == "fresh" and r["label"] == label
    )
    assert [
        outcomes[k]
        for k in [
            "Strong AI-generation signals",
            "Inconclusive",
            "No strong AI-generation signals",
        ]
    ] == counts
    print(label, outcomes)
