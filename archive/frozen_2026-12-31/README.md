# Frozen study, archived 31 December 2026

An untouched copy of the code, protocol, limits, results and paper draft before the first-trip analysis was added. **Do not edit or write here.** `SHA256SUMS` lists every file except itself and this note.

| Item | Value |
|---|---|
| Repository commit under the copy | `fb8228bd44f81f56d90d9888805a77642f90c4cf` (protocol, model and limits, frozen before the test) |
| Changes to `sim/dynamic.py` after that commit | Added the `hot` repeat and a clearer label in the TU Graz check. The test rules, seeds and limits did not change |
| Seeds | 100 (200 calibration pumps), 200 (400 test pumps), 7 (resampling), all set in `sim/dynamic.py` |
| Limits | `results/limits.csv`, full precision |
| Python | 3.12.10, Windows x64 |
| Packages | numpy 2.5.4, pandas 3.0.6, scipy 1.17.1, matplotlib 3.10.8 |

`results/dynamic_runs.csv` rounds the ratios to four decimals, so rescoring it does not reproduce every decision. Use `results/exact_runs.csv` in the project instead.

Check the copy from this folder with `sha256sum -c SHA256SUMS`.
