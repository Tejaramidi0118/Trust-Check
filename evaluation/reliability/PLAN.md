# Reliability work — 2026-11-29

No production detector changes until validation passes. No paid hosting or inference.

## Image experiment fixed before training

Use the already-consumed 800-image regression set as training and the consumed 400-image set as development validation. Neither is a final test now. Reserve 400 additional rows (200 real, 25 per generator), excluding previous row IDs and image hashes, before training. These are additional samples of the same third-party viewer domain, not independent real-world validation.

Freeze the Community Forensics 384 backbone; adapt only its linear classifier on original, JPEG quality-40, resize-128 and screenshot-style training views. This bounded CPU experiment asks whether representation reuse can recover transformation robustness without full fine-tuning costs. Train 40 epochs, AdamW lr .001, weight decay .01, balanced data, seed 20261201; fixed score threshold .5. No hyperparameter search.

Require <=5% real false positives and >=70% generated recall on EACH original and transformed development set. Only then open the fresh final set, using the same gates. No threshold changes after seeing results. No final-set reuse for tuning. Save weights locally under ignored model-cache.

## Other work

- Claims: recover readable later sources, bounded validated redirects, structured article text, stop repeated provider calls after quota/auth errors within a request. Regression-test grounding, conflicting evidence, unavailable sources and citations.
- Audio/video: check authorized access to the real-world Deepfake-Eval-2024 benchmark. Its image/video/audio labels are separate; do not transfer labels between modalities. No arbitrary mirrors or invented ground truth.
- Keep all model scores experimental/inconclusive. No low-score-to-real shortcut. General video and audio deployment remain gated on appropriate held-out data and measured coverage.
