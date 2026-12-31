# Phases 3–4 | Results of the time-based simulation

**31 December 2026 · Simulation only. No real pump was tested.** Rules: [test protocol](15_test_protocol.md). Draft paper: [Word file](paper/dry_run_paper.docx).

**Result:** all six methods caught over 95% of dry runs. Active power did this without a false trip in 4,000 healthy runs. Voltage-adjusted current still stopped 22% of healthy runs.

| Method | Limit | False trips | Missed dry runs | Median detection time |
|---|---:|---:|---:|---:|
| Fixed current | 0.990 | 71.4% | 2.1% | 1.1 s |
| Voltage-adjusted current | 0.870 | 22.2% | 2.5% | 1.3 s |
| Fixed power factor | 0.873 | 39.0% | 1.9% | 1.4 s |
| Voltage-adjusted power factor | 0.776 | 0.6% | 1.9% | 1.7 s |
| **Fixed power** | **0.545** | **0.0%** | **2.1%** | **1.9 s** |
| Voltage-adjusted power | 0.546 | 0.0% | 1.9% | 1.9 s |

[Full table with intervals](results/dynamic_test.csv) · [every run, rounded](results/dynamic_runs.csv) · [every run, full precision](results/exact_runs.csv)

## First trip only (added after the test)

The table above uses the frozen scoring, which ignores trips before water loss. A real controller stops at its first trip. This extra analysis replays the same runs and limits and labels that first trip ([rules](docs/scoring_amendment.md), [summary](results/first_trip_summary.csv)). For the 2,000 runs that lost water while running:

| Method | Stopped before water loss | Evidence from both sides | After water loss | No trip |
|---|---:|---:|---:|---:|
| Fixed current | 1,208 (60.4%) | 191 | 578 | 23 |
| Voltage-adjusted current | 341 (17.1%) | 84 | 1,518 | 57 |
| Fixed power factor | 562 (28.1%) | 132 | 1,265 | 41 |
| Voltage-adjusted power factor | 11 (0.6%) | 5 | 1,929 | 55 |
| **Fixed power** | **0** | **0** | **1,946** | **54** |
| Voltage-adjusted power | 0 | 0 | 1,954 | 46 |

- **The frozen scoring flatters current.** It counted 1,173 of the 1,208 early stops with fixed current, and 331 of the 341 with adjusted current, as caught dry runs.
- **False trips in healthy runs do not change**, because any trip there already counted. H1, H6 and H7 keep their verdicts under their original rules.
- In the 1,200 dry starts the methods missed 6 to 14 runs.

## Hypotheses

| ID | Comparison | Fewer false trips | 98.3% interval | Verdict |
|---|---|---:|---|---|
| H1 | Adjusted current vs fixed current | 69% | 67–71% | Supported in simulation |
| H6 (main) | Fixed power vs adjusted current | 100% (0 vs 888) | See note | Supported in simulation |
| H7 | Fixed power vs adjusted power factor | 100% (0 vs 24) | See note | Supported in simulation |

Note: with zero false trips the resampled interval collapses to 100%. Fixed power stopped 0 of 400 pumps in ten healthy runs each, so the honest upper limit is about 0.75% of pumps (3 / 400) under these simulated conditions.

Differences in percentage points, with 98.3% intervals: H1 49.2 fewer (47.0–51.3), H6 22.2 fewer (20.6–23.9), H7 0.6 fewer (0.3–0.9). [All paired differences](results/first_trip_paired.csv)

## Where each method fails

- **Adjusted current:** low water flow. It stopped 87% of healthy runs set to 150 L/min or less.
- **Fixed power factor:** high voltage. It stopped 83% of healthy runs with a set voltage above 1.10 of rated.
- **Power:** it missed 17% of dry runs when the dry load was above 45% of normal. It also stopped 61% of runs with the valve almost shut, where "dry run" is the wrong name. It never tripped on the partial blockage.
- **Three times the sensor error:** power had 1 false trip in 4,000 and missed 4.7%. Adjusted power factor had 3.4% false trips. [Table](results/dynamic_stress.csv)

## Model checks

| Check | Result |
|---|---|
| Against the separate steady-state solution | Within 0.4% |
| Time step four times smaller | Changes under 0.2% of rating after the first second and 0.43% within it ([details](18_numerical_checks.md)) |
| Catalogue point, 400 V and 300 L/min | 301 L/min at about 2,910 rpm |
| TU Graz 3.7 kW motor, no load, 0.85–1.09 of rated voltage | Current within 6.0%, power within 4.1%. Its parameters came partly from the same test, so this checks equations only |

The real TU Graz motor's unloaded current rose 71% over that voltage range. This measured effect is why current is unreliable.

## Heating (added after the test)

[Heating model](sim/thermal.py) · [table](results/thermal.csv) · [graph](results/thermal.png). The motor's losses warm its winding, a warmer winding has more resistance, and that changes speed, flow, current and losses. The frozen test above was not changed.

**All heat values are assumed** (weights, cooling, a 50–80 °C rise at rated load). None is published for this pump and no measured temperatures were available, so these temperatures are rough.

60 new virtual pumps, 45 °C day, 4 hours running, 2 hours off:

| Case | Typical winding temperature | Highest |
|---|---:|---:|
| Normal flow, rated voltage | 100 °C | 115 °C |
| Normal flow, 80% voltage | 106 °C | 123 °C |
| High flow, 115% voltage | 117 °C | 147 °C |
| Dry, rated voltage | 74 °C | 83 °C |

- **No motor passed the 155 °C limit of its insulation (class F).** The margin was smallest at high voltage.
- **A dry pump's motor runs cooler**, because its load is lower. Motor temperature is therefore a poor dry-run sign. The usual dry-run danger, the pump's seal, is not modelled.
- **The frozen test's warm range was too narrow.** It used up to 1.25 times cold resistance. This model reached 1.50. The same 9,600 runs were repeated up to 1.50 with the same limits: power had 1 false trip in 4,000 and missed 2.4%, adjusted power factor 0.4% and 2.4%, adjusted current 23.8% and 2.2%. The ranking did not change. [Table](results/dynamic_hot.csv)

Checks: heat in equals heat out plus heat stored within 1 J; long running at rated load gives the intended temperature rise within 0.5 °C; a hot motor matches the time-based model within 0.3%. Each heat step uses the settled motor, because heating takes minutes and settling takes under a second. Heat from starting is left out.

## Compared with real pumps (checked after the test)

| Source | Dry power ÷ normal power | Would the 0.545 limit trip? |
|---|---:|---|
| Siemens, KSB pump on a 2.2 kW motor | 314 / 1095 = 0.29 | Yes |
| Household 125 W pump | 115.5 / 290.7 = 0.40 | Yes |
| Grinder pump patent | 460 / 750 = 0.61 | **No** |
| Vertical-farm pump, dry and low load combined | 47.8 / 78.8 = 0.61 | **No** |

A [fuller model](17_physical_model.md) built later adds a contactor. There, a deep dip can release it and fixed power then trips on a healthy pump: 2 of 200 healthy runs.

So **do not copy 0.545 to a real pump**. Set the limit from that pump's own power at its lowest normal flow.

## Run it again

The original code and results are archived in [archive/frozen_2026-12-31](archive/frozen_2026-12-31/README.md). `dynamic.py` now writes to `results/rerun/`, so the frozen tables are not overwritten.

```
pip install numpy pandas scipy matplotlib python-docx pytest
python sim/dynamic.py check       # model checks; the TU Graz part needs the local archive
python sim/dynamic.py calibrate   # compare results/rerun/limits.csv with results/limits.csv
python sim/dynamic.py test
python sim/dynamic.py stress
python sim/dynamic.py hot         # repeat with a hotter motor
python sim/first_trip.py          # first-trip analysis
python -m pytest tests
python sim/thermal.py             # heating and cooling
python sim/figures.py             # Fig. 1 needs the local archive
python paper/build_paper.py
```
