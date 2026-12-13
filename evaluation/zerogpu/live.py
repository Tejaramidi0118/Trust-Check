from pathlib import Path
from gradio_client import Client, handle_file
from huggingface_hub import HfApi
import os, hashlib, json, tempfile, time, shutil, sys

repo = "TejaRamidi/trustcheck-screening-pilot"
api = HfApi()
s = api.space_info(repo)
assert s.host == "https://tejaramidi-trustcheck-screening-pilot.hf.space"
assert (
    s.runtime.stage == "RUNNING" and s.runtime.hardware == "zero-a10g"
), s.runtime.stage
assert not api.whoami()["isPro"]
client = Client(
    repo,
    token=os.environ["HF_TOKEN"],
    verbose=False,
    analytics_enabled=False,
    download_files=False,
)
print(
    list(client.view_api(print_info=False, return_format="dict")["named_endpoints"]),
    flush=True,
)
out = Path("live.jsonl")
done = (
    {json.loads(l)["case"] for l in out.read_text().splitlines()}
    if out.exists()
    else set()
)


def screen(name, path, kind, fake, ref, count=None):
    if name in done:
        return
    start = time.monotonic()
    try:
        response = client.predict(handle_file(str(path)), api_name="/screen_" + kind)
    except Exception as e:
        print(name, type(e).__name__, str(e)[:350], flush=True)
        sys.exit(1)
    assert response["model"] == ("Frontier" if kind == "image" else "GPTTrace")
    if kind == "video":
        assert response["sampled"] == 16 and response["percentage"] == int(
            100 * response["flagged"] / 16 + 0.5
        )
    row = dict(
        case=name,
        kind=kind,
        synthetic=fake,
        ref=ref,
        result=response["label"],
        frames=response.get("flagged"),
        expected_frames=count,
        seconds=round(time.monotonic() - start, 2),
        commit=s.sha,
    )
    print(row, flush=True)
    with out.open("a") as f:
        print(json.dumps(row), file=f)


def image(group, fake, index):
    rows = json.load(open("../reliability/frontier3/" + group + "-scores.json"))[
        "results"
    ]
    r = [x for x in rows if x["fake"] == fake][index]
    p = Path("../readiness/data") / group / r["sha256"]
    assert hashlib.sha256(p.read_bytes()).hexdigest() == r["sha256"]
    with tempfile.TemporaryDirectory() as d:
        q = Path(d) / "sample.jpg"
        shutil.copyfile(p, q)
        screen(f"{group}-{fake}-{index}", q, "image", fake, r["labels"][0])


def video(name, fake):
    target = next(
        r
        for r in (json.loads(l) for l in open("target.log") if l.startswith("{"))
        if r.get("clip") == name
    )
    screen(
        name,
        Path("../video/cache") / (name + ".mp4"),
        "video",
        fake,
        target["label"],
        target["flagged"],
    )


for f in [0, 1]:
    image("forenroute", f, 0)
video("MSVD0", 0)
video("Sora0", 1)
for f in [0, 1]:
    image("forenroute", f, 1)
video("low-VEO30", 1)
video("fake10", 1)
for i in range(3):
    for f in [0, 1]:
        image("ai2k", f, i)
video("VEO30", 1)
video("real10", 0)
for kind, ext in [("image", "jpg"), ("video", "mp4")]:
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / ("broken." + ext)
        p.write_bytes(b"not media")
        try:
            client.predict(handle_file(str(p)), api_name="/screen_" + kind)
        except Exception as exc:
            print(kind, "rejection", str(exc)[:160], flush=True)
            assert "readable" in str(exc)
        else:
            raise AssertionError("Accepted invalid upload")
