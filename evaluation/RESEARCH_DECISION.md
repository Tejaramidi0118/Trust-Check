# Research findings and image-verification decision

Reviewed 2026-11-29. This is a focused image-detection review following our measured model failures, not a claim to have completed all video/audio research or validated every published detector.

## Findings from primary sources

1. **Diversity of training generators matters.** [Community Forensics, CVPR 2025](https://github.com/JeongsooP/Community-Forensics) studies training with images from thousands of generators. It releases code and checkpoints. This directly addresses the cross-generator weakness we observed. The [official 224-pixel model card](https://huggingface.co/OwensLab/commfor-model-224) lists 21.7M parameters, MIT licensing and no hosted Inference Provider. That makes it a justified local evaluation candidate; it does not establish accuracy or a free hosted API. Our independent execution and decision are recorded under `community/`.

2. **Academic accuracy can fail in real-world media.** [Deepfake-Eval-2024, revised May 2026](https://arxiv.org/abs/2503.02857) evaluates images, audio and video collected from online sources and reports substantial deterioration from older academic benchmarks. The authors also found advantages from fine-tuning and commercial systems without equating them with reliable forensic judgment. For TrustCheck, the implication is to test current, independently labeled media and reporting behavior rather than repeating model-card scores. The published study does not establish the accuracy of our app.

3. **Robustness is a separate requirement.** [Bridging the Gap Between Ideal and Real-world Evaluation, ICCV 2025](https://openaccess.thecvf.com/content/ICCV2025/html/Li_Bridging_the_Gap_Between_Ideal_and_Real-world_Evaluation_Benchmarking_AI-Generated_ICCV_2025_paper.html) introduces evaluation across realistic content scenarios. [Evaluating Deepfake Detectors in the Wild](https://arxiv.org/abs/2507.21905) reports sensitivity to ordinary image manipulations, including JPEG compression and enhancement. This supports our separate compression, resize and screenshot tests; a clean-image pass alone is insufficient.

4. **Provenance answers a different question.** The [C2PA FAQ](https://c2pa.org/faqs/) describes signed creation/edit history and notes that embedded credentials may be stripped. The [technical specification](https://spec.c2pa.org/specifications/specifications/2.3/specs/C2PA_Specification.html) separates credential validation from the consumer's conclusions. A genuine signed history can be useful evidence, but should not become a universal true/false label. Absence of readable credentials is not evidence that an image is real or fake. We have not implemented C2PA verification; finding an EXIF field or a text marker would not substitute for signature and trust validation.

## Implications for this project

- Keep claim evidence, fully generated-image detection, face manipulation, and video analysis separate. Do not turn an image score into a factual verdict about the event depicted.
- Use measured real-image false positives and generated-image recall, with explicit uncertainty and separate development/final datasets. Do not loosen our acceptance gate after a candidate fails.
- Preserve the original file and let users inspect source links/context. A SHA-256 fingerprint identifies file bytes; it does not authenticate a scene.
- Run one justified compact Community Forensics candidate under the existing gate. Do not download its full training dataset or train a new model without a concrete scope/data plan.
- A passing local benchmark would still require current independent-domain validation and an actual browser/runtime test. No paid service, hosted deployment, automatic external media upload or production integration follows from these papers.

## Remaining evidence gaps

Our GenImage-derived samples use a third-party split and viewer bytes, not a certified original independent benchmark. Publisher training overlap is unknown. Face-swap and temporal-video validation are outstanding. These limitations must remain visible even if the next candidate scores well. The frozen 400-image set must only be opened after the regression gate passes; it must not become another model-selection set.

## Evaluation outcome — 2026-11-29

Community Forensics 224 failed the regression recall gate. Its official 384 variant passed regression and the reserved 400-image set (75% generated recall, 0/200 real false positives), but recall fell to 42%, 22% and 36% under JPEG compression, resizing and screenshot-style transformation. It was not integrated. The previously reserved final set is now consumed; future model selection needs a new independent holdout. See community/RESULTS.md for counts and limitations.

The implemented improvement is local image evidence review: preview, dimensions and SHA-256, explicitly without an authenticity verdict. C2PA signature validation and robust image/video prediction remain unimplemented. Claim verification and evidence storage remain available. Hosting readiness for reliable general media prediction is not established.
