# Local video pilot
Before scoring, lock 40 distinct MSVD sources and 20 clips each of Sora and Veo 3 in clips.json (ComGenVid, stratified sample, up to 2.5 MB each). Check exact file duplicates. Separately report the first 12 MSVD, 6 Sora and 6 Veo by numeric ID re-encoded as H.264 CRF 32 at 360 px short side, and the two local examples. Counts refer to videos, never frames. No threshold fitting.

Compare DavidDoan VideoMAE (16 evenly spaced frames, published processor, AI probability >0.5) and GPTTrace v8 browser graph (published middle-window sampler, median logit >2.0797 served, >-0.0452 balanced diagnostic). Frontier on 5 sampled frames is an image-only baseline using its locked thresholds on the median, with abstentions separate. Report false alarms, hits by generator, misses, decode failures and median runtime. A negative prediction does not authenticate a video.

Pilot minimum for further validation: at most 2/40 false alarms and at least 16/20 hits per generator, with at most 1/12 false alarms and at least 5/6 hits per generator after recompression. Require a separate modern camera and social-video holdout and viable free-tier runtime before deployment. No link integration here.

Additional stress test, chosen before scoring these pairs: 12 pairs from RealOrFake (two per category, fixed seed). Compare real clips with AI continuations that contain real footage. Report separately from full generation.
