from local import root, paths
import engine as e
import json, time

e.torch.set_num_threads(4)
device = "mps" if e.torch.backends.mps.is_available() else "cpu"
print(device, flush=True)
m = e.Detector(device, paths)
rows = [
    json.loads(l)
    for l in (root.parent / "hosting/image.jsonl").read_text().splitlines()
]
folder = json.loads(
    (root.parent / "reliability/frontier3/folder-scores.json").read_text()
)["results"]
items = [
    (
        root.parents[2] / "1.Image Testing" / r["key"],
        r["labels"][0],
        r["fake"],
        "folder",
    )
    for r in folder
]
for group in ["forenroute", "ai2k", "web"]:
    for fake in [0, 1]:
        sub = [
            r
            for r in rows
            if r["group"] == group and r["fake"] == fake and not r["view"]
        ]
        for r in sub[:8]:
            items.append(
                (
                    root.parent
                    / "readiness/data"
                    / ("web-sample" if group == "web" else group)
                    / r["sha"],
                    r["ref"],
                    fake,
                    group,
                )
            )
for p, label, fake, group in items:
    pred = m.image(e.image_input(p))
    print(json.dumps(dict(group=group, fake=fake, ref=label, **pred)), flush=True)
for name in [
    "realvideo",
    "fakeasteriod",
    "MSVD0",
    "Sora0",
    "VEO30",
    "low-VEO30",
    "real10",
    "fake10",
]:
    p = (
        root.parents[2] / "2.Video Testing"
        if name in ("realvideo", "fakeasteriod")
        else root.parent / "video/cache"
    ) / (name + ".mp4")
    t = time.monotonic()
    pred = m.video(e.video_input(p))
    print(
        json.dumps(dict(clip=name, seconds=round(time.monotonic() - t, 2), **pred)),
        flush=True,
    )
