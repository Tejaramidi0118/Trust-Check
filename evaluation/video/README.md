# TrustCheck video screening pilot

This directory contains a local evaluation only. The upload, link and guest flows do not call these models. See [protocol](PLAN.md) and [results](RESULTS.md).

## Inputs

- [ComGenVid](https://huggingface.co/datasets/OmerXYZ/comgenvid) supplied 40 MSVD, 20 Sora and 20 Veo 3 clips. Downloaded individually with hashes in clips.json. Restricted to small files, with selection bias toward short and compressible videos.
- [RealOrFake](https://huggingface.co/datasets/hafsasalman02/RealOrFake) supplied 12 Golden Eval clips and 12 paired Cosmos-3 Nano continuations. These contain real context followed by generated content. Each has a matched original, and all are 256 pixels square. These are a stress test, separate from the fully generated videos. See pairs.json. Do not redistribute footage.
- Local files in the neighboring 2.Video Testing folder are smoke tests only. The labels are assumptions based on filenames. No footage was sent to hosted inference.
- The 24 H.264 copies are repeated observations, not independent examples. The 360-pixel short-side transformation can enlarge lower-resolution sources. It approximates one lossy encode and does not replicate a particular social platform.

## Reproduction

Use Python 3.11 with FFmpeg and ffprobe on PATH. The bench runs from this directory. Cached files are excluded from version control. Model revisions, byte counts and SHA-256 digests are recorded in mae.safetensors.json and frames.onnx.json. Use a clean directory for a new run because scoring resumes existing JSONL files.

1. Install the optional backend Frontier requirements, numpy, requests, opencv-python-headless, onnxruntime and onnx. Use the existing Frontier checkpoint and calibration files for the baseline. For VideoMAE also install transformers 4.53.3 in an isolated environment. The initial run used 5.23.0 and translated only the query/value bias key names for strict loading. The reference check uses 4.53.3 and the unmodified weights.
2. Run the acquisition commands below. The acquisition scripts query upstream metadata. Compare regenerated manifests with the saved revisions before running the benchmark if upstream versions have changed.
3. Run the bench commands. For the recorded Mac run, the CPU ONNX reference was stopped after six cases once the GPU implementation passed the supplied probe. A full CPU run is also possible. The Mac runner uses the same ONNX weights and implements the frame graph in PyTorch using Metal. Run validate.py for the recorded six-case reference, followed by summarize.py.

```sh
mkdir -p cache
python fetch.py
python pairs.py
python ranged.py DavidDoan/videomae-base-finetuned-ai-video-detection model.safetensors mae.safetensors
python fetch.py nakas/gpttrace-video-v8 onnx/frames_fp16w.onnx frames.onnx
python bench.py frontier
python bench.py mae
python parity.py
python bench.py gpt
python accelerated.py
python validate.py
python summarize.py
```

## Interpretation

[VideoMAE](https://huggingface.co/DavidDoan/videomae-base-finetuned-ai-video-detection) is a temporal classifier. Its config maps class zero to AI. [GPTTrace v8](https://huggingface.co/nakas/gpttrace-video-v8) by nakas uses the median of 16 frame logits as its primary score. This evaluation uses the 634 MB browser-weight graph under CC BY-SA 4.0, with the published frame sampling and both published thresholds. The full 1.3 GB temporal graph was not tested. Scores are uncalibrated. The Frontier baseline aggregates five still-image logits. A negative flag is not evidence of authenticity. None of these tests establishes ability to detect face swaps, voice cloning, misleading captions or edited events.

The GPU timing includes decoding and excludes model initialization. CPU reference runs and other activity overlapped some measurements. RSS on Apple Silicon excludes some device allocations. These are local observations, not browser or cloud performance guarantees.

## Decision after the pilot

Advance GPTTrace v8 at its published served threshold to a separate local research trial only. It met the original and recompression criteria. Of the 12 generated originals selected for compression, it flagged all 12 before and 11 after. Lowering to the published balanced threshold gained one original detection but added four real false alarms. VideoMAE labeled every input AI, including with the reference Transformers version. Frontier missed or abstained on ten of the twelve compressed generated clips.

The served detector missed 9 of 12 mixed clips and falsely flagged one paired original. A midpoint sample can miss changes elsewhere. Evaluate time windows on a new paired holdout with mobile camera footage and authentic social re-encodes before considering links. Keep source and caption evidence separate. Never present a negative flag as proof of authenticity. The original data has source and resolution differences, and overlap with training material cannot be excluded.

Both model provider mappings were empty at review. The local GPU result requires further browser testing. No link activation, deployment or model integration was performed.

## Mixed footage and browser follow-up

See [the protocol](MIXED_PLAN.md) and [results](MIXED_RESULTS.md). Run from this directory using the original video setup described above. Only the evaluation directory changed. The browser test serves the verified local GPTTrace graph and test fixtures to a separate Chrome process on loopback. No external prediction service is used.

- Use `python restore_mixed.py` for the pinned samples in fresh.json, train.json and final.json. These contain 24, 60 and 40 mutually exclusive pairs respectively. Random sampling used seeds 13122027, 20261214 and 20261215 per manifest, iterating over sorted categories and excluding prior IDs. All six robot pairs were used by the first two diagnostic and evaluation sets, leaving five categories for training and the final challenge.
- Run `python mixed.py` on Apple Silicon with the Mac environment from the previous pilot. It scores 16 uniformly spaced decoded frames and stores their individual GPTTrace logits. This is a sampling experiment using the same graph, separate from its published center-window recipe. The two aggregation rules are applied to identical frames.
- Run `python change.py` and `python spectral.py` with scikit-learn, OpenCV, FFmpeg and NumPy. The first uses changes in edges and residuals. The second compares the shape of the frequency spectrum and correlations in image detail throughout each clip. Both use fixed regularized logistic regression. Do not use their numerical outputs as calibrated probabilities.
- Run `python mixed_report.py` to check sample hashes and source separation and print the result tables. Unchanged scene IDs across the two labels of each pair are intentional.
- For the browser scripts install playwright-core and onnxruntime-web@1.31.1 in a separate temporary directory with npm. Set NODE_PATH to that directory's node_modules. With Google Chrome installed run `node browser.cjs webgpu` or `node browser.cjs wasm`. The test uses an isolated browser with cross-origin isolation and a local 634 MB model, and loads the clips as blobs. A numerical probe must match the reference logit to within 0.01 before scoring. The model load time excludes internet download. Frame timestamps and canvas scaling can differ from offline decoding. Do not extrapolate these timings to phones or slower connections.
