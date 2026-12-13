# Frontier three-way evaluation

The lower and upper raw-logit cutoffs are -2.726965 and 3.389213. Boundary ties are inconclusive. These are decision thresholds, not calibrated probabilities.

Cutoffs were selected on 359 previously scored images. Each cutoff allows at most 4% opposite-class decisions within each calibration source, view and class. The middle region abstains. The locked fresh evaluation excluded 0 possible duplicates before scoring.

Each triplet gives counts in the order **Likely real / Inconclusive / Likely AI**. AI recall and real correct rate use every example of that class. Specificity includes abstentions. The default column shows AI hits and real false flags at Frontier’s original threshold on exactly these images.

| Source | View | Real inputs | AI inputs | Real correct | Specificity | AI recall | Default hits / false flags |
|---|---|---|---|---|---|---|---|
| forenroute | Original | 78 / 21 / 1 | 0 / 4 / 96 | 78.0% | 99.0% | 96.0% | 98 / 6 |
| forenroute | JPEG 40 | 78 / 21 / 1 | 1 / 10 / 89 | 78.0% | 99.0% | 89.0% | 94 / 6 |
| forenroute | Resize 256 | 82 / 18 / 0 | 1 / 6 / 93 | 82.0% | 100.0% | 93.0% | 96 / 4 |
| forenroute | Resize + JPEG 65 | 85 / 15 / 0 | 1 / 25 / 74 | 85.0% | 100.0% | 74.0% | 89 / 1 |
| ai2k | Original | 24 / 3 / 3 | 0 / 0 / 30 | 80.0% | 90.0% | 100.0% | 30 / 3 |
| ai2k | JPEG 40 | 25 / 3 / 2 | 0 / 0 / 30 | 83.3% | 93.3% | 100.0% | 30 / 2 |
| ai2k | Resize 256 | 25 / 4 / 1 | 0 / 0 / 30 | 83.3% | 96.7% | 100.0% | 30 / 1 |
| ai2k | Resize + JPEG 65 | 25 / 4 / 1 | 0 / 1 / 29 | 83.3% | 96.7% | 96.7% | 30 / 1 |
| combined | Original | 102 / 24 / 4 | 0 / 4 / 126 | 78.5% | 96.9% | 96.9% | 128 / 9 |
| combined | JPEG 40 | 103 / 24 / 3 | 1 / 10 / 119 | 79.2% | 97.7% | 91.5% | 124 / 8 |
| combined | Resize 256 | 107 / 22 / 1 | 1 / 6 / 123 | 82.3% | 99.2% | 94.6% | 126 / 5 |
| combined | Resize + JPEG 65 | 110 / 19 / 1 | 1 / 26 / 103 | 84.6% | 99.2% | 79.2% | 119 / 2 |
| web | Original | 49 / 29 / 2 | 24 / 19 / 37 | 61.3% | 97.5% | 46.2% | 38 / 10 |
| web | JPEG 40 | 48 / 28 / 4 | 22 / 23 / 35 | 60.0% | 95.0% | 43.8% | 39 / 9 |
| web | Resize 256 | 61 / 18 / 1 | 34 / 18 / 28 | 76.2% | 98.8% | 35.0% | 35 / 6 |
| web | Resize + JPEG 65 | 54 / 24 / 2 | 29 / 30 / 21 | 67.5% | 97.5% | 26.2% | 33 / 6 |

## Project examples

Filename labels only. Excluded from calibration and benchmark totals.

| File | Original | JPEG 40 | Resize 256 | Resize + JPEG 65 |
|---|---|---|---|---|
| ai.jpeg | Inconclusive | Inconclusive | Likely real | Likely real |
| lionai.jpg | Likely AI | Likely AI | Likely AI | Likely AI |
| lionreal.jpeg | Likely AI | Likely AI | Likely AI | Likely AI |
| real.jpeg | Inconclusive | Inconclusive | Inconclusive | Likely real |

## Scope

Combined includes only ForenRoute and AI2K. These are new samples from previously used distributions. The separate LuckyCow stress test uses web search labels inferred from dates and keywords. Agreement with those labels does not establish actual provenance. The views are repeated measurements. File hashes and a 256-bit difference hash with maximum distance 12 check overlap against the local comparison history. Upstream model training overlap is unknown. This evaluates synthesis signals only. A low score cannot certify an image as unedited.
