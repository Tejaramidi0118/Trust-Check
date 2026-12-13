# Image replacement comparison

Status: evaluation only. No application model change or deployment.

See `PLAN.md` for the protocol frozen before examining candidate results. `heldout-ids.json` and `heldout-manifest.json` reserve 400 unique examples disjoint by row ID and SHA-256 from the 800-image regression set. Image bytes remain under the gitignored readiness/data directory. Model caches remain under readiness/model-cache. Downloaded viewer bytes are not original GenImage bytes; this limitation applies to both sets. No claim of publisher-training-set independence is made.

## Candidates and exclusions

- [Ateeqq/ai-vs-human-image-detector](https://huggingface.co/Ateeqq/ai-vs-human-image-detector): SigLIP, Apache-2.0 metadata, standard Transformers/safetensors. Author notes user reports of overfitting; published accuracy is not accepted as product validation.
- [Organika/sdxl-detector](https://huggingface.co/Organika/sdxl-detector): Swin trained using Wikimedia/SDXL pairs; CC-BY-NC-3.0 metadata and noncommercial scope. Evaluated as an educational candidate, not a commercially approved component. Author explicitly warns of lower performance on other generators.
- Excluded the older umm-maybe AI-art detector because its author recommends Organika for newer image generation and warns about photographic/screenshot inputs.
- Excluded dima806's CIFAKE detector from this focused comparison because CIFAKE would not be a convincing independent validation of a CIFAKE-trained model, and its author warns about concept drift.
- The existing [prithivMLmods model](https://huggingface.co/prithivMLmods/Deep-Fake-Detector-v2-Model) describes real human faces in its training set. Its failures on general photos establish a domain mismatch for our broad upload feature, not a measured face-swap detection failure rate.

## Run from project root

```sh
backend/.venv/bin/python evaluation/replacements/compare.py ateeqq
backend/.venv/bin/python evaluation/replacements/compare.py organika
backend/.venv/bin/python evaluation/replacements/summarize.py
```

The first two commands download pinned public model weights on first use; later runs reuse the cache. No API inference credits are used. Never run the held-out set for every candidate to pick a winner; selection uses regression results only.

## Hosting constraints checked 2026-11-29

[HF Inference Provider pricing](https://huggingface.co/docs/inference-providers/pricing) currently lists no included credits for free accounts. [Spaces documentation](https://huggingface.co/docs/hub/spaces-overview#hardware-resources) says CPU Basic has no hourly charge but creating a compute Space requires a paid plan; static Spaces are free. Consequently neither option is assumed to meet the user's zero-cost constraint merely because they possess an HF token.

If a model passes evaluation, browser-side ONNX/WebGPU is a possible zero-inference-bill route, subject to an actual export, numerical-parity, memory, browser compatibility, and low-end device performance check. Do not treat Python CPU timings as browser or hosted latency. Model licenses and attribution still apply. No Space, endpoint or paid resource was created.

## Separate face-manipulation scope

Fully generated images and manipulated faces require separate validation. [FaceForensics++](https://github.com/ondyari/FaceForensics) is an established manipulation benchmark, but official dataset access requires a request and terms acceptance. We have not submitted personal details or accepted those terms for the user. No unverified mirror is substituted and no face-manipulation accuracy is claimed. Existing personal images remain smoke tests only.

## Representation check

All 800 regression images decode at the source width/height recorded in the manifest (zero dimension mismatches). The downloaded formats are 750 JPEG and 50 PNG. Their MD5 mismatch still prevents claiming byte-identical originals; the dimension check rules out simple viewer downscaling for this set, not recompression or other encoding changes.
