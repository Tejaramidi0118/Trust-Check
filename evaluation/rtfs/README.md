# Small ungated video benchmark — 2026-11-29

Successfully prepared **40 clips: 20 original and 20 face-swapped**, totaling **31.78 MiB**. All 40 passed ffprobe validation and actual first-frame FFmpeg decoding. This verifies media availability/decoding, not prediction accuracy.

Source: [RTFS-10K](https://huggingface.co/datasets/kontur-ai/rtfs-10k), published by kontur-ai. Pinned revision: `83063ae33220e8da968587d4365bd986c7005835`. Dataset card license: CC BY-SA 4.0. Source links, hashes, pair IDs, durations and stream properties are retained in manifest.json; public source metadata is kept with the downloaded files. Do not redistribute without following attribution/share-alike obligations.

Sampling: seeded selection of 20 unique original YouTube IDs, each paired with one successful generated face swap; 10 inswapper and 10 uniface examples. Original-file metadata filtered to <=2 MiB. This small size-filtered paired sample is not a representative population benchmark or independent 40-person sample. No training occurred. Do not derive audio labels from visual manipulation labels.

Downloads were bounded to 150 MiB of payload per run and 10 MiB per clip. Files reside under ignored evaluation/readiness/data/rtfs. This avoids downloading the 20.3 GB dataset or bypassing any gated access.

## Prediction-test status — updated

The user approved the separate 1.22 GB model download. It is now cached, hash-verified and tested on all 40 clips in two predeclared sampling modes. Both detected only 3/20 fakes and failed the acceptance criteria. See [RESULTS.md](RESULTS.md) for complete results and limitations. Production screening remains disabled. The earlier download-size restriction has not been treated as approval for any other large models.

Reproduce media preparation from the app root: `backend/.venv/bin/python evaluation/rtfs/prepare.py`. Existing files are reused and the selected pairs are frozen in selection.json. FFmpeg/ffprobe are required. No production code or hosting settings were changed.
