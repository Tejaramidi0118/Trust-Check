# Local video pilot results

## Frontier image baseline

| Set | Source | AI flag | Negative | Uncertain | Total |
|---|---|---:|---:|---:|---:|
| local | synthetic-example | 1 | 0 | 0 | 1 |
| local | real-example | 0 | 0 | 1 | 1 |
| original | MSVD | 1 | 28 | 11 | 40 |
| original | VEO3 | 15 | 1 | 4 | 20 |
| original | Sora | 15 | 1 | 4 | 20 |
| compressed | MSVD | 0 | 5 | 7 | 12 |
| compressed | Sora | 2 | 0 | 4 | 6 |
| compressed | VEO3 | 0 | 0 | 6 | 6 |
| paired | Cosmos | 0 | 10 | 2 | 12 |
| paired | Golden | 1 | 7 | 4 | 12 |

- original AUC 0.963
- False flags 1/40 (95% Wilson interval 0.4%–12.9%)
- AI detection 30/40 (95% Wilson interval 59.8%–85.8%)
- compressed AUC 0.715
- paired AUC 0.285
- Median local wall time 0.26 s per clip including decoding, excluding initialization. Peak process RSS 572 MiB on macOS.

## VideoMAE

| Set | Source | AI flag | Negative | Uncertain | Total |
|---|---|---:|---:|---:|---:|
| local | synthetic-example | 1 | 0 | 0 | 1 |
| local | real-example | 1 | 0 | 0 | 1 |
| original | MSVD | 40 | 0 | 0 | 40 |
| original | VEO3 | 20 | 0 | 0 | 20 |
| original | Sora | 20 | 0 | 0 | 20 |
| compressed | MSVD | 12 | 0 | 0 | 12 |
| compressed | Sora | 6 | 0 | 0 | 6 |
| compressed | VEO3 | 6 | 0 | 0 | 6 |
| paired | Cosmos | 12 | 0 | 0 | 12 |
| paired | Golden | 12 | 0 | 0 | 12 |

- original AUC 0.578
- False flags 40/40 (95% Wilson interval 91.2%–100.0%)
- AI detection 40/40 (95% Wilson interval 91.2%–100.0%)
- compressed AUC 0.653
- paired AUC 0.444
- Median local wall time 0.45 s per clip including decoding, excluding initialization. Peak process RSS 1039 MiB on macOS.

## GPTTrace v8 served

| Set | Source | AI flag | Negative | Uncertain | Total |
|---|---|---:|---:|---:|---:|
| local | synthetic-example | 1 | 0 | 0 | 1 |
| local | real-example | 0 | 1 | 0 | 1 |
| original | MSVD | 0 | 40 | 0 | 40 |
| original | VEO3 | 18 | 2 | 0 | 20 |
| original | Sora | 20 | 0 | 0 | 20 |
| compressed | MSVD | 0 | 12 | 0 | 12 |
| compressed | Sora | 6 | 0 | 0 | 6 |
| compressed | VEO3 | 5 | 1 | 0 | 6 |
| paired | Cosmos | 3 | 9 | 0 | 12 |
| paired | Golden | 1 | 11 | 0 | 12 |

- original AUC 0.980
- False flags 0/40 (95% Wilson interval 0.0%–8.8%)
- AI detection 38/40 (95% Wilson interval 83.5%–98.6%)
- compressed AUC 1.000
- paired AUC 0.521
- Median local wall time 7.14 s per clip including decoding, excluding initialization. Peak process RSS 1425 MiB on macOS.

## GPTTrace v8 balanced

| Set | Source | AI flag | Negative | Uncertain | Total |
|---|---|---:|---:|---:|---:|
| local | synthetic-example | 1 | 0 | 0 | 1 |
| local | real-example | 0 | 1 | 0 | 1 |
| original | MSVD | 4 | 36 | 0 | 40 |
| original | VEO3 | 19 | 1 | 0 | 20 |
| original | Sora | 20 | 0 | 0 | 20 |
| compressed | MSVD | 2 | 10 | 0 | 12 |
| compressed | Sora | 6 | 0 | 0 | 6 |
| compressed | VEO3 | 6 | 0 | 0 | 6 |
| paired | Cosmos | 3 | 9 | 0 | 12 |
| paired | Golden | 4 | 8 | 0 | 12 |

- original AUC 0.980
- False flags 4/40 (95% Wilson interval 4.0%–23.1%)
- AI detection 39/40 (95% Wilson interval 87.1%–99.6%)
- compressed AUC 1.000
- paired AUC 0.521
- Median local wall time 7.14 s per clip including decoding, excluding initialization. Peak process RSS 1425 MiB on macOS.

