# Image retraining and locked evaluation

**Decision — keep public screening disabled.** The new classifier improved compressed-image recall on ForenRoute but missed the release criteria on a separate source. The original detector, previous adaptation, and new head were evaluated on identical inputs. No application model was changed.

## Protocol

The frozen Community Forensics 384 backbone uses the revision and digest in ../candidate.json. Only a linear classification head was trained. The 800 existing GenImage examples each contributed their cached original, JPEG40, resize128 and screenshot views. Another 120 previously evaluated ForenRoute images supplied six views each (original, JPEG40, resize256, resize256 followed by JPEG65, JPEG75, JPEG28). All transformations were applied to both classes. Training used 920 originals and 3,920 views. Development used 400 other GenImage and 120 other ForenRoute originals. No user examples were used to train or select the threshold.

Nine training settings varied loss weighting and update count. Each cutoff targeted at most 3% real-image flags per development view. The winning head maximized minimum plus mean development recall. See locked.json for the frozen cutoff, settings and weight digest. The local weights are in the ignored evaluation/readiness/model-cache/reliability/diverse-head.safetensors file. Scores are model signals, not probabilities of authenticity.

The two reserved samples were [ForenRoute](https://huggingface.co/datasets/broken-ice/ForenRoute-Data) (100 per class, new images from a familiar distribution) and [AI vs Real 2K](https://huggingface.co/datasets/eddyfox8812/ai-vs-real-2k-images) (80 per class, separate test split). File sizes and minimum resolutions affected sampling. Each image was SHA-256 checked. A 256-bit difference-hash check found no matches within 12 bits among new examples or against 1,840 prior images. This cannot establish complete independence from backbone training or rule out related content. AI2K labels come from its metadata, with limited provenance. Its AI images are all square 1024px and real image dimensions vary. Short-edge resizing may upscale small inputs.

## Results

Each cell shows generated images flagged / real images falsely flagged, in counts. Thresholds were fixed before test scoring. Each condition requires at least 70% generated recall and at most 5% real false flags on both sets. Repeated views do not count as independent examples.

| Dataset and view | Original | Previous adaptation | New head |
|---|---:|---:|---:|
| ForenRoute original | 88 / 0 | 91 / 8 | 96 / 2 |
| ForenRoute JPEG40 | 55 / 0 | 72 / 0 | 84 / 1 |
| ForenRoute resized | 87 / 2 | 98 / 18 | 96 / 2 |
| ForenRoute resized + JPEG65 | 22 / 0 | 57 / 11 | 71 / 5 |
| AI2K original | 41 / 8 | 70 / 16 | 67 / 16 |
| AI2K JPEG40 | 28 / 0 | 61 / 5 | 61 / 6 |
| AI2K resized | 35 / 9 | 74 / 17 | 62 / 14 |
| AI2K resized + JPEG65 | 9 / 4 | 39 / 11 | 53 / 11 |

On AI2K, 15 of 16 false flags on originals were among 50 real images whose shorter side was at least 384 pixels. A minimum size filter alone does not solve this issue. The next training cycle should target varied, provenance-verified real photos and matched synthetic subjects, then use another unseen source. Both evaluation samples are now consumed.

The four folder images are recurring regression examples with filename labels. The new head flagged lionai.jpg and lionreal.jpeg. It left ai.jpeg and real.jpeg inconclusive. The new head resolved the previous false flag on real.jpeg but still missed ai.jpeg and falsely flagged lionreal.jpeg according to those labels.

## Reproduction

Use the project backend environment for ../reserve_diverse.py and reserve_external.py and the isolated Python environment from ../../community/README.md for features.py, train.py, test_locked.py and check_overlap.py. Existing GenImage feature caches from ../train_image_head.py and the two prior ForenRoute samples are required. Run in that order in a separate copy for reproduction. test_locked.py refuses to overwrite results. The manifests pin dataset revisions. Keep image bytes and weights out of deployment.
