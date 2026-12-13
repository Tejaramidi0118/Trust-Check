# Research-backed image detector evaluation

Candidate: [UniversalFakeDetect](https://github.com/WisconsinAIVision/UniversalFakeDetect), official implementation of [Towards Universal Fake Image Detectors that Generalize Across Generative Models, CVPR 2023](https://arxiv.org/abs/2302.10174), by Utkarsh Ojha, Yuheng Li and Yong Jae Lee.

This research tests a classifier on frozen pretrained vision-language features for cross-generator detection. That addresses the observed domain-generalization gap more directly than selecting another model by its advertised accuracy. The paper is evidence for evaluating the approach, not proof of accuracy in TrustCheck.

## Reproduce from project root

```sh
backend/.venv/bin/python evaluation/universal/download.py
backend/.venv/bin/python evaluation/universal/evaluate.py
```

Downloads require internet access. Evaluation runs locally, using the existing backend environment. No media upload, paid inference, deployment, training, or application configuration change is involved. The roughly 890 MiB backbone is cached under gitignored `evaluation/readiness/model-cache/universal`.

`provenance.json` records the pinned research commit, individual source/head hashes and official OpenAI backbone URL/checksum. `vendor/clip_model.py` is the reviewed, unmodified research network definition; license files are retained. The official TorchScript backbone is loaded only after the download script verifies its published SHA-256. Its visual weights are loaded strictly into the official visual network, and unused text weights are discarded. The classifier checkpoint uses `torch.load(weights_only=True)`.

Our harness changes device to CPU, batches four images, reads existing manifests and saves per-image results. It preserves the official center-crop-only preprocessing, CLIP normalization, unnormalized projected features, linear classifier and sigmoid. A lightweight PIL/NumPy implementation avoids an extra torchvision installation. Geometry/normalization checks passed on 224x224, 225x227, 128x128, 223x225 and 640x480 white fixtures, including small-image zero padding.

`PLAN.md` specifies the acceptance gate before results: <=5% observed real false positives and >=70% generated-image recall, at a fixed 0.5 threshold. The upstream optional best-threshold search is intentionally unused. The runner opens the reserved 400-image test set only after the 800-image regression gate passes. Subsequent transformed views are paired tests, not new independent examples.

Dataset limitations from the prior evaluation remain: third-party GenImage-derived split, cluster sampling, viewer-encoded bytes, unknown overlap with publisher training, and no modern face-manipulation/video validation. Local CPU throughput is not hosted or browser latency. A pass here would still require appropriate independent-domain and deployment checks.
