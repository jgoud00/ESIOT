# Phase 5b | Fixing the weak points of the protection

**Simulation only. No real pump was tested, and none will be in this project.** Code: [supervisor.py](sim/supervisor.py), [protect.py](sim/protect.py) (`improve`), values in [protection.json](configs/protection.json).

[Phase 4](19_protection.md) missed its time limit, missed 2 of 120 dry runs and could not see two sensor errors. Its rules and results stay as they were. This phase adds a second set of rules and compares both on the same new pumps.

## What changes

| Weak point | Phase 4 | New rule |
|---|---|---|
| A dip opens the contactor just as the pump runs dry | Waits the full 2 s again | If the contacts were open for at most 1.2 s, the motor is still turning, so it waits 0.4 s |
| A dry pump that still loads the motor | One limit for all pumps, 0.545 of normal power | Each pump gets its own limit: 0.9 of its own power at 100 L/min, the lowest normal flow. The installer sets that flow with the valve. **No dry test is needed** |
| All currents read wrong by the same share | Not found | A motor draws a known reactive power at each voltage and load. It is learned at commissioning. A difference over 15% for 1 s is a sensor fault. Only judged from 80% to 110% voltage, where it was learned |
| One current reads 5% high | Not found | The three currents must add to zero within 3% if the mismatch lasts 1 s (10% at once, as before) |

The values were chosen on 24 development pumps (seed 700, 240 runs). There: 0 of 120 false trips, 0 of 72 missed, 95% of dry trips within 0.92 s.

## Limits, written before the test (31 December 2026)

The first test uses 48 pumps (seed 800) that no study has used. Both sets of rules get the same runs. Nothing is changed afterwards.

| Check | Pass if |
|---|---|
| **H5**, 144 dry runs | 95% of trips within 1.5 s of the pump being empty |
| Missed dry runs | At most 1%, and not more than with the Phase 4 rules |
| False trips, 240 healthy runs | At most 1%, and none by a sensor check |
| P1, P2, P4 on every tick | No violation |
| Every single fault of Phase 4 | Same rule as before, except sensor errors that were not found |
| All currents 30% high | Found in at least 80% of 48 runs |
| One current 5% high | Found in at least 90% of 48 runs |
| Other errors (currents 20% low, voltages 10% high or low) | Reported, no limit |

## Round 1 failed three limits

Tables: [methods](results/improved_round1_methods.csv), [sensor errors](results/improved_round1_sensors.csv), [every run](results/improved_round1_runs.csv).

| Check | Phase 4 rules | New rules | Verdict |
|---|---:|---:|---|
| H5: 95% of dry trips within | 3.00 s | 1.54 s | **Fail**, limit 1.5 s |
| Dry runs missed, of 144 | 3 | 0 | Pass |
| False trips, of 240 | 1 | 1 | **Fail**, it came from a sensor check |
| All currents 30% high | – | 40 of 48 | Pass |
| One current 5% high | – | 43 of 48 | **Fail**, limit 90% |

Each failure had a clear cause:

1. **The false trip was a fault of Phase 4 too.** After the contacts part, current flows on for some milliseconds. If a new 0.2 s window begins just then, it shows current although the contacts are open. This now has to last two windows, in both sets of rules.
2. **A short sag erased the evidence for a dry run.** Now the count waits during a sag of at most 1.6 s and goes on afterwards. Five windows below the limit are still needed.
3. **The 5% check was switched off above 110% voltage** together with the motor check. It does not need the learned motor, so it now always works.

## Round 2, declared before it was run

Same limits, 48 other pumps (seed 1000), rules frozen. The corrected rules had been tried only on the round 1 pumps. **Whatever this round shows is the final result.**

## Round 2 results, final

Tables: [methods](results/improved_methods.csv), [sensor errors](results/improved_sensors.csv), [single faults](results/improved_cases.csv), [every run](results/improved_runs.csv).

| Check | Phase 4 rules | New rules | Limit | Verdict |
|---|---:|---:|---|---|
| **H5**: 95% of dry trips within | 2.82 s | **1.08 s** | 1.5 s | **Pass** |
| Slowest dry trip | 14.4 s | 1.99 s | – | – |
| Dry runs missed, of 144 | 7 | 0 | 1% | Pass |
| Dry starts missed, of 48 | 3 | 0 | – | – |
| False trips, of 240 healthy runs | 0 | 0 | 1% | Pass |
| P1, P2, P4 on 173,680 ticks | 0 | 0 | none | Pass |
| Single faults of Phase 4 | – | Same rule in every case. The two sensor errors missed there are now found | same rule | Pass |
| One current 5% high | – | 48 of 48 | 90% | Pass |
| All currents 30% high | – | **34 of 48 (71%)** | 80% | **Fail** |

**All currents 30% high is not solved.** Round 1 found 40 of 48, so chance plays a part, but the limit was missed. Of the 14 runs that were not found, 7 ended above 110% voltage, where the check is off, and 6 ended between 81% and 87%. If the pump also runs dry, it was still stopped in 48 of 48 runs (28 of 48 with the Phase 4 rules).

Errors without a limit:

| Error | Found as sensor fault, of 48 | Stopped as dry | Not noticed |
|---|---:|---:|---:|
| All currents 20% low | 39 | 5 | 4 |
| All voltages 10% high | 15 | 0 | 26 |
| All voltages 10% low | 20 | 0 | 22 |

The rest were stopped by a supply rule. **A voltage sensor that is wrong by 10% is mostly not noticed.**

## What to keep in mind

- **The new limit stops a shut outlet too:** 48 of 48 against 35. That protects the pump, but the message says "probably without water".
- **The limits are 0.62 to 0.64 of normal power. The simulated dry pumps drew 0.10 to 0.49.** That range is an assumption. Published figures for other pumps reach 0.61, which leaves almost no room.
- **Two rounds were needed.** Round 2 used new pumps, but its rules were corrected after seeing round 1. Both rounds are reported.
- **The new rules need one more installation step:** power at 100 L/min, set with the valve.

## Two small differences from Phase 5, explained

| Difference | Cause | Action |
|---|---|---|
| Lost phase: current differs by 0.94% between plant.py and the exported model | plant.py leaves out the small iron-loss current of the disconnected winding. Without iron losses the difference is 0.06% | None. It changes no trip, and changing plant.py would need every table again |
| Water energy with the suction shut: 0.99% error | The step size. It falls to 0.40%, 0.18% and 0.09% at 100, 50 and 25 µs | None. It is inside the 1% limit |

## Limit found later: very low flow (1 January 2027)

Every healthy run in this project had a flow of 100 L/min or more. A [farm in Jordan with this same pump](docs/measurement_status.md) lists 75 to 90 L/min for its irrigation sections. This check has 100 new pumps in steady running at 85%, 100% and 115% voltage ([code](sim/low_flow.py)). It was exploratory, without a limit written beforehand.

| Flow | Healthy readings below the pump's own limit | Below the fixed limit, 0.545 |
|---|---:|---:|
| 85 L/min or more | 0% | 0% |
| 80 L/min | 3.3% | 0% |
| 75 L/min | **20.3%** | 0% |
| 60 L/min | **66.7%** | 0% |

**So "no false trips" holds only down to the flow the limit was set at.** The cure is in the rule already: set the limit at the lowest flow that the site really uses.

| Limit set at | Healthy readings at 75 to 90 L/min below it | Dry readings above it, so missed |
|---|---:|---:|
| 100 L/min | 5.9% of 1,200 | 0% of 600 |
| 75 L/min | 0% | 0.3% |

Tables: [flows](results/low_flow.csv), [settings](results/low_flow_setting.csv). A lower flow setting brings healthy and dry closer together, so a site with even lower flows needs its own check. A full test with switching pumps came later: 30 of 240 healthy runs stopped with the limit set at 100 L/min, none at 75 ([26](26_final_checks.md)).
