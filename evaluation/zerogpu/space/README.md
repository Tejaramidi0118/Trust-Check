---
title: TrustCheck screening pilot
emoji: 🔍
colorFrom: blue
colorTo: indigo
sdk: gradio
sdk_version: 6.33.0
python_version: "3.12"
app_file: app.py
models:
  - Thermostatic/community-forensics-frontier-detector-2026-08
  - nakas/gpttrace-video-v8
---

# TrustCheck screening pilot

Experimental image and video checks for non-sensitive test media. A file is uploaded to the host when selected. Gradio periodically cleans temporary files. Avoid personal or confidential media. No application database, link downloader or paid inference fallback is configured.

- **Images** use [Frontier](https://huggingface.co/Thermostatic/community-forensics-frontier-detector-2026-08) by Thermostatic, MIT. The model uses a center crop. Two frozen score cutoffs leave a middle range inconclusive. Photographs may be flagged and AI images missed.
- **Videos** use [GPTTrace v8](https://huggingface.co/nakas/gpttrace-video-v8) by nakas. The frame graph was adapted to batched PyTorch in gpttrace.py and sampled at 16 evenly spaced frame indices. The adaptation is shared under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). No audio is assessed. Partial edits may be missed. Percentages measure sampled frames above the cutoff.

This pilot requires ZeroGPU. Public weights are fetched at pinned revisions and checked by SHA-256. The two queued endpoints are /screen_image and /screen_video. Neither result establishes authenticity.
