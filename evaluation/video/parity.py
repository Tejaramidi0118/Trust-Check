from bench import *
import torch, transformers
from transformers import (
    VideoMAEForVideoClassification,
    VideoMAEConfig,
    VideoMAEImageProcessor,
)
from safetensors.torch import load_file

assert transformers.__version__ == "4.53.3"
torch.set_num_threads(3)
m = VideoMAEForVideoClassification(
    VideoMAEConfig.from_json_file(str(C / "mae-config.json"))
)
m.load_state_dict(load_file(str(C / "mae.safetensors")))
m.eval()
proc = VideoMAEImageProcessor.from_dict(
    json.loads((C / "mae-preprocessor_config.json").read_text())
)
base = {r["name"]: r["score"] for r in map(json.loads, open("mae.jsonl"))}
done = (
    {json.loads(r)["name"] for r in Path("parity.jsonl").read_text().splitlines()}
    if Path("parity.jsonl").exists()
    else set()
)
with torch.inference_mode(), open("parity.jsonl", "a") as f:
    for p, g, s in cases():
        if p.name not in base or p.name in done:
            continue
        score = (
            m(**proc(frames(p, 16), return_tensors="pt"))
            .logits.softmax(-1)[0, 0]
            .item()
        )
        print(
            json.dumps(
                dict(
                    name=p.name,
                    reference=score,
                    delta=abs(score - base[p.name]),
                    agree=(score > 0.5) == (base[p.name] > 0.5),
                )
            ),
            file=f,
            flush=True,
        )
