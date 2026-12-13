# ZeroGPU live tests · 13 December 2026

[Public pilot](https://huggingface.co/spaces/TejaRamidi/trustcheck-screening-pilot) · [Published revision](https://huggingface.co/spaces/TejaRamidi/trustcheck-screening-pilot/commit/dc0287e117542fcf057ccf208b57f591f096a01c)

Verified seven published files by SHA-256. The Space reported RUNNING on zero-a10g. The signed-in browser published the files because the project token lacks write permissions. No paid service was enabled. Exact remaining GPU quota was not measured. TrustCheck remains disconnected.

- Image checks took 2.88–6.11 seconds with a median of 3.67 seconds.
- Video checks took 3.12–7.66 seconds with a median of 5.38 seconds.

Timing includes upload, queue, processing and response through the authenticated Gradio client. It excludes client initialization. This small regression sample reuses public examples including one recompression. It cannot estimate general accuracy or guest throughput. Invalid JPEG and MP4 inputs were rejected before inference.

All 16 labels matched the local results. The compressed Veo sample had 0 flagged frames remotely versus 3 locally. Both were inconclusive. Frame counts are out of 16. One genuine image was flagged and the mixed continuation was missed. Treat results as experimental.

| Sample | Source label | Hosted result | Flagged frames | Seconds |
|---|---|---|---:|---:|
| forenroute-0-0 | Real | Likely real | — | 6.11 |
| forenroute-1-0 | AI | Likely AI | — | 3.69 |
| MSVD0 | Real | No strong AI-generation signals | 0 | 6.8 |
| Sora0 | AI | Strong AI-generation signals | 16 | 5.12 |
| forenroute-0-1 | Real | Inconclusive | — | 4.81 |
| forenroute-1-1 | AI | Inconclusive | — | 3.28 |
| low-VEO30 | AI | Inconclusive | 0 | 3.12 |
| fake10 | Mixed | No strong AI-generation signals | 0 | 3.39 |
| ai2k-0-0 | Real | Likely real | — | 2.88 |
| ai2k-1-0 | AI | Likely AI | — | 5.83 |
| ai2k-0-1 | Real | Likely real | — | 3.43 |
| ai2k-1-1 | AI | Likely AI | — | 3.15 |
| ai2k-0-2 | Real | Likely AI | — | 4.41 |
| ai2k-1-2 | AI | Likely AI | — | 3.64 |
| VEO30 | AI | Strong AI-generation signals | 16 | 5.64 |
| real10 | Real | No strong AI-generation signals | 0 | 7.66 |
