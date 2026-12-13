# Video benchmark protocol — 2026-11-29

Use the configured VideoMAE-large model at pinned revision 2cbeca77c171af587f215a7d262ab6c47cbcea17, with its supplied processor and explicit deepfake/real labels. Run locally, without paid API inference or enabling production screening.

Evaluate all 40 frozen RTFS clips. First measure the installed pipeline's default: the first 32 consecutive frames. Also run a predeclared whole-span diagnostic using the same 32-frame model and a fixed per-file integer sampling rate max(1, total_frames // 32). This changes temporal spacing and is not a replacement for validated full-video inference. Report both separately; do not select a better-looking mode after inspecting scores or fuse them.

Fixed diagnostic cutoff 0.5, no threshold training on these clips. Report real false positives, fake recall, unavailable results, runtime, peak process RSS and generator/pair breakdowns. Provisional gate for each mode: <=1/20 real false positives and >=14/20 fakes detected, with all files successfully assessed. Small paired convenience sample and unknown training overlap prevent broad accuracy claims even if it passes. Low fake scores do not establish real media; public verdicts remain uncertain/unavailable.

Source data are size-filtered, not a representative sample. No speech labels are available and these videos do not establish audio-cloning performance. Do not turn container metadata or decoder success into an authenticity result.
