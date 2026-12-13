# TrustCheck AI model and hosting evaluation

13 December 2026 · Local experiments only · No production model change

**Decision — hold deployment.** Keep image screening optional and video experimental. A negative video result cannot establish authenticity. Do not automatically download a model when opening the dashboard or pasting a link. Keep claim evidence available independently.

## Frontier image screening

The following counts use the frozen three-way cutoffs and original Python preprocessing with the 43.8 MB half-weight model. Each triplet lists **likely AI / likely real / inconclusive**. An inconclusive result counts as neither a correct classification nor an incorrect one.

| Input | AI images | Real images |
|---|---:|---:|
| ForenRoute and AI2K originals | 126 / 0 / 4 | 4 / 102 / 24 |
| Same images saved as JPEG quality 40 | 119 / 1 / 10 | 3 / 103 / 24 |
| Web sample | 37 / 24 / 19 | 1 / 49 / 30 |
| Local testing folder | 1 / 0 / 1 | 1 / 0 / 1 |

These are reused samples with existing labels. Compression variants are paired observations. The four folder examples are diagnostic only. On web images, 24 of 80 AI examples were classified as likely real. Reducing model size does not solve this weakness.

| ONNX variant | MB | CPU median including preprocessing | Peak RSS MiB | Changed labels vs saved baseline out of 684 | Chrome WebGPU median | Chrome WASM median |
|---|---:|---:|---:|---:|---:|---:|
| FP32 | 87.3 | 64 ms | 439 | 0 | 30 ms | — |
| Half weights | 43.8 | 71 ms | 408 | 1 | 30 ms | 762 ms |
| Dynamic INT8 | 23.8 | 57 ms | 357 | 13 | 657 ms | 763 ms |

Half weights changed one web false alarm to inconclusive. Dynamic INT8 raised false flags on original real images from four to five. Chrome used 32 balanced reference cases plus four folder files, native canvas resizing, and ONNX Runtime Web 1.31.1. FP32 and half weights each differed from Python on one label. These medians include decoding after fetching the image and exclude model loading. WebGPU was requested with a hardware adapter. Some operations can run on CPU.

The current PyTorch path took 172 ms median on 20 samples with 498 MiB process peak including benchmark imports. A separate FastAPI import plus FP32 ONNX trial on 260 originals peaked at 338 MiB and used 123 ms median CPU time. Both are local macOS estimates. No concurrent uploads, large-image stress test or actual cloud instance was used.

## GPTTrace video screening

| Frame model | MB | Local CPU median for two clips | Peak RSS MiB for two clips | Chrome WebGPU real / AI |
|---|---:|---:|---:|---:|
| Original | 634 | 20.9 s | 2445 | 8.3 / 9.0 s |
| Dynamic INT8 | 332.5 | 15.2 s | 996 | Failed probe tolerance, timed out |
| Weight-only INT8 | 332.7 | 41.3 s | 1246 | 9.2 / 9.9 s |

CPU used two threads, a central 16-frame window and a median cutoff of 2.0797. On 16 clips dynamic INT8 reproduced all baseline threshold decisions, including errors. It flagged 5 of 8 synthetic or mixed examples and 1 of 8 genuine ones. The compressed Veo example and two mixed examples were missed. Median processing took 17.6 seconds. These samples include recompressions and are too small to estimate deployment accuracy.

Chrome used 16 evenly spaced samples per clip excluding model setup and file transfer. Original and weight-only models flagged 0 of 16 real frames and 16 of 16 synthetic frames on the two local examples. The weight-only probe differed from the published value by 0.00073. Dynamic INT8 differed by 0.02666, above the 0.01 limit. Its first frame took 13.3 seconds and no clip completed within the 155-second harness budget. The [earlier WASM trial](../video/MIXED_RESULTS.md) did not complete the first original-model clip in five minutes.

The [UI rule replay](../video/check-ui.mjs) gave strong / inconclusive / no strong signal counts of 5 / 7 / 12 on 24 AI continuations and 1 / 6 / 17 on 24 genuine clips. This uses saved frame scores. Show percentages only as shares of sampled frames. Keep automatic link-based judgments off.

## First use and repeat visits

At a simulated 10 Mbps with 40 ms latency, Chrome took 59.0 seconds to initialize the half-weight image session including runtime assets. With private one-hour HTTP cache headers, the same browser context took 58.6 seconds initially and 58.5 seconds on a second navigation. This harness demonstrated no substantial repeat-load improvement. It did not test explicit persistent storage. Once loaded, repeated checks reused the session.

For video, the theoretical download minimum at that speed is 4 minutes 26 seconds for weight-only INT8 or 8 minutes 27 seconds for the original, excluding runtime assets. These are estimates. The browser video tests used loopback.

Next trial — load the half-weight image model only on request, show download size, progress and cancellation, and verify explicit local caching with actual network byte counts. Test an ordinary phone and a low-memory device. Retain an inconclusive outcome and validate on fresh web images before switching. Keep video manual and experimental until a smaller detector passes independent mixed-clip tests.

## Free hosting constraints

Provider checks covered eligibility and published terms only. No service was deployed, no payment method added and no user media sent to providers.

- [Render Free](https://render.com/docs/compute-plans) has 512 MB and 0.1 CPU. Video exceeded memory in every CPU configuration. A single serial image worker might fit, but large uploads and real latency remain unverified. Avoid serving weights through the app. Review [bandwidth and idle limits](https://render.com/docs/free) and prevent billable overages.
- [Hugging Face Spaces](https://huggingface.co/docs/hub/spaces-overview) requires a paid plan to create standard compute Spaces. [ZeroGPU](https://huggingface.co/docs/hub/spaces-zerogpu) is a possible queued Gradio pilot for eligible verified free accounts. Account age meets the minimum. Email eligibility and end-to-end compatibility remain unverified. Neither [Frontier](https://huggingface.co/Thermostatic/community-forensics-frontier-detector-2026-08) nor [GPTTrace](https://huggingface.co/nakas/gpttrace-video-v8) returned a hosted inference provider mapping.
- [AWS](https://aws.amazon.com/free/free-tier-faqs/) introductory credits expire. [Cloud Run](https://cloud.google.com/run/pricing) and [Modal](https://modal.com/pricing) have usage allowances with potential charges beyond them. [Sightengine](https://sightengine.com/faq/do-you-offer-a-free-trial) does not cover this video workflow for free. No paid fallback.

## Reproduction

Run from evaluation/hosting with the existing local evaluation datasets, saved checkpoints and Python environment. The CPU peak conversion uses macOS units. Use Node 24 with Chrome, playwright-core and onnxruntime-web available. Video CPU logs resume by filename, so archive prior logs before rerunning with changed weights.

```sh
python report.py
node ../video/check-ui.mjs
mkdir -p cache
python convert.py image
python half.py
python convert.py video
python convert.py weight
for model in image image-half image-int8; do python images.py "$model"; done
python app_memory.py
python reference.py image
for model in original int8 weight; do python cpu.py "$model"; done
for model in image image-half image-int8 video-original video-weight video-int8; do
  node browser.cjs "$model" webgpu > "$model-webgpu.jsonl"
done
for model in image-half image-int8; do node browser.cjs "$model" wasm > "$model-wasm.jsonl"; done
MBPS=10 REPEAT=1 node browser.cjs image-half webgpu > network-repeat.jsonl
```
