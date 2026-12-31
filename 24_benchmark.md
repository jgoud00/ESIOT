# Phase 11 | The wider benchmark

**Simulation only. No real pump was tested.** Code: [benchmark.py](sim/benchmark.py).

The [frozen test](16_results.md) compared six signals on recorded runs. Here each method switches its own pump, on the [fuller model](17_physical_model.md), with the same runs for every method. The two studies are kept apart.

| Arm | What it uses |
|---|---|
| B0 | Fixed current limit |
| B3 | Current adjusted for voltage, rules only |
| B4 | B3 plus the [fault naming](22_diagnosis.md) as advice. This was the original proposal |
| BP | Fixed power limit |
| BP+ | Power limit set for each pump, with the [improved rules](21_improvements.md) |

**Not run:** B1 (current scaled with voltage by a straight line) and B2 (power with two-out-of-three voting). Neither has a limit fixed beforehand. B3 is a stronger version of B1, and B2 uses the same signal as BP. The B5 variants without some inputs are in [diagnosis_inputs.csv](results/diagnosis_inputs.csv).

## Fixed before the run (31 December 2026)

- **Runs:** five seeds (2001 to 2005), each with 40 new pumps and 320 runs of 20 s: 160 healthy, 120 that lose water and 40 dry starts. 8,000 runs in all.
- **Limits:** taken from the earlier phases, unchanged.
- **Endpoints:** healthy runs stopped, dry runs caught, and stops before the water was lost. Rates are per run, not per hour: 160 healthy runs per seed are less than one pump-hour.
- **Differences** come with 95% ranges from redrawing whole pumps.
- **B4 is supported** if it stops at least 50% fewer healthy runs than B0, the range excludes zero and it catches at least 95% of dry runs.
- **Power is supported over current** if BP does the same against B3.
- Every seed is reported.

---

## Results

Tables: [every arm and seed](results/benchmark.csv), [differences](results/benchmark_pairs.csv), [every run](results/benchmark_runs.csv).

| Arm | Healthy runs stopped, of 800 | Stopped before the water was lost, of 600 | Dry runs caught, of 800 | 95% stopped within, after empty |
|---|---:|---:|---:|---:|
| B0 fixed current | 66.9% | 57.8% | 56.2% | 2.0 s |
| B3 adjusted current | 22.5% | 17.5% | 84.5% | 2.3 s |
| B4 adjusted current + advice | 22.5% | 17.5% | 84.5% | 2.3 s |
| BP fixed power | 0% | 0% | 97.1% | 2.5 s |
| **BP+ each pump's own power limit** | **0%** | **0%** | **100%** | **1.2 s** |

A run stopped before the water was lost does not count as caught. P1, P2 and P4 held on all 800,000 ticks.

| Claim | Observed | Verdict |
|---|---|---|
| **B4 is better than B0** | 66% fewer healthy runs stopped (44 points, 95% range 41 to 48), but only 84.5% of dry runs caught | **Not supported.** It needed 95% |
| **Power is better than current** (BP against B3) | No healthy run stopped (23 points fewer, 95% range 20 to 25) and 97.1% caught | **Supported** |

## What this means

- **The original proposal, voltage-adjusted current with AI, is not good enough.** Adjusting for voltage helps a lot, but the pump is still stopped too often while it has water.
- **The AI advice changed nothing.** B4 and B3 made the same decision in every run.
- **Power wins with every seed.** The worst seed for fixed power still caught 93.8%. A limit for each pump caught every dry run with every seed.
- **0 of 800 is not "never".** With 200 pumps, the true share of pumps with a false stop could still be about 1.5%.
- **All of this rests on the assumed dry load.** A pump that draws more power when dry than assumed here would be missed.

**Flow range:** all healthy runs had 100 L/min or more. Below about 85 L/min, a limit set at 100 L/min can stop a healthy pump. It must be set at the lowest flow of the site ([check](21_improvements.md)).
