"""Real Gradio upload round trips on loopback only."""

import json
from local import paths, root
from engine import Detector, torch
from ui import build
from gradio_client import Client, handle_file
import tempfile
from pathlib import Path

torch.set_num_threads(4)
m = Detector("mps" if torch.backends.mps.is_available() else "cpu", paths)
app = build(m.image, m.video)
try:
    _, url, _ = app.launch(
        server_name="127.0.0.1",
        share=False,
        prevent_thread_lock=True,
        max_file_size="50mb",
        quiet=True,
    )
    assert url.startswith("http://127.0.0.1:")
    client = Client(url, verbose=False)
    for row in json.loads(
        (root.parent / "reliability/frontier3/folder-scores.json").read_text()
    )["results"]:
        path = root.parents[2] / "1.Image Testing" / row["key"]
        answer = client.predict(handle_file(str(path)), api_name="/screen_image")
        assert answer["label"] == row["labels"][0], answer
        print("image", answer["label"], flush=True)
    for name, n in [("realvideo", 0), ("fakeasteriod", 16)]:
        path = root.parents[2] / "2.Video Testing" / (name + ".mp4")
        answer = client.predict(handle_file(str(path)), api_name="/screen_video")
        assert answer["flagged"] == n and answer["sampled"] == 16, answer
        print("video", answer["label"], flush=True)
    with tempfile.TemporaryDirectory() as folder:
        for kind, ext in [("image", "png"), ("video", "mp4")]:
            p = Path(folder) / ("broken." + ext)
            p.write_bytes(b"not media")
            try:
                client.predict(handle_file(str(p)), api_name="/screen_" + kind)
            except Exception as exc:
                assert "readable" in str(exc), str(exc)
                print("correctly rejected", kind, flush=True)
            else:
                raise AssertionError("Invalid input accepted")
finally:
    app.close()
