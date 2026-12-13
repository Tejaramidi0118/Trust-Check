# Mixed video check

## Earlier diagnostic videos

| Method | AI continuations detected | Real clips falsely flagged |
|---|---:|---:|
| Whole median | 2/12 | 2/12 |
| Highest quarter median | 5/12 | 5/12 |

## New matched pairs

| Method | AI continuations detected | Real clips falsely flagged |
|---|---:|---:|
| Whole median | 5/24 | 1/24 |
| Highest quarter median | 8/24 | 6/24 |
| Change | 15/24 | 3/24 |
| Spectral | 14/24 | 6/24 |

## Additional holdout for spectral changes

| Method | AI continuations detected | Real clips falsely flagged |
|---|---:|---:|
| Spectral | 26/40 | 5/40 |

## Other real footage

- Change false flags on MSVD: 6/40
- Spectral false flags on MSVD: 10/40

## Decision

Hold automatic link screening. None of the methods met the criteria in [MIXED_PLAN.md](MIXED_PLAN.md). Splitting into quarters caught three additional mixed clips but produced five additional false alarms on 24 real videos. The texture-change detector had the best tradeoff on that set, yet missed nine mixed clips and falsely flagged three genuine ones. The separate 40-pair challenge was used only for the spectral model. These findings apply to Cosmos continuations, not every editing method. There is no evidence that a negative output proves the whole clip authentic.

## Chrome on Apple Silicon

[WebGPU log](browser-results.txt) and [WebAssembly log](browser-wasm.txt) record ONNX Runtime Web 1.31.1. The published reference logit was −3.55314374. Both probes matched within 0.000002. The 634 MB graph took 7.4 seconds to load from loopback on WebGPU. Under concurrent local evaluation, median inference including video decoding was 17.7 seconds per clip. WebGPU flagged the local asteroid, Sora and Veo examples and left both real examples unflagged. It missed the mixed example. The first CPU fallback video had not completed after five minutes of total runtime, so testing stopped. The six WebGPU examples check execution, not generalization. No third-party platform media retrieval or public deployment was enabled.

The test used different sampling from the earlier center-window pilot. No score thresholds were tuned on these results. Mixed detection requires separate validation on other generators, ordinary edits, compressed social footage and changes at different positions. Keep caption evidence separate from media screening.

## Later experimental UI integration

After approval for experimental use, local link and video screening was enabled separately. The UI groups the sixteen samples conservatively instead of treating any single positive quarter as a verdict. Replaying the existing 24 paired examples through the UI rule yielded 5 strong signals, 7 inconclusive and 12 with no strong signals on AI continuations. The 24 genuine examples yielded 1 strong signal, 6 inconclusive and 17 with no strong signals. These are reused offline scores, not independent validation or measurements of browser decoding. Run `node evaluation/video/check-ui.mjs` from the root with Node 24 to reproduce. The percentage only describes the sampled frames.
