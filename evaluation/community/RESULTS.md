# Community Forensics evaluation — 2026-11-29

## Decision

Do not enable unrestricted image authenticity predictions. The 384 model improved results on original samples, but failed every transformation recall gate. Production media screening remains disabled; no model was integrated or deployed.

## Protocol and results

Fixed threshold: sigmoid fake score >= 0.5. Acceptance requires observed real false-positive rate <= 5% and generated-image recall >= 70%. No threshold tuning. See PLAN.md, provenance files, raw prediction JSON and metrics JSON for reproducibility.

| Model / set | Real flagged / real tested | Generated detected / generated tested | Generated recall |
| --- | --- | --- | --- |
| 224 regression | 4 / 400 | 273 / 400 | 68.25% |
| 384 regression | 0 / 400 | 290 / 400 | 72.5% |
| 384 reserved final set | 0 / 200 | 150 / 200 | 75% |
| 384 JPEG quality 40 | 0 / 50 | 21 / 50 | 42% |
| 384 resized to 128 | 0 / 50 | 11 / 50 | 22% |
| 384 screenshot-style | 0 / 50 | 18 / 50 | 36% |

The 224 variant failed regression and did not access the reserved set. The official 384 variant was declared before its evaluation, selected on regression, then tested once on the reserved 400 examples. That final set is now consumed and must not be reused as an untouched holdout for future selection.

The robustness rows are paired transformations of 100 samples, not 300 new independent images. Zero observed real false positives is not a guarantee: the final-set Wilson 95% interval extends to 1.88%. Its generated recall interval is 68.57–80.49%. Generator gaps remain: 384 detected 0/25 BigGAN and 10/25 Midjourney final-set samples.

## Scope and resources

Third-party GenImage splits and viewer image bytes were used. Publisher training overlap is unknown. These results do not validate face swaps, temporal video, modern generators or arbitrary real-world uploads. Local CPU inference used an isolated pinned Python environment, without paid inference. The 384 regression process peaked around 743 MiB RSS; median batched processing was about 46 ms/image, not a hosted latency measurement. No browser model conversion was attempted after robustness failed.

Research source: [Community Forensics (CVPR 2025)](https://arxiv.org/abs/2411.04125), [official implementation](https://github.com/JeongsooP/Community-Forensics). See ../RESEARCH_DECISION.md for broader research and gaps.

## Useful app improvement retained

Media evidence now supports an on-device image preview, dimensions, SHA-256 fingerprint and explicit authenticity-not-assessed explanation. Damaged/unsupported images produce a decoding explanation while retaining an independently computed fingerprint. Files are not uploaded by inspection.

Validation: TypeScript, targeted ESLint and production build passed. Browser checks verified a 320 x 200 fixture and its known fingerprint, an invalid PNG's decode error and fingerprint, and removal of both queued files. Save-to-case was not invoked. The narrow browser layout was inspected. Existing bundle-size and Browserslist warnings remain.
