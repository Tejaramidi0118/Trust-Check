"""Check coverage, provenance, CPU and Apple GPU parity and paired degradation."""

from summarize import rows, st
from bench import cases, digest
from pathlib import Path

expected = {p.name: (digest(p), g, s) for p, g, s in cases()}
assert len(expected) == 130 and len({v[0] for v in expected.values()}) == 130
for name in ("frontier", "mae", "gpu"):
    data = rows(name)
    assert (
        len(data) == 130
        and {r["name"]: (r["sha"], r["group"], r["split"]) for r in data} == expected
    )
for ref, model in [("parity", "mae"), ("gpt", "gpu")]:
    data = rows(ref)
    assert len(data) == 130 if ref == "parity" else len(data) >= 6
    b = {r["name"]: r for r in rows(model)}
    diffs = []
    for r in data:
        score = r.get("reference", r.get("score"))
        other = b[r["name"]]["score"]
        for threshold in ([0.5] if ref == "parity" else [2.0797, -0.0452]):
            assert (score > threshold) == (other > threshold)
        diffs.append(abs(other - score))
    assert max(diffs) < 0.01
    print(
        f"{model} vs {ref}: {len(data)} decisions matched, maximum score difference {max(diffs):.7f}"
    )
print("All three runs cover the same 130 unique input files.")
