"""Reproduce the local evaluation without uploading samples or using paid inference."""
import argparse
import json
import os
import time
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--env', type=Path)
    parser.add_argument('--output', type=Path, default=Path('results.json'))
    parser.add_argument('--cache', type=Path, required=True)
    args = parser.parse_args()
    if args.env:
        from dotenv import load_dotenv
        load_dotenv(args.env)
    os.environ['HF_HOME'] = str(args.cache.resolve())
    os.environ['HF_HUB_DISABLE_XET'] = '1'
    from huggingface_hub import hf_hub_download
    from reviewed_model import AIImageDetector
    import torch
    torch.set_num_threads(4)
    model_id = 'Bombek1/ai-image-detector-siglip-dinov2'
    revision = '6455cf791436ee914c9556ab71578cce9761fef7'
    checkpoint = hf_hub_download(model_id, 'pytorch_model.pt', revision=revision)
    start = time.perf_counter()
    detector = AIImageDetector(checkpoint, device='cpu')
    report = {'model': model_id, 'revision': revision, 'device': 'cpu',
              'dtype': 'float32', 'load_seconds': time.perf_counter() - start,
              'results': []}
    for sample in json.loads(args.manifest.read_text()):
        start = time.perf_counter()
        result = detector.predict(sample['path'])
        row = {**sample, **result, 'seconds': time.perf_counter() - start}
        report['results'].append(row)
        args.output.write_text(json.dumps(report, indent=2))
        print(sample['sample'], round(result['probability'], 4), flush=True)


if __name__ == '__main__':
    main()
