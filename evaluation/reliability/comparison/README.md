# Paired image comparison

This evaluation runs offline after downloading the public weights and sample data. It does not change the app, enable predictions, expose API keys or upload personal files.

## Reproduction

From the TrustCheck application root, run the following with the same environments used in the previous reliability tests. The first three commands use the backend Python environment with requests and Pillow. The last three use the isolated community environment with torch 2.7.1, torchvision 0.22.1, timm 1.0.15 and safetensors. Use a clean copy of this directory without prior model result JSON files for a new run. The benchmark resumes partial results by matching sample hashes and thresholds.

```sh
python evaluation/reliability/comparison/download.py
python evaluation/reliability/reserve_diverse.py --comparison
python evaluation/reliability/diverse/reserve_external.py --comparison
python evaluation/reliability/comparison/overlap.py
python evaluation/reliability/comparison/benchmark.py current frontier dda
python evaluation/reliability/comparison/report.py
```

The original Community Forensics backbone and local diverse-head.safetensors from the previous training run must be present. Model files and image bytes stay inside the ignored evaluation/readiness directory. The path to the local backbone is recorded in evaluation/community/provenance384.json. To reproduce elsewhere update local paths in earlier manifests as needed.

## Detectors

- Current is the local classifier trained on 920 images using Community Forensics 384, with its existing decision boundary in ../diverse/locked.json. This is the latest research candidate. Public screening remains disabled.
- [Frontier](https://huggingface.co/Thermostatic/community-forensics-frontier-detector-2026-08) uses the FP32 safetensors checkpoint, ImageNet normalization after short-edge 440 and a 384 center crop, and the published raw-logit threshold 1.359375. This run uses PyTorch float32, not a browser ONNX conversion.
- [Dual Data Alignment](https://huggingface.co/Junwei-Xi/Dual-Data-Alignment) uses the [reference inference recipe](https://github.com/roy-ch/Dual-Data-Alignment/tree/08d6b414a33826403b9096cfdb7758d5eae12dbb/Inference), a 336 center crop with no preceding resize and CLIP normalization. Small images get padding. A zero logit corresponds to a sigmoid score of 0.5, chosen as the standard binary cutoff. The local implementation uses timm ViT-L/14 with DINOv2 position interpolation. It merges rank-8 adapters with alpha 1, checks all 96 folded projections against the unfused calculation on a test vector and loads weights strictly. End-to-end numerical equivalence to the authors' runtime was not independently established.

## Samples and limits

[ForenRoute](https://huggingface.co/datasets/broken-ice/ForenRoute-Data) and [AI2K](https://huggingface.co/datasets/eddyfox8812/ai-vs-real-2k-images) are familiar data sources with newly selected test images. Neither collection is an unseen distribution for this project. Manifests record exact revisions and source identifiers. The selection retains the previous size limits. No exact matches were found against 2,204 earlier images. One generated ForenRoute example had distance 6 from an earlier example in a 256-bit difference hash. It is included in raw logs and excluded uniformly in the report using the earlier distance cutoff of 12. Similarity checks cannot exclude unknown pretraining overlap. Labels are supplied by the dataset maintainers. The folder labels rely on filenames alone.

Each original yields a decoded RGB image, JPEG quality 40, short edge resized to 256, and the same resize followed by JPEG quality 65. These are four observations per image. Cases with short edges below 256 may be upscaled. AI2K has different resolutions and content sources across classes. Results measure whole-image synthesis signals and do not validate face swaps. No model was trained, calibrated or tuned on these observations. Future model selection must use new data for confirmation.
