# SigLIP2 + DINOv2 evaluation — 21 November 2026

Model: [Bombek1/ai-image-detector-siglip-dinov2](https://huggingface.co/Bombek1/ai-image-detector-siglip-dinov2).
Revision: `6455cf791436ee914c9556ab71578cce9761fef7`.

Tested locally on CPU with float32 inference. Hugging Face token authentication passed; only model/configuration downloads used the token. No sample media was uploaded, paid inference invoked, Space created, or application detector changed.

## Results

Expected labels are supplied filenames, not independently established provenance. Scores are model outputs, not calibrated certainty. Video rows average five sampled frames and do not represent temporal or audio analysis.

| Sample | Filename label | AI score | At 50% boundary |
|---|---|---:|---|
| ai.jpeg | fake | 48.67% | Real |
| lionai.jpg | fake | 98.76% | AI-generated |
| lionreal.jpeg | real | 99.01% | AI-generated |
| real.jpeg | real | 18.99% | Real |
| fakeasteriod.mp4 | fake | 94.71% | AI-generated |
| realvideo.mp4 | real | 43.06% | Real |

## Findings

- Image agreement at the model’s 50% boundary: 2/4. The real-labeled lion scores 99.01% AI; the AI-labeled couple scores 48.67% AI. This is inadequate evidence for reliable binary verdicts.
- All five asteroid frames score AI (92.22–96.11%). Two of five real-video frames also score AI at the 50% boundary; the mean is below 50%.
- Applying the app’s existing 85% threshold would make both lion images AI and the other two images uncertain. It does not resolve the high-score false positive relative to the filenames.
- This candidate improves some examples over the previous ONNX candidates, but is not a validated replacement. Do not tune a threshold using this tiny set and claim general accuracy.
- Audio, face-swap detection, video temporal consistency, browser runtime, and hosted latency were not tested.

CPU inference: 1.24–2.67 seconds per image/frame; model initialization about 28 seconds after download. Checkpoint: 2,105,483,083 bytes.

## Reproduction and adaptations

Use Python 3.11 and install `requirements.txt` in an isolated environment. Run `benchmark.py --manifest ../sample-manifest.json --env ../../.env --output results.json --cache /private/tmp/trustcheck-ensemble-cache`. The manifest contains absolute local paths, including temporary video frames. Recreate video frames using the method described in ../VISUAL_MODEL_EVALUATION.md if missing.

The reviewed upstream loader uses restricted `weights_only=True`, allowlisting NumPy scalar/dtype metadata, with memory mapping. Backbone constructors initialize from configuration without downloading redundant pretrained weights; strict checkpoint loading supplies all model parameters. CPU float32 replaces the upstream bfloat16 SigLIP initialization. No decision thresholds, preprocessing, or learned weights were tuned for these examples.

## Hosting decision

The model card lists no Inference Provider deployment; an HF token alone does not supply a hosted API for it. A user-owned ZeroGPU Space is a possible free-demo route, subject to account eligibility and quotas, but has not been created or tested. Account authentication was verified; eligibility was not. See https://huggingface.co/docs/hub/spaces-zerogpu .
