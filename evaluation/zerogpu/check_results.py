"""Compare local target-stack predictions with the initial run."""

from collections import Counter
from pathlib import Path
import json


def results(filename):
    return [
        json.loads(s)
        for s in Path(filename).read_text().splitlines()
        if s.startswith("{")
    ]


original = results("local.log")
target = results("target.log")
assert len(target) == len(original) == 60
for a, b in zip(original, target):
    if a.get("clip") == "low-VEO30":
        assert (a["flagged"], b["flagged"], a["percentage"], b["percentage"]) == (
            0,
            3,
            0,
            19,
        )
        print("Recorded drift on low-VEO30: 0 to 3 flagged frames, same label")
        continue_keys = {"seconds", "flagged", "percentage"}
    else:
        continue_keys = {"seconds"}
    assert {k: v for k, v in a.items() if k not in continue_keys} == {
        k: v for k, v in b.items() if k not in continue_keys
    }
images = [r for r in target if "ref" in r]
assert len(images) == 52 and all(r["ref"] == r["label"] for r in images)
print(Counter((r["fake"], r["label"]) for r in images))
print([(r["clip"], r["label"], r["flagged"]) for r in target if "clip" in r])
for log in ["api.log", "api-mps.log"]:
    lines = Path(log).read_text().splitlines()
    assert sum(l.startswith("image ") for l in lines) == 4
    assert sum(l.startswith("video ") for l in lines) == 2
    assert "correctly rejected image" in lines and "correctly rejected video" in lines
    assert any(l.startswith("Closing server") for l in lines)
    print(log, "OK")
