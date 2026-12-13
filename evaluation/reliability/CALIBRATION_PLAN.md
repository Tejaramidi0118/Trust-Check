# Follow-up calibration experiment — 2026-11-29

The previous fixed-0.5 adaptation failed; its result is not revised. This new experiment freezes the trained weights and uses the already-consumed 400 development images solely to select one more conservative threshold. No claim that development is independent validation.

Select the lowest threshold from 0.50 to 0.99 in increments of 0.01 that achieves BOTH generated recall >=70% and a Wilson 95% upper bound on real false-positive rate <=5%, separately in all four development conditions. If none qualifies, stop. No retraining, per-transformation thresholds, or threshold search on final outcomes.

If selected, score the 400 previously reserved final IDs once, under the same four transformations. Final gate: observed real FPR <=5% and generated recall >=70% for each condition, with uncertainty intervals reported. A pass only supports this GenImage-viewer domain, not unrestricted image authenticity, face swaps, speech or video. Below-threshold scores mean inconclusive, never real. No automatic deployment or media enablement.
