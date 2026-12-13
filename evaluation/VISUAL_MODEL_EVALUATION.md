# Visual model evaluation — 21 November 2026

Tested locally with Transformers.js 3.8.1 and ONNX Runtime on Node CPU. No sample media was sent to any inference provider. This is model-output testing, not browser/WebGPU speed or compatibility testing.

Expected labels come only from existing filenames; provenance was not independently verified. The sample set is too small to estimate deployment accuracy. Raw scores are not calibrated probabilities of authenticity.

Q8: four still images and five equally spaced midpoint frames from each of two videos. FP32 sanity check: the same four images and the middle frame from each video. Video summaries average sampled frame scores; they are not temporal video-model results.

## Q8 results

| Sample | Filename label | Deep-Fake-v2 fake score | Distilled fake score |
|---|---|---:|---:|
| ai.jpeg | fake | 86.86% | 52.95% |
| lionai.jpg | fake | 65.33% | 40.20% |
| lionreal.jpeg | real | 75.69% | 53.51% |
| real.jpeg | real | 74.70% | 56.59% |
| fakeasteriod.mp4 | fake | 54.50% | 34.85% |
| realvideo.mp4 | real | 81.35% | 54.48% |

## Full-precision control

| Sample | Filename label | Deep-Fake-v2 fake score | Distilled fake score |
|---|---|---:|---:|
| ai.jpeg | fake | 87.66% | 52.89% |
| lionai.jpg | fake | 60.38% | 40.16% |
| lionreal.jpeg | real | 66.71% | 53.73% |
| real.jpeg | real | 71.02% | 56.29% |
| fakeasteriod.mp4 | fake | 55.99% | 35.54% |
| realvideo.mp4 | real | 77.88% | 57.50% |

## Interpretation and limitations

- At a 50% decision boundary, Q8 Deep-Fake-v2 agrees with 2 of 4 image filenames and Q8 Distilled agrees with 1 of 4. Both misclassify the two real-labeled images. These counts are sample agreement, not general accuracy.
- The existing application uses an 85% threshold. Applied to the Q8 image scores, Deep-Fake-v2 gives one Fake and three Uncertain; Distilled gives four Uncertain. Abstaining avoids some false accusations but does not establish authenticity.
- Deep-Fake-v2 scores the real video as more fake than the asteroid video. Do not tune thresholds on these six files and call it validated.
- `lionreal.jpeg` contains AVIF data. The Node decoder handled it, but browser/app MIME handling still needs validation.
- The asteroid scene and animal images are outside the face-focused model’s stated training domain.
- Audio samples and Instagram links were inventoried but not run through these image-only models. Audio requires a separate detector; linked videos require retrievable media.
- No application detector was replaced and no paid endpoint was provisioned.

## Reproduction

The saved benchmark scripts use the original absolute sample paths plus temporary frame/cache paths. Install the locked Transformers.js runtime in `/private/tmp/trustcheck-model-benchmark`; recreate five frames at `(i + 0.5) * duration / 5` with FFmpeg. Run `benchmark-q8.mjs` and `benchmark-fp32.mjs` with Node. The FP32 script selects image inputs and the `-2.jpg` frame per video. Model revisions were fetched from main; retain cached weights for exact reruns.

Raw JSON contains every output and inference timing; CSV includes top class and 85% threshold interpretations.
