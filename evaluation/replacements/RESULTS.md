# Image replacement comparison — results

Date: 2026-11-29. **No candidate qualified for integration.** No production code, model configuration, UI, or deployment was changed.

## Comparable results

All three rows use the same 800-image GenImage-derived regression set: 400 real images and 400 generated images across eight generators. The fixed classification boundary is 0.5. These are sample results, not general product accuracy.

| Model | Real incorrectly flagged /400 | Generated detected /400 | Accuracy | Real flagged at >=85% |
|---|---:|---:|---:|---:|
| Existing face-oriented ViT | 363 (90.75%) | 376 (94%) | 51.625% | 1 |
| ateeqq | 82 (20.50%) | 166 (41.50%) | 60.50% | 80 |
| organika | 128 (32.00%) | 191 (47.75%) | 57.88% | 99 |

The existing detector has 798/800 scores in the 15–85% band; its single high-score false positive does not make it a useful alternative. Ateeqq and Organika make many high-score mistakes, so a confidence label alone would be misleading.

## Decision

Before inspecting the candidate results, PLAN.md set a screening requirement of no more than 5% observed false positives on real images and at least 70% generated-image recall. Both candidates fail both requirements. The gate is a practical screening rule, not a certified safety guarantee.

The 400 newly reserved examples (200 real, 25 from each generator) are disjoint by row ID and SHA-256 from the regression data. Neither candidate was run on them. They remain unconsumed for a future finalist; evaluating failed candidates on the final test would add cost without changing this decision. Candidate-specific robustness and browser-export work were likewise not pursued after the initial failure.

## What was actually executed

- Downloaded two pinned safetensors checkpoints and ran all 800 examples through each using standard Transformers on local CPU: 1,600 new model predictions. No remote inference or paid resource.
- Verified model label mappings before scoring: Ateeqq ai=0/hum=1; Organika artificial=0/human=1. Scores were finite and in range.
- Reserved and hash-checked another 400 public benchmark examples.
- Checked representation dimensions on all 800 regression files: all match source dimensions. Source/download MD5 differ, so byte-identical originals are not claimed.
- Recorded raw per-image scores, per-generator metrics, pinned revisions, parameters and process peak memory in JSON.

## Runtime and zero-cost feasibility

- ateeqq: 92,885,762 parameters; observed process peak RSS 0.97 GiB; median batched CPU throughput 0.037 seconds/image. This is local batch throughput, not single-request hosted/browser latency.
- organika: 86,745,274 parameters; observed process peak RSS 1.12 GiB; median batched CPU throughput 0.037 seconds/image. This is local batch throughput, not single-request hosted/browser latency.

[Hugging Face pricing](https://huggingface.co/docs/inference-providers/pricing) currently gives free accounts no included Inference Provider credits. [Spaces documentation](https://huggingface.co/docs/hub/spaces-overview#hardware-resources) says creating a compute Space requires a paid plan even though CPU Basic has no hourly charge. Possessing a token does not establish free hosting. No hosting action was taken.

## Interpretation and next action

This comparison supports rejecting these two replacements for the broad image-upload feature. It does not prove every detector is inadequate. The prior face-trained detector was also applied outside its documented face domain. Generated-image classification, face manipulation and factual claim verification must remain separate tasks.

Do not enable an arbitrary replacement or lower thresholds just to produce more answers. A substantive next development path would require a research-backed detector with documented cross-generator validation, independently sourced original-image validation data, and then the untouched final check. If that requires training or a larger paid runtime, discuss the tradeoff before proceeding. Until then, retain image storage/preview and claim evidence verification, with authenticity screening explicitly unavailable.

Face manipulation remains unvalidated. The official [FaceForensics++](https://github.com/ondyari/FaceForensics) access process requires a request and agreement; no access request or terms acceptance was performed on the user’s behalf. Synthetic-image accuracy cannot stand in for this test.

## Limits and reproduction

The GenImage-derived dataset is a third-party subset delivered through the HF viewer. It is not the full official test set; cluster sampling, possible re-encoding, older generators, and unknown model-training overlap limit generalization. No model was trained or threshold fitted here. See README.md for candidate licenses, sources, exclusions and exact commands; PLAN.md preserves the pre-result protocol. comparison-metrics.json contains confusion matrices and nominal Wilson intervals. Publisher accuracy claims were not used as validation.
