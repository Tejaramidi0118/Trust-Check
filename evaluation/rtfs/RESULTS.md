# Video detector evaluation — 2026-11-29

## Decision: reject this model for the current application

Downloaded the authorized 1.22 GB checkpoint, verified its SHA-256 against Hugging Face metadata, and ran all 40 frozen RTFS clips in both predeclared modes. No missing/failed predictions. No threshold tuning, training, label reversal, production enablement or deployment.

Model: [shylhy/videomae-large-finetuned-deepfake-subset](https://huggingface.co/shylhy/videomae-large-finetuned-deepfake-subset), revision `2cbeca77c171af587f215a7d262ab6c47cbcea17`. Model card describes DFDC fine-tuning and a CC-BY-NC-4.0 license; its reported loss does not establish accuracy on this benchmark. Dataset: [kontur-ai/rtfs-10k](https://huggingface.co/datasets/kontur-ai/rtfs-10k).

| Sampling mode | Fake clips detected | Real clips wrongly flagged | Unavailable | Median warm processing |
| --- | --- | --- | --- | --- |
| Default first 32 frames | 3/20 (15%) | 1/20 (5%) | 0/40 | 1.13 s |
| 32 samples spread across clip | 3/20 (15%) | 2/20 (10%) | 0/40 | 1.42 s |

Both fail the fixed >=70% generated recall / <=5% real false-positive gate. Sampling farther into clips did not recover the missing detections in this sample. That observation does not prove why the model fails or that every video detector would fail.

The default pipeline examines the first 32 consecutive frames. The second mode changes temporal spacing with integer stride max(1, total_frames // 32); it is a coverage diagnostic, not continuous full-video inference. Each mode used the same supplied image processor and threshold 0.5, with deepfake mapped to label 0 and real to label 1. Low scores were counted as diagnostic misses, never displayed as proof of authenticity.

## Limits and resources

40 clips represent 20 original video IDs, each with one face-swapped counterpart (10 inswapper, 10 uniface). They are size-filtered convenience samples, not 40 independent subjects or a broad real-world benchmark. The nominal 95% Wilson interval for 3/20 recall is approximately 5.2–36.0%; sample dependence further limits inference. Training overlap is not established. No audio labels or cloning accuracy are inferred.

Inference ran locally on Apple MPS with float32 weights. Peak process RSS was 1.56 GiB; the recorded MPS driver allocation was 2.04 GiB. These memory measures overlap on unified-memory hardware and must not be added. Warm timings exclude model download/load and web-app overhead; they are not Render latency estimates. Environment versions and per-file scores/timings are saved in video-results.json. No paid API/compute used.

## Implementation validation

The actual Transformers video pipeline lacked PyAV. Installed and pinned `av==18.1.1` in backend/requirements.txt. Added a real decoder/pipeline integration test using a tiny randomly initialized VideoMAE model solely to validate the interface—not detection accuracy. All 45 backend tests pass.

The supplied legacy processor uses its PIL compatibility implementation in the installed Transformers version; deprecation notices remain. The combined macOS test process also warns that OpenCV/PyAV load separate FFmpeg library copies. Tests passed, but deployment/runtime validation remains separate. The measured benchmark used PyAV without OpenCV decoding.

Raw results: video-results.json. Counts, intervals and generator breakdown: metrics.json. Verified model paths/hash: model-provenance.json. Public media labels/provenance: manifest.json. Predeclared method: PLAN.md. Media screening remains disabled; the existing image candidate must not substitute for a validated face/video detector.
