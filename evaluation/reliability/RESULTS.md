# Reliability improvement pass — 2026-11-29

## Decision

Keep media screening disabled. This pass improves implementation correctness and measures a training intervention; it does not establish production detection reliability. No deployment, paid inference, or cloud training was performed.

## Image adaptation: completed, rejected for integration

Using the pinned Community Forensics 384 backbone, trained only its linear classifier on the 800 consumed regression images and four views per image. Development used the already-consumed 400 examples. Forty fixed epochs, AdamW .001, weight decay .01, seed 20261201. Details were frozen in PLAN.md before training. This is classifier adaptation, not full backbone fine-tuning.

| Development condition | Generated detected / 200 | Real falsely flagged / 200 |
| --- | --- | --- |
| Original | 193 (96.5%) | 11 (5.5%) |
| JPEG quality 40 | 180 (90%) | 18 (9%) |
| Resize 128 | 184 (92%) | 11 (5.5%) |
| Screenshot-style | 189 (94.5%) | 12 (6%) |

All conditions failed the <=5% real false-positive gate, despite improved recall. No threshold was adjusted after results. The fresh 400 row IDs were reserved before training; 128 image files were downloaded before stopping unnecessary downloading after development failure. None were scored. `reserve.py` resumes the frozen IDs and checks duplicate hashes; the partial download is not a verified complete final manifest.

Data remain third-party GenImage viewer representations. Source-family and publisher training overlap are not fully established. These are development results, not an independent product accuracy estimate. Weights/features are in ignored model-cache and are not used by the app. Future work needs additional independent real-image diversity, a declared calibration protocol and subsequent untouched evaluation—not another claim of success from this same development set.

## Speech robustness: completed, noise failure found

40 existing ASVspoof2019 speech examples (20 real, 20 spoof) tested with four paired conditions, 160 predictions total. All 20 spoofs were detected in each condition. Real false positives: original 0/20; telephone-bandwidth resampling 0/20; quarter-volume 0/20; additive 20 dB SNR noise 8/20. This is a small stress test of the same dataset, not 160 independent examples, modern-clone validation, a codec test, or an end-to-end application test. No claim of real-world speech reliability is justified. Do not apply arbitrary denoising and assume this fixes detection without retraining and independent testing.

## Video correctness: fixed; accuracy still blocked

Removed the legacy unvalidated frame/audio fusion and assertions that a video was authentic. Temporal, frame and audio signals remain distinct. Missing temporal inference, unknown labels, malformed probabilities or decoder failures now produce unavailable results rather than a zero fake probability or frame-only authenticity judgment. The API preserves separate experimental signals and uncertainty; no confidence percentage is produced. A frame-loop error could previously leave its score list uninitialized; that is fixed.

These are logic corrections, not a validated temporal/face detector replacement. Access to both audio and video metadata in the [official Deepfake-Eval-2024 benchmark](https://huggingface.co/datasets/nuriachandra/Deepfake-Eval-2024) returned HTTP 403 using the configured token. User access approval is required before that independent evaluation. Do not substitute unlabeled videos or infer a video's label from its audio. Dataset/card access alone does not prove file access.

## Claim verification: fixed and tested

- Attempts later search results when earlier sources cannot be read, capped at five readable articles.
- Follows up to two redirects while validating each destination; rejects private destinations and non-HTML bodies; bounds response size.
- Recovers articleBody and publication date from Article/NewsArticle JSON-LD when paragraph extraction fails. It does not substitute search snippets for article evidence.
- Stops further Groq calls within the current request after quota/auth/model-access errors, retaining sources and explicit abstention.
- Formats literal GNews keywords correctly and respects its 200-character limit. Hyphenated names caused HTTP 400; the corrected Chandrayaan-3 query returned HTTP 200 with zero current results. Zero results is not a false verdict. API credentials now use the header instead of query URLs. Source: [GNews query syntax](https://docs.gnews.io/query-syntax) and [search endpoint](https://docs.gnews.io/endpoints/search-endpoint).

Four existing live regression claims with pacing: three correct decisive answers, one insufficient-evidence abstention, no wrong decisive answer in this small sample. This run preceded the final GNews syntax fix; a separate live GNews request verified that fix. These are not independent accuracy claims and do not establish all claim failures resolved. See raw JSON reports and code hashes.

## Validation and remaining work

39 backend tests passed, including six article recovery/quota cases, GNews syntax, four video-signal cases and API signal preservation, plus existing grounding/citation/conflict/unavailable tests. Changed Python modules compile. No frontend changes were made in this pass.

Independent modern audio/video evaluation remains blocked on dataset access. Image and speech accuracy gates remain unmet. Training with more independent data, calibrated abstention/coverage evaluation and full media routing tests are still required before enabling predictions. Existing claim extraction limitations and provider quotas remain operational constraints. Claim verification and local evidence review remain available; deployment remains unapproved.
