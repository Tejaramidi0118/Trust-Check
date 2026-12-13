# Community Forensics evaluation — frozen before results, 2026-11-29

Candidate identified through primary-source web research: OwensLab/commfor-model-224, official CVPR 2025 Community Forensics ViT-S/16, 21.7M parameters. Model revision 26afc31e6b40c312c3fd42c05a758be62446215b; code commit ee5b71d43db0f3779e1edd64ee927b13f2dd6ad4.

Same acceptance gate as previous candidates: on the 800-image regression set, <=5% observed real false positives and >=70% generated-image recall at sigmoid 0.5. No tuning, training or best-threshold search. Only after passing, open the frozen disjoint 400-image final set once and apply the same gate. If that passes, run paired JPEG40, thumbnail128 and screenshot-style rendering on 100 balanced final-set examples. All three transformations must also meet the observed false-positive/recall gate before any integration decision; transformations are not new independent samples. Report sampling and training-overlap limitations regardless of outcome.

Use the official pinned timm 1.0.15, torch 2.7.1, torchvision 0.22.1 architecture/preprocessing in an isolated Python 3.11 environment. On CPU, instantiate without redundant ImageNet weights, strictly load all fine-tuned safetensors keys, resize shorter edge to 256, center crop 224, normalize using ImageNet mean/std, apply sigmoid to one output. Labels: real=0, fake=1. No random inference transforms or parameter changes. Do not execute repository training/augmentation scripts.

This candidate is selected for broad generator training and smaller runtime, not published accuracy alone. A passing sampled benchmark still does not validate face swaps, video, new generators, browser inference or hosted latency. No API inference credits or paid hosting may be used. Do not modify the production detector unless validation and runtime justify it.

## Second official resolution — declared after 224 regression, before 384 results

The 224 checkpoint produced 1% real false positives and 68.25% generated recall, narrowly failing the fixed 70% recall gate. Evaluate the authors' documented 384-input checkpoint as another candidate using the same regression data. Keep all thresholds/gates unchanged. Use official Resize(440)/CenterCrop(384) and matching timm ViT-S/16 at 384. Preserve 224 artifacts. The final set is still untouched; only open it if this resolution passes. This is additional candidate selection, not a threshold change or final-set reuse.
