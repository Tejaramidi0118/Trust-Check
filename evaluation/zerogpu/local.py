import sys
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root / "space"))
paths = {
    "image": root.parent / "readiness/model-cache/trial-model.safetensors",
    "video": root.parent / "video/cache/frames.onnx",
}
