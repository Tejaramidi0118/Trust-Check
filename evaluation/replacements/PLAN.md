# Frozen comparison protocol — 2026-11-29

Compare Ateeqq/ai-vs-human-image-detector (SigLIP) and Organika/sdxl-detector (Swin) against the existing detector on the 800-image GenImage regression set. Both use stock Transformers, pinned revisions and safetensors. No remote code, paid inference, training, or app integration.

Select at the fixed 0.5 boundary by lowest real false-positive rate among candidates with fake recall >=70%. A candidate must also achieve <=5% observed real false positives to advance as a potentially useful replacement. This is an engineering screening gate, not a statistical guarantee. If neither qualifies, do not integrate either. Report 0.85 high-score outcomes separately, without adjusting thresholds after seeing results.

Before inspecting candidate results, reserve 400 disjoint viewer examples (200 real, 25 from each generator) using seed 20261130 from cached source windows. These rows were not in the previous 800-image evaluation. They are held out from our candidate selection, but publisher training overlap remains unknown. Freeze IDs/hashes before evaluation; only evaluate the selected candidate. Existing 800 remain regression/selection data, never call them an untouched final test.

Evaluate the finalist on paired JPEG compression, resize and screenshot-style rendering of a fixed balanced subset, reporting them as transformations rather than independent examples. General image models do not establish face-manipulation accuracy. A separately labeled face-manipulation benchmark is required before enabling that feature.

Ateeqq license metadata Apache-2.0; card warns about overfitting. Organika license metadata CC-BY-NC-3.0; noncommercial evaluation/demo only, subject to full terms review before deployment. Neither a model-card score nor listing an inference provider proves free hosting availability.
