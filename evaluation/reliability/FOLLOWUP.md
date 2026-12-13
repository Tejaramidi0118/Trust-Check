# Follow-up work — 2026-11-29

## Separate calibration experiment

The fixed-threshold adaptation remains a failed experiment. CALIBRATION_PLAN.md defines a new, frozen-weight experiment using the consumed development set for threshold selection. The selected threshold is 0.92. Its development generated recall is 89%, 76.5%, 78.5%, 76.5% for original/JPEG/resize/screenshot views respectively; real false positives are 2, 3, 1, 2 out of 200. The criterion used the upper Wilson 95% bound on real FPR, not just its point estimate. Selection does not prove accuracy: the reserved 400-image final set must be evaluated separately, with no threshold adjustment based on its results.

A score below the threshold means inconclusive, not authentic. A high score is not a calibrated 92% probability of manipulation. Even a final pass only establishes performance on these third-party GenImage viewer samples; no deployment or public media enablement follows automatically.

## Audio implementation

Removed unknown-label-to-zero-score fallbacks, implicit missing-class probabilities and music/speech authenticity assertions. Both class labels, bounded finite scores and a normalized binary result are required. Valid output remains experimental and uncertain. Empty, nonfinite or essentially silent audio is unavailable. This fixes misleading behavior; it does not remedy the measured noise robustness failure. Music remains unvalidated.

Validation: 44 backend tests pass; changed modules compile. Tests cover malformed/unknown/duplicate labels, invalid scores, low and high scores, and explicit music labels. Actual silent and damaged WAV decoding is also tested without model downloads. These tests uncovered the missing pydub dependency; pydub 0.25.1 is now installed and pinned in backend/requirements.txt. Input/export file handles are closed explicitly and decoder errors no longer dump internal paths to the response. Python 3.11 was used; upstream audioop/aifc/sunau deprecation warnings remain. Non-WAV formats require FFmpeg in the deployment runtime. No frontend changes.

## Independent audio/video data

The configured token still receives 403 for Deepfake-Eval-2024 metadata. Two official alternatives also require access: Mozaic metadata returned 403; MAVOS-DD's README is readable but an actual media-file request returned 403. No access conditions were bypassed and no affiliation or license agreement was submitted for the user.

- https://huggingface.co/datasets/nuriachandra/Deepfake-Eval-2024
- https://huggingface.co/datasets/vector-institute/Mozaic
- https://huggingface.co/datasets/unibuc-cs/MAVOS-DD

User approval of dataset access remains necessary for these benchmarks. Metadata listing or README access must not be mistaken for downloadable media access. Independent audio/video reliability remains unestablished.


## Final image result: completed

The frozen 0.92 threshold was evaluated once on 400 fresh images (200 real, 25 generated from each of eight generators), with four paired views each: 1,600 predictions, not 1,600 independent images. All four predeclared point-estimate gates passed.

| Condition | Generated flagged / 200 | Real incorrectly flagged / 200 |
| --- | --- | --- |
| Original | 186 (93%) | 3 (1.5%) |
| JPEG quality 40 | 151 (75.5%) | 5 (2.5%) |
| Resize 128 | 164 (82%) | 2 (1%) |
| Screenshot-style | 158 (79%) | 3 (1.5%) |

Confidence intervals remain material: JPEG recall's nominal Wilson 95% interval is 69.1–80.9%, and its real FPR interval is 1.1–5.7%. Thus passing observed-rate gates is not proof that population rates satisfy them. Other intervals and all raw scores are in calibrated-final.json. Labels, transformations, threshold and weights were not changed after examining final outcomes.

This is a same-domain holdout from the third-party viewer dataset. Training overlap with the upstream backbone, content-family dependence and performance on current real-world uploads remain unresolved. Low-score images are inconclusive, not verified real. These results do not apply to face swaps or temporal video. All 400 final images are now consumed and cannot be recycled as an untouched holdout. No production model was switched and media screening remains disabled.

The local candidate's frozen model revision, weight hashes and threshold are recorded in candidate.json. No benchmark data or trained weights were published. CPU inference used the existing isolated environment; no paid API or cloud compute.

## Audio route smoke test

Eight existing labeled speech fixtures passed actual pydub/librosa decoding and the pinned Transformers speech pipeline, returning experimental scores without authenticity verdicts or confidence percentages. This bypassed scene/music classification intentionally because the fixtures are known speech. It validates the repaired speech integration, not full multimodal routing or independent accuracy. Background-noise false positives remain unresolved. See audio-route-check.json.

## December 13 image review

Decision — keep screening disabled. Do not deploy or add features until reliability is resolved.

Used [ForenRoute-Data](https://huggingface.co/datasets/broken-ice/ForenRoute-Data) test archive at cf26e942e5c2aeb1f1970246de12107011a6512b. The fetch script reads selected ZIP ranges, checks each original against the published SHA-256 and verifies decoding. Selection requires at least 384 pixels on the shorter side and at most 1.2 million bytes per image. The sample excludes very small, very large and some highly detailed images. All synthetic examples are from SynthScars. These are separate data from our GenImage adaptation, but upstream training overlap and correlated content cannot be ruled out. No user image was sent to a model service.

Comparison set of 60 generated and 60 authentic images. Counts below give generated flagged and authentic falsely flagged. Original Community Forensics 384 at 0.5 scored 55/0, adapted at 0.92 scored 57/3, full-frame adapted 54/7, multi-view agreement 53/0, Organika 45/10 and Ateeqq 53/16 at 0.5. The four user files were separate smoke checks. All four model variants (original, adapted, Organika and Ateeqq) flagged lionreal.jpeg and missed ai.jpeg against filename labels. The former decodes as AVIF. None has independently verified provenance. Do not tune to these examples.

The original model was selected before checking a second set of 120 SHA-disjoint images. Each transformation uses those same images. The target per condition is at least 42/60 generated flagged and no more than 3/60 authentic flagged.

| View | Original hits | Original false flags | Adapted hits | Adapted false flags |
| --- | ---: | ---: | ---: | ---: |
| Original | 52 | 0 | 57 | 5 |
| JPEG quality 40 | 34 | 0 | 40 | 0 |
| Short edge 256 | 48 | 2 | 60 | 13 |

The adapted repeat was exploratory after the original failed. Using either model's positive decision did not recover any additional compressed positives beyond the adapted head. Both sets are consumed. Future training should use separate source-diverse examples with matched compression across classes and a fresh evaluation that includes known-origin phone photos, social reposts and recent generators. No claim about face replacement or video follows from this test.

Reproduce from the app directory using backend Python for fetch_forenroute.py (once without arguments and once with --confirm) and evaluation/replacements/compare.py with --manifest evaluation/reliability/compare-input.json and separate --output paths. Use the environment described in evaluation/community/README.md for compare_resolution.py, confirm_original.py and compression_exploration.py in evaluation/reliability. Machine-readable predictions are in resolution-results.json, confirmation-results.json and compression-exploration.json.
