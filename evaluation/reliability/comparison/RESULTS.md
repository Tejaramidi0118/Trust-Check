# TrustCheck image detector comparison

Each entry shows AI images flagged and real images incorrectly flagged. A score below the threshold is inconclusive. Repeated transformations are paired observations. Passing requires at least 80% recall and strictly less than 5% false flags in every condition on both sources.

## forenroute

| Detector | Condition | AI detected | Real falsely flagged | Meets target |
|---|---|---|---|---|
| current | Original | 95/99 (96.0%) | 1/100 (1.0%) | Yes |
| current | JPEG 40 | 86/99 (86.9%) | 2/100 (2.0%) | Yes |
| current | Resize 256 | 95/99 (96.0%) | 0/100 (0.0%) | Yes |
| current | Resize 256 then JPEG 65 | 74/99 (74.7%) | 7/100 (7.0%) | No |
| frontier | Original | 95/99 (96.0%) | 10/100 (10.0%) | No |
| frontier | JPEG 40 | 94/99 (94.9%) | 12/100 (12.0%) | No |
| frontier | Resize 256 | 91/99 (91.9%) | 5/100 (5.0%) | No |
| frontier | Resize 256 then JPEG 65 | 83/99 (83.8%) | 4/100 (4.0%) | Yes |
| dda | Original | 86/99 (86.9%) | 5/100 (5.0%) | No |
| dda | JPEG 40 | 73/99 (73.7%) | 7/100 (7.0%) | No |
| dda | Resize 256 | 52/99 (52.5%) | 10/100 (10.0%) | No |
| dda | Resize 256 then JPEG 65 | 55/99 (55.6%) | 10/100 (10.0%) | No |
| majority | Original | 94/99 (94.9%) | 1/100 (1.0%) | Yes |
| majority | JPEG 40 | 88/99 (88.9%) | 3/100 (3.0%) | Yes |
| majority | Resize 256 | 91/99 (91.9%) | 2/100 (2.0%) | Yes |
| majority | Resize 256 then JPEG 65 | 75/99 (75.8%) | 3/100 (3.0%) | No |

## ai2k

| Detector | Condition | AI detected | Real falsely flagged | Meets target |
|---|---|---|---|---|
| current | Original | 63/80 (78.8%) | 12/80 (15.0%) | No |
| current | JPEG 40 | 54/80 (67.5%) | 3/80 (3.8%) | No |
| current | Resize 256 | 53/80 (66.2%) | 11/80 (13.8%) | No |
| current | Resize 256 then JPEG 65 | 41/80 (51.2%) | 8/80 (10.0%) | No |
| frontier | Original | 80/80 (100.0%) | 4/80 (5.0%) | No |
| frontier | JPEG 40 | 80/80 (100.0%) | 3/80 (3.8%) | Yes |
| frontier | Resize 256 | 75/80 (93.8%) | 3/80 (3.8%) | Yes |
| frontier | Resize 256 then JPEG 65 | 72/80 (90.0%) | 2/80 (2.5%) | Yes |
| dda | Original | 50/80 (62.5%) | 34/80 (42.5%) | No |
| dda | JPEG 40 | 33/80 (41.2%) | 28/80 (35.0%) | No |
| dda | Resize 256 | 9/80 (11.2%) | 27/80 (33.8%) | No |
| dda | Resize 256 then JPEG 65 | 20/80 (25.0%) | 37/80 (46.2%) | No |
| majority | Original | 72/80 (90.0%) | 10/80 (12.5%) | No |
| majority | JPEG 40 | 64/80 (80.0%) | 2/80 (2.5%) | Yes |
| majority | Resize 256 | 55/80 (68.8%) | 5/80 (6.2%) | No |
| majority | Resize 256 then JPEG 65 | 45/80 (56.2%) | 8/80 (10.0%) | No |

## folder

Expected labels are inferred from filenames. These four repeated smoke tests are excluded from benchmark totals.

| File | Current | Frontier | DDA |
|---|---|---|---|
| ai.jpeg | Inconclusive | Inconclusive | Inconclusive |
| lionai.jpg | Flagged | Flagged | Flagged |
| lionreal.jpeg | Flagged | Flagged | Flagged |
| real.jpeg | Inconclusive | Inconclusive | Inconclusive |

Majority is an exploratory two-of-three vote on the existing decisions. It was not trained or independently validated. See summary.json for Wilson intervals in percent and the separate score files for raw logits.
