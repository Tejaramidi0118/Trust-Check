# TrustCheck ZeroGPU pilot

Published on [ZeroGPU](https://huggingface.co/spaces/TejaRamidi/trustcheck-screening-pilot) on 13 December 2026. The TrustCheck website remains undeployed. See [live results](LIVE.md). The following local notes describe the pre-publication tests.

## Scope and constraints

Use one personal [ZeroGPU Space](https://huggingface.co/docs/hub/spaces-zerogpu) only after approval and confirmation of free eligibility. No paid hardware, upgraded plan, top-up, hosted inference provider, public tunnel or paid retry. Stop if the dashboard offers only paid hardware or free quota runs out. The account API confirmed a free plan but did not establish email verification or Space creation permission.

Only the seven files listed in manifest.sha256 under space/ are candidates for upload. Exclude the parent directory, credentials, weights, test fixtures, logs and macOS metadata. The service checks the two public checkpoint hashes. No token is embedded or needed to download the public weights. The Gradio SDK on Spaces supplies the spaces module. Duration requests of 10 and 30 seconds are provisional GPU limits. Decoding and file checks happen before GPU allocation.

## Tests

The initial run used Python 3.11 and PyTorch 2.7.1 on Apple Silicon. The local target uses Python 3.12, PyTorch 2.8.0, Gradio 6.33.0 and the dependencies in space/requirements.txt. Actual NVIDIA execution, hosted package resolution, queue delay, quota consumption, data retention and cross-user behavior are unverified. Gradio may cache uploads temporarily. The public pilot must use non-sensitive test files.

The first PyTorch 2.8 MPS probe returned +3.614 instead of −3.553. CPU matched. The model rejected inference. Making transposed weights and attention inputs contiguous restored agreement. The original 0.01 tolerance remains enforced. The CPU API test was before the layout fix and the MPS API test after it.

Run from this directory using the local evaluation caches. The local harness bypasses the ZeroGPU scheduler and loads hash-verified checkpoints from disk. The API test runs a temporary loopback-only server.
 
```sh
export GRADIO_ANALYTICS_ENABLED=False HF_HUB_OFFLINE=1
python test_rules.py
python test_models.py > target.log
python test_api.py > api-mps.log 2>&1
python check_results.py
shasum -a 256 -c manifest.sha256
```

The comparison script also needs the initial local.log and CPU api.log. The image sample reuses four folder files and eight per class from each of ForenRoute, AI2K and the web sample. Video includes a recompressed duplicate. These are regression checks. No estimate of accuracy on unseen uploads is implied. Video sampling by frame index can differ from browser timestamps on variable frame-rate inputs.

## Original pilot plan

After approval, check eligibility and visibility before creating a free ZeroGPU pilot. Run public benchmark fixtures through both endpoints. Compare predictions, queue time, cold and warm latency, and GPU allowance remaining. Reject mismatched outputs. Keep the website disconnected until the results are reviewed.

## Local outcome

All 60 labels matched the first run. On compressed Veo the flagged count changed from 0 to 3 of 16 between stacks, with both results inconclusive. The cause is unresolved. Verify decoded frame hashes and logits before relying on cross-platform percentages.

Of 26 AI images, 20 were called AI, three real and three inconclusive. Of 26 real images, 17 were called real, two AI and seven inconclusive. All three real clips had no strong signal. Three AI originals were flagged, the compressed Veo clip was inconclusive, and the mixed clip was missed. Replaying 48 saved examples reproduced the UI outcome counts. Both local API runs returned four image results and two video results and rejected two malformed uploads. Both servers closed.

Preprocessing check — the normalized 16-frame input hashes differed between OpenCV 5.1 and 4.12 on compressed Veo. The difference starts before inference. The candidate pins OpenCV 4.12. Cross-platform parity is still unverified.

## Local TrustCheck integration

See [UI test results](TRUSTCHECK_UI.md) for the later local integration. The website remains undeployed.
