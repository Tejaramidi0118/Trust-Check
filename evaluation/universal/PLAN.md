# UniversalFakeDetect evaluation protocol — 2026-11-29

Use the official CVPR 2023 repository at commit 030495aea3300a8b54c0ec37ec7fe1dd7e63c619, official linear checkpoint, and SHA-256 verified OpenAI CLIP ViT-L/14 weights. This is a third replacement candidate, evaluated after the two failed standard classifiers; it is not a claim of exhaustive model selection.

Keep the previous 800-image set as regression/selection data. Fixed sigmoid threshold 0.5; require <=5% observed real false positives and >=70% fake recall. Do not use upstream's optional test-set best-threshold search. No training or calibration on this set.

Only if it passes, evaluate the already-frozen, unused 400-example holdout once and require the same screening gate. Then run paired JPEG quality40, 128px thumbnail, and screenshot-style white-canvas transformations on a seeded balanced 100-example subset. These variants are not independent images; report per-variant false positives, recall and abstentions. No production integration until those checks support the intended scope and runtime is feasible.

Adaptations: CPU inference, four-image batches, our existing manifests and result persistence; official visual network and linear-head weights unchanged. Reimplement torchvision CenterCrop/ToTensor/Normalize using PIL/NumPy/Torch to avoid introducing torchvision dependency. Preserve center-crop-only preprocessing and unnormalized projected features, which differ from default CLIP similarity pipelines. The text tower is not needed for classification and is not instantiated in our visual-only network. All visual state keys load strictly. Include original license and pinned source hash.

Same dataset limits apply: third-party GenImage subset, viewer representation, cluster sampling and unknown publisher-training overlap. These are synthetic-image checks, not face manipulation or video validation. A failure ends this candidate's evaluation; keep held-out data untouched and avoid unnecessary export or hosting work.
