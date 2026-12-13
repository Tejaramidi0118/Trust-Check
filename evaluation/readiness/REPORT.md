# TrustCheck AI — prediction readiness evaluation

Date: 2026-11-29. **Decision: not ready to host as a reliable cross-media detector.** Media screening remains disabled. No model was replaced and no deployment was performed.

## Completed tests

The small personal testing folder is only a smoke test. This evaluation adds 1,800 labeled public images, 400 labeled speech recordings, 200 paired image transformations, and two live runs of 16 claim cases. Transformations and repeated claim runs are not independent new examples. Model weights ran locally; no personal media was uploaded and no paid inference endpoint was used.

Scores below use a fixed 0.5 cutoff for diagnostic confusion matrices, not the application's final authenticity verdict. A model score is not a calibrated probability of truth. No thresholds were fitted to these test results.

| Dataset | Real / fake | Correct fake (TP) | Correct real (TN) | Real mislabeled fake (FP) | Fake missed (FN) | Sample accuracy |
|---|---:|---:|---:|---:|---:|---:|
| CIFAKE test subset | 500 / 500 | 493 | 9 | 491 | 7 | 50.2% |
| GenImage-derived test subset | 400 / 400 | 376 | 37 | 363 | 24 | 51.625% |
| ASVspoof2015 public subset | 11 / 189 | 186 | 11 | 0 | 3 | 98.5% |
| ASVspoof2019 LA test subset | 100 / 100 | 99 | 100 | 0 | 1 | 99.5% |

These are component evaluations, not end-to-end application accuracy. Do not combine these percentages into an overall product accuracy.

## Image findings and limits

The existing `prithivMLmods/Deep-Fake-Detector-v2-Model` fails general-image screening on both sampled domains. Real-image false-positive rates at 0.5 were 98.2% on CIFAKE and 90.75% on GenImage. Nominal Wilson 95% intervals are 96.61–99.05% and 87.51–93.21%; sampling clusters and unknown training overlap limit these intervals' interpretation.

An 85% fake threshold does not solve this: all 1,000 CIFAKE samples fall in the 15–85% uncertainty band. GenImage has 798/800 in that band; its two scores above 85% include one real image. This is a failure of useful coverage as well as classification quality. It does not establish performance on face swaps or temporal video manipulation.

CIFAKE comprises low-resolution 32x32 images. GenImage uses 400 real images and 50 from each of eight generators. The latter was sampled from 60 seeded 40-row windows across a third-party dataset's published test split, then balanced. This is cluster sampling, not a uniform sample of the official benchmark. Some original source paths refer to original training directories; the third-party split must not be described as the official held-out GenImage test. Training overlap with the detector is unverified.

**GenImage byte provenance limitation:** all 800 HF dataset-viewer assets differ in MD5 from the dataset's original stored image MD5. Results therefore apply to the downloaded viewer representations, potentially re-encoded/resized, not byte-identical original files. Both hashes and row IDs are recorded. The dataset card's noncommercial restriction means evaluation data must not be bundled with a hosted product.

Paired JPEG quality-40 and 128-pixel resize tests each covered the same 100 balanced examples. Both produced 45 false positives among 50 real images at 0.5 (54% total accuracy). These 200 derived views are not 200 additional independent images.

## Speech findings and limits

`HyperMoon/wav2vec2-base-960h-finetuned-deepfake` performed well on these older speech benchmarks. The balanced ASVspoof2019 sample covered 65 speakers and 13 spoof attack identifiers, with one missed spoof and no false positives among 100 real recordings. Zero observed false positives does not imply zero risk: the nominal Wilson upper bound is 3.7%. ASVspoof2015 has only 11 real examples, giving a much weaker upper bound of 25.88%.

Audio was decoded, mixed to mono if needed, resampled to 16 kHz and capped at 10 seconds, with duration/truncation recorded. ASVspoof2019 uses 20 seeded 100-row windows followed by a balanced sample. Model training/evaluation overlap is unverified; a current, independently sourced holdout is still necessary. These results do not validate music detection, audio-type routing, video audio tracks, modern voice clones, or noisy/compressed recordings.

## Live claim verification

TrustCheck uses the first project's verifier implementation, with only its environment-file loading path changed. The baseline 16-case run encountered provider constraints in 12 cases. Only 2/10 ordinary factual claims produced correct decisive answers; the others abstained. That is not an estimate of model-only accuracy.

The second run used the same code and cases with requests paced at least 12 seconds apart for Groq. It answered 7/10 ordinary factual claims correctly and abstained on 3; no incorrect decisive factual verdict was observed in this small suite. The three failures were the false Chandrayaan/Mars statement and both World Cup winner statements. Retrieved sources included unreadable social/video pages and news pages; a readable source also failed the matching-context/exact-excerpt check. The evidence collection stage needs improvement before changing the LLM or weakening safeguards.

Ambiguous, fictional, injected, empty and oversized cases were included. Raw responses and provider warnings are retained in `claim-baseline.json` and `claim-paced.json`. The prompt-injection case abstained. Pacing-run latency includes deliberate sleeps and must not be advertised as production response time. This small factual suite does not demonstrate broad fact-checking reliability or current-event accuracy.

## Reproducibility

Model revisions, dataset revisions, sample seeds, row indices, SHA-256 hashes and individual scores are stored in the JSON artifacts and manifests in this directory. Data and model-cache directories are excluded from Git. Scripts use standard model loaders, not dataset-supplied executable code.

- `benchmark_images.py`: CIFAKE, 1,000 examples.
- `download_genimage.py` and `benchmark_genimage.py`: 800 viewer images and paired robustness checks.
- `benchmark_audio.py`: 200 ASVspoof2015 clips.
- `download_audio.py` and `benchmark_audio2019.py`: 200 balanced ASVspoof2019 clips.
- `run_claims.py` and `run_claims_paced.py`: live provider tests; consume API quotas.
- `summarize.py`: per-dataset confusion matrices and nominal intervals in `metrics.json`.

Public dataset identifiers: `dragonintelligence/CIFAKE-image-dataset`, `naatee/genimage-subset-9`, `DynamicSuperb/SpoofDetection_ASVspoof2015`, `Bisher/ASVspoof_2019_LA`. Dataset mirror provenance and training overlap remain limitations, not guaranteed independent ground truth.

## Outstanding work and decisions

1. Keep image/video authenticity verdicts unavailable. Select a replacement only after a separate validation split, then evaluate once on an untouched test split; do not tune thresholds on these results and report the same samples as independent validation.
2. Video has only the earlier two-file/frame smoke test. No large, labeled video benchmark or temporal-model validation has completed. Deepfake-Eval-2024 requires dataset access approval; it was not bypassed or represented as tested.
3. Validate speech on newer independently sourced recordings, compression/noise and out-of-domain audio. Music and arbitrary-link prediction accuracy remain unvalidated.
4. Improve claim source selection/readability, provider quota handling and caching while preserving exact supporting evidence and explicit abstention. Re-test with additional held-out claims.
5. The requested comparison with existing research remains after the outstanding prediction checks, as requested. Dataset documentation used to plan this evaluation is not a completed literature/gap review.
6. Hosting remains pending user approval and unresolved prediction quality. Passing build/unit tests is not evidence of detection accuracy.

## Guest access and application checks

Anonymous sign-ins were enabled and saved in Supabase after explicit user approval. The Continue as guest button was tested on a separate localhost origin: it opened a Guest workspace with zero cases/files. The existing signed-in 127.0.0.1 account was left intact. This verifies the observed empty guest view, not a complete adversarial RLS audit. Existing ownership policies had been inspected; direct cross-account access probes remain a separate security check.

Guest UI explains that signing out or clearing browser data loses access, without deleting stored files. Account changes clear the React Query cache. Production build passed after these changes; existing bundle-size and stale Browserslist warnings remain. Earlier targeted TypeScript/lint checks and all 27 backend tests passed. Guest abuse controls and retention policy still need a hosting decision.

The backend Transformers import failure was traced to macOS AppleDouble `._*.py` metadata files and repaired by moving those metadata files into a quarantine directory outside the import package. Original Python source files were not removed.
