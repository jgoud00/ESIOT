# Phase 4 | Sensors and protection supervisor

**Simulation only. No real pump was tested, and this is not a certified safety design.** Code: [acquisition.py](sim/acquisition.py), [supervisor.py](sim/supervisor.py), [protect.py](sim/protect.py). Every threshold with its reason: [protection.json](configs/protection.json).

Until now a "trip" was only scored after the run. Here the supervisor reads simulated sensors every 0.2 s and really opens the contactor, so its decision changes what happens next.

## Rules, highest priority first

| Rule | Looks for | Action |
|---|---|---|
| R0 Sensors | Missing, stuck, clipped or jumping samples. Three currents or voltages that do not add to zero. Current and contact position that disagree. Swapped channels | Open, SENSOR_FAULT |
| R1 Supply | A dead line while another carries current; unbalance over 5% for 1 s | Open, LOCKOUT |
| | Voltage under 75% or over 120% for 2 s; contactor that will not stay closed | Open, retry when voltage is normal |
| R2 Overcurrent | Any line over twice rated current, outside the starting and sag grace times | Open at once, LOCKOUT |
| R3 Underload | Power at or below the frozen limit in 5 windows in a row | Open, wait, retry twice, then LOCKOUT |
| R4 Advice | A confident "dry run" from a classifier **and** power at or below 70% in 5 windows in a row | As R3 |
| R5 Advice | Any other classifier message | Written to the log only |

## States

| State | Contactor asked to be | Leaves when |
|---|---|---|
| IDLE | Open | Start is requested and voltage is normal |
| STARTING | Closed | Contacts have been closed for 2 s |
| RUNNING | Closed | A rule sees something |
| CONFIRMING | Closed | Five windows agree, or one does not |
| TRIP | Open | Contacts are seen to open. If they have not after 0.4 s: LOCKOUT, "contacts did not open" |
| RETRY | Open | Voltage has been normal for the whole waiting time |
| LOCKOUT, SENSOR_FAULT | Open | Someone presses reset. A button held down does not count |

**When timers go back to zero**

- **Underload:** at any window above the limit, with a sag, or in which the contactor was open. This stops the false trips found in [Phase 2](17_physical_model.md).
- **Contactor opened by a sag:** the pump counts as starting again, with the full 2 s.
- **Retry count:** after 10 s of running without suspicion.

## Limits, written before the study was run (31 December 2026)

| Check | Pass if |
|---|---|
| **P1** Invalid sensing | In every run, the open command comes in the same tick that finds the sensing invalid |
| **P2** Restart | No run leaves LOCKOUT or SENSOR_FAULT without a new press of reset |
| **P3** Advice | Advice alone never opens the contactor. No advice changes the time of an R0–R2 trip |
| **P4** Underload | From the first qualifying window to the command takes at most 1.0 s + one tick |
| **H5** | 95% of trips on a dry pump come within 1.5 s of the pump being empty. Anything over 2 s is listed. Time from the start of the water loss is reported beside it |
| Healthy dip with recovery | No trip |
| Same dip, then water loss | Trip as R3 after the water loss |

P1 to P4 are checked on every tick of every run and on random input. **One violation is a failure.** Properties P5 and P6 concern the CAN link and belong to Phase 9.

**Sensor faults:** the delay from the fault to the command is reported separately, because P1 starts only when the fault is found. A fault that is not found is listed.

**Comparison:** all six methods run on the same 40 new pumps and 400 runs, each with its own closed loop, because the first trip changes everything after it. Limits stay frozen.

---

## Results

| Check | Result | Verdict |
|---|---|---|
| P1, P2, P4 on every tick | No violation in 2,506 closed-loop runs (376,960 ticks) | Pass |
| P3, wrong advice on 22 supply and pump cases, three kinds of advice | R0–R3 trips came at the same moment. No healthy pump stopped | Pass |
| P1 to P4 on random input | No violation in 300,000 ticks | Pass |
| Healthy dip with recovery | No trip, also when the dip opens the contactor | Pass |
| Same dip, then water loss | R3 trip 2.0 s after the water loss starts, two retries, LOCKOUT | Pass |
| **H5: 95% of dry trips within 1.5 s of the pump being empty** | **95% within 1.77 s. 4 of 118 took over 2 s** | **Fail** |

![A dip with recovery, and the same dip followed by water loss](results/protection_traces.png)

### Why H5 fails

The typical trip comes 0.6 s after the pump is empty. The slow ones have two causes:

- **A dip that opens the contactor just as the pump runs dry.** The pump then counts as starting again, so the supervisor waits another 2 s. That is on purpose: the same wait prevents the false trips of [Phase 2](17_physical_model.md). It explains three of the four trips over 2 s, the slowest after 4.0 s.
- **A dry pump that still loads the motor.** Three pumps had a dry load of 0.49, close to the highest assumed value. One kept crossing the limit and took 21 s. The other two stayed just above it and were never stopped. This is the same weak point as in Phase 2: **the dry load has to be measured.**

The limit was not loosened to pass. The original plan rejects the design only if the 95% value is over 2 s, and it is not.

### Six methods, each really switching the pump

40 new pumps, 400 runs per method, limits still frozen. [Table](results/protection_methods.csv) · [every run](results/protection_runs.csv)

| Method | Healthy pumps stopped, of 200 | Of these locked out | Stopped before the fault, of 120 | Dry runs missed, of 120 | 95% stopped within, after empty |
|---|---:|---:|---:|---:|---:|
| Fixed current | 148 | 131 | 63 | 1 | 1.1 s |
| Voltage-adjusted current | 48 | 33 | 15 | 3 | 1.3 s |
| Fixed power factor | 72 | 47 | 29 | 5 | 1.2 s |
| Voltage-adjusted power factor | 1 | 0 | 0 | 5 | 1.9 s |
| **Fixed power** | **0** | **0** | **0** | **2** | **1.8 s** |
| Voltage-adjusted power | 0 | 0 | 0 | 4 | 1.5 s |

- **Ignoring readings while the contactor is open works.** Fixed power had 2 false trips in 200 runs without that rule and has none here. These are different pumps, so the counts are not a matched pair.
- **False trips cost water.** With fixed current, healthy pumps delivered 37% less in 30 s, because most ended locked out.
- All 40 dry starts were stopped by every method.
- A shut outlet still stops the pump in 25 of 40 runs with fixed power. It looks like a dry run.
- No sensor or supply rule stopped a healthy pump.

### Every fault, one pump

[Table](results/protection_cases.csv) · [event log with command, contact and current times](results/protection_events.csv)

| Fault | Time to the open command | Then |
|---|---:|---|
| Jam while running | 0.2 s | LOCKOUT |
| Phase lost | 0.4 s | LOCKOUT |
| Phase missing at the start | 0.6 s | LOCKOUT |
| Water lost, back during the wait | 2.0 s | One retry, runs normally |
| Voltage 70% for 5 s; supply gone for 3 s | 2.0 s | One retry, runs normally |
| Jam at the start | 2.6 s | LOCKOUT. Overcurrent is ignored for the first 2 s |

After the command, the contacts move apart in 10 ms and the current stops within about 18 ms. A jammed pump is then nearly still in 0.2 s. An empty one takes over 5 s, so **it can still be turning when the retry starts**.

### Sensor faults

16 of 18 were found and the pump was stopped: 11 within 0.13 s of the fault, and 5 after 0.33 s because they need a second window.

**Two were not found:** one current sensor reading 5% high, and all three reading 30% high together. Nothing in the readings contradicts them. An equal error in all three channels moves the measured power by the same amount, so it can hide a dry run or cause a false trip.

## Changed after the first run

On a weak supply, a jam pulled the voltage below 75%. The supervisor saw low voltage and restarted into the jam twice. It now locks out if low voltage comes with overcurrent. The limits above were not touched, and every study was run again.

**Corrected later, in [Phase 5b](21_improvements.md):** current while the contacts are open must now last two windows before it counts as a sensor fault. All studies were run again. The 2,400 comparison runs did not change. Only the case with a wrong contact signal did: it is found 0.2 s later.

## Limits of this phase

- Most thresholds are assumed. The 5 s waiting time is short so that a run includes the retries. A real pump would wait minutes.
- Contacts that weld shut are tested in the supervisor alone, because the plant cannot weld them.
- Overloads under twice rated current are left to a thermal relay, which is not modelled.
- Rule R4 was tested here with made-up advice. [Phase 8](22_diagnosis.md) tests it with a trained model.
- No rule uses a spectrum, so aliasing was not studied. It must be before Phase 8 uses one.

## Run it again

```
python -m pytest tests/test_supervisor.py
python sim/protect.py cases      # about 3 minutes
python sim/protect.py compare    # about 7 minutes
python sim/protect.py traces
```
