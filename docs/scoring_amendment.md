# Scoring amendment | First-trip analysis

**Added 31 December 2026, after the frozen results were known.** It is an extra analysis, not part of the frozen test. The [protocol](../15_test_protocol.md), limits, hypotheses and original tables are unchanged. Code: [sim/first_trip.py](../sim/first_trip.py).

## Why it was needed

The frozen scoring asks: "after water loss, did the signal stay below the limit for 1 s?" It ignores any trip before water loss and keeps watching the run. A real controller cannot do that. Its first trip stops the pump, so a pump stopped while still healthy never reaches the water loss. With adjusted current, 341 of 2,000 mid-run dry cases tripped early, and 331 of them were still counted as caught.

## Rules

Same pumps, runs, sensor errors, limits and 1 s confirmation. Only the scoring differs.

1. Look only at sequences of five windows that start 2 s or more after switch-on. The earliest possible trip is at 3 s.
2. The first sequence whose highest value is at or below the limit is the trip. Water-loss time is not used here.
3. Only then compare the trip with the start of the fault:

| Outcome | Meaning |
|---|---|
| `early` | Tripped at or before the fault began. The pump was stopped while healthy |
| `spanning` | Tripped after the fault began, but some of the 1 s of evidence came from before it |
| `after` | Tripped using only evidence from after the fault began |
| `none` | Never tripped. For a dry run this is a miss |
| `false trip` | Any trip in a healthy run. Identical to the frozen count |

A dry start has no water from the beginning, so its fault time is 0 s and it is reported separately. Blockage and shut-valve runs use the same timing rules, and stopping there is still not counted as an error. The frozen score for those two cases counts every trip, including those before the fault.

## Files

| File | Contents |
|---|---|
| [first_trip.csv](../results/first_trip.csv) | Every run and method: fault, evidence and trip times, outcome, and the frozen decision |
| [first_trip_summary.csv](../results/first_trip_summary.csv) | Counts by method and case. `early_then_credited` counts early trips the frozen rule also scored as a trip |
| [first_trip_paired.csv](../results/first_trip_paired.csv) | Differences in percentage points for the H1, H6 and H7 pairs, with 98.3% intervals from 5,000 whole-pump resamples. A relative reduction is left blank when the comparator has no events |
| [exact_runs.csv](../results/exact_runs.csv) | All 9,600 runs at full precision. `set_` columns are the settings drawn for the run. `sim_v_max_pu` is the highest 0.2 s supply voltage and `sim_flow_mean` the mean flow, both from 2 s onward, without sensor error |

Use `exact_runs.csv` for any rescoring. Four decisions change if the rounded `dynamic_runs.csv` is used instead.

## Checks

`python -m pytest tests` covers a value exactly at the limit, an interrupted confirmation, the 2 s startup boundary, the outcome boundaries, comparisons with no events, the audited counts and an exact match with the frozen run table.
