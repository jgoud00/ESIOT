# Final checks | Low flow, combined faults, improved rules on the exported model

**Simulation only. No real pump was tested.** Code: [final_checks.py](sim/final_checks.py) and [fmu_check.py](sim/fmu_check.py).

These close three gaps left by the earlier phases. The protection rules are the [improved ones](21_improvements.md), unchanged.

## Limits, written before the runs (1 January 2027)

**1. Low flow.** 48 new pumps (seed 4001). Each has five healthy runs at 75 to 100 L/min, the flows of the [farm in Jordan](docs/measurement_status.md), three runs that lose their water and one dry start at 75 to 380 L/min. Supply changes, dips and sensor errors are drawn as in the benchmark. The same runs are made twice: with each pump's limit set at 100 L/min, as before, and at 75 L/min.

| Check, limit set at 75 L/min | Pass if |
|---|---|
| Healthy runs stopped, of 240 | At most 1%, and none by a sensor check |
| Dry runs missed, of 192 | At most 1% |
| Time to stop after the pump is empty | 95% within 1.5 s |
| P1, P2, P4 on every tick | No violation |

The runs with the limit set at 100 L/min are reported without a limit.

**2. Two faults at once.** 16 new pumps (seed 4002), at 80%, 100% and 115% voltage, 13 cases.

| Cases | Pass if |
|---|---|
| Water lost with another fault, a jam with 3% voltage unbalance, a lost phase with a partly closed outlet | Stopped in every run |
| No dangerous fault: 3% unbalance with a dip, worn pump, high static head | Never stopped |
| Two partial faults | Reported without a limit. Whether the pump should stop is a matter of judgement |

**3. Improved rules on the exported model.** The same 40 cases as in [the earlier check](20_exported_model.md). Each passes if the same rules act in the same order, at most one 0.2 s step apart. All 40 must pass.

Nothing is changed after seeing the results.

---

## Results

P1, P2 and P4 held on every tick of both tests, 130,080 in all.

### 1. Low flow: pass, if the limit is set at the flow of the site

| | Limit set at 100 L/min | Limit set at 75 L/min | Limit for 75 | Verdict |
|---|---:|---:|---|---|
| Healthy runs stopped, of 240 | **30 (12.5%)** | **0** | At most 1% | Pass |
| Stopped by a sensor check | 0 | 0 | None | Pass |
| Dry runs missed, of 192 | 0 | 1 (0.5%) | At most 1% | Pass |
| 95% stopped within, after empty | 0.83 s | 0.98 s | 1.5 s | Pass |

- **The setting matters more than any other choice at a site like this.** With the limit set at the wrong flow, one healthy run in eight was stopped, on 24 of the 48 pumps.
- **The price is a small loss of margin.** The one missed pump draws 48% of its normal shaft load when dry, close to the highest value assumed here, and its supply was 13% high.

Tables: [summary](results/final_low_flow.csv), [every run](results/final_low_flow_runs.csv).

### 2. Two faults at once: pass

| Case, 48 runs each | Stopped | Verdict |
|---|---:|---|
| Water lost: with 3% unbalance, a worn pump, an outlet 60% closed, or just after a dip | 48 of 48 in each | Pass |
| Jam with 3% unbalance | 48 | Pass |
| Phase lost with the outlet 60% closed | 48 | Pass |
| 3% unbalance with a dip | 0 | Pass |
| Worn pump | 0 | Pass |
| High static head, 20 m instead of 10 m | 0 | Pass |
| Outlet 40% closed on a worn pump | 0 | Reported |
| Suction 60% and outlet 40% closed | 0 | Reported |
| High static head, outlet 40% closed | 0 | Reported |
| **Half the water left, outlet 60% closed** | **35** | Reported |

The last case is a grey zone: some water still flows, 45 to 154 L/min. The pump was stopped in 15 of 16 runs at 80% voltage but only in 7 of 16 at 115%. [Table](results/final_combined.csv)

### 3. Improved rules on the exported model: not finished

The run was stopped before it ended, so there is **no result and no claim**. The [earlier check](20_exported_model.md) of the Phase 4 rules, 40 of 40, still stands. It had run for over 7 minutes, beside other tests. To run it again:

```powershell
.venv-fmu/Scripts/python sim/fmu_check.py protect improved
```
