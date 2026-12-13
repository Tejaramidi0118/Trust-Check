# UniversalFakeDetect evaluation result

2026-11-29 — **Rejected for broad image-authenticity verdicts.** No application model or configuration was changed. The reserved test set remains untouched.

## Results on the 800-image regression set

| Outcome | Count | Rate |
|---|---:|---:|
| Real images correctly left unflagged | 391/400 | 97.75% |
| Real images incorrectly flagged | 9/400 | 2.25% |
| Generated images detected | 101/400 | 25.25% |
| Generated images missed | 299/400 | 74.75% |

At the fixed 0.5 cutoff, overall sample accuracy is 61.5%. The detector passes the <=5% observed false-positive requirement but fails the >=70% recall requirement. Its nominal Wilson 95% intervals are 1.19–4.22% for real-image false positives and 21.24–29.73% for generated-image recall. Cluster sampling and unknown publisher-training overlap limit population interpretation.

## Generated-image detections by generator

| Generator | Detected /50 |
|---|---:|
| ADM | 22 |
| BigGAN | 27 |
| GLIDE | 8 |
| Midjourney | 7 |
| VQDM | 22 |
| stable_diffusion_v_1_4 | 2 |
| stable_diffusion_v_1_5 | 2 |
| wukong | 11 |

At a score >=0.85, 59 generated images and zero real images were flagged in this sample. That low coverage does not qualify it for integration, and zero observed high-score false positives is not proof of zero risk. Crucially, 235 generated images received scores <=0.15: a low score cannot be presented as proof that an image is real. Ranking diagnostics (not threshold fitting) were ROC AUC 0.79388 and average precision 0.81036.

## Interpretation

The [official CVPR 2023 approach](https://github.com/WisconsinAIVision/UniversalFakeDetect) is a more defensible candidate than choosing a detector by a model-card accuracy claim. Nevertheless, our actual cross-generator test shows inadequate sensitivity, particularly on the sampled Stable Diffusion and Midjourney images. The research result does not automatically transfer to this application domain.

Ateeqq and Organika previously failed through both false accusations and missed generated images. UniversalFakeDetect improves the first problem substantially but does not solve the second. No tested candidate meets both acceptance criteria.

## What remains unchanged

- Media screening remains disabled; uploads/previews and claim evidence workflows are preserved.
- No paid resource, hosting deployment, API inference charge, model training or production model replacement.
- The 400 disjoint held-out samples were not evaluated because regression failed. Paired robustness and browser-export work were not run for this failed candidate.
- These results concern fully generated images, not face swaps, arbitrary manipulation or video.

## Verification and reproducibility

The official OpenAI checkpoint passed its published SHA-256 checksum. The classifier and visual network came from the pinned official research commit; all visual/head keys loaded strictly. Geometry and normalization checks passed for five input sizes. Inference completed for all 800 images. Raw predictions, generator breakdowns and hashes are in regression.json, metrics.json and provenance.json. See README.md and PLAN.md for exact commands, source attribution and evaluation adaptations.

Local CPU median batch throughput was 0.135 seconds/image; observed process peak RSS was 1.67 GiB. Neither figure measures browser or hosted request latency.

## Recommended project scope now

Keep claim verification and image evidence storage/review functional, with image authenticity explicitly unavailable. Do not show a real/fake badge merely to make the feature appear complete. Stop trying generic model substitutions without new evidence. If image authenticity is required as a core feature, the next substantial phase should define a narrow supported domain, obtain original independently labeled data and appropriate dataset access, and evaluate domain-specific fine-tuning/calibration using separate development and final test sets. That is a new development decision, not a justified production change from this benchmark.

The findings do not show that all image detectors fail. They show that the three replacement candidates tested so far have not earned integration under the declared requirements and free-demo constraints.
