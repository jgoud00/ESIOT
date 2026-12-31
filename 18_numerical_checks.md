# Phase 3 | Numerical checks of the physical model

**Simulation only.** Model: [plant.py](sim/plant.py), described in [17](17_physical_model.md). Checks: [verify.py](sim/verify.py).

These checks ask whether the equations are solved accurately. They cannot show that a real pump behaves this way.

## Limits, written before the checks were run (31 December 2026)

| Check | Pass if |
|---|---|
| Settled current, speed, head and flow, step 100 → 50 µs | Change under 1% |
| Highest current in the first 0.5 s and after a dip, 100 → 50 µs | Change under 2% |
| Trip time of each method, 100 → 50 µs | Change under 0.2 s, same runs trip, same order of fault and trip |
| Solver iterations, 2 → 6 per stage at a fixed step | Same limits as the step |
| Settled motor against the separate steady-state equations | Current and power 1%, speed 0.1% |
| Settled flow and head against the pump/pipe crossing found separately at the same speed | 1% |
| Electrical and shaft energy: input − losses − shaft work − change in stored energy | Under 1% of input energy |
| Water energy: work done on the water − lift − friction − change in stored energy | Under 1% of the work done |
| Coast-down after switch-off, no input | Under 1% of the energy stored at switch-off |
| Sump volume: change in level × area against inflow − outflow | Under 1% of the water pumped |

**Near zero:** a change is divided by the fine-step value or by 10% of rating, whichever is larger. Ratings: 4.9 A, 2,200 W, 2,900 rpm, 25 m, 300 L/min. For the jammed motor, speed uses the same rule.

**Boundary and signs:** the electrical boundary runs from the voltage tap in the panel to the pump shaft. Energy flowing in is positive. Stored energy is the magnetic field of cable and motor plus the turning shaft. The water boundary is the pump and pipes.

**Held fixed:** 0.2 s measuring windows, 1 s confirmation, noise, faults and supply events. Only the step or the iterations change.

**Failures:** every run is counted. A run that stops, gives a value that is not finite or misses its event goes to [failed_runs.csv](results/failed_runs.csv) and stays in the total. A failed limit is reported as **fail**. Limits are not changed afterwards.

---

## Results

**Every limit passed. No run failed.** 276 runs were compared across steps and iterations, plus 21 separate operating points and the 40 cases of the frozen model. [Convergence](results/convergence.csv) · [energy and water](results/energy_balance.csv) · [failed runs (empty)](results/failed_runs.csv)

| Check | Tests | Worst result | Limit | Verdict |
|---|---:|---:|---:|---|
| Settled current, speed, head, flow, 100 → 50 µs | 96 | 0.011% | 1% | Pass |
| Starting peak, 100 → 50 µs | 24 | 0.005% | 2% | Pass |
| Peak after an event, 100 → 50 µs | 24 | 0.024% | 2% | Pass |
| Trip time, six methods on 60 runs | 6 | No change | 0.2 s | Pass |
| Order of fault and trip | 6 | No change | No change | Pass |
| Iterations, 2 → 6 | 144 | Under 0.0001% | 1% and 2% | Pass |
| Motor against separate equations: speed | 3 | 0.002% | 0.1% | Pass |
| Motor against separate equations: current, power | 8 | 0.27% | 1% | Pass |
| Flow and head against the separate crossing | 34 | Under 0.0001% | 1% | Pass |
| Electrical and shaft energy, 200 µs | 24 | 0.04% | 1% | Pass |
| **Water energy, 200 µs** | 22 | **0.99%** | 1% | **Pass, only just** |
| Coast-down, 200 µs | 1 | 0.02% | 1% | Pass |
| Sump volume, 200 µs | 22 | 0.02% | 1% | Pass |
| Same checks on the [exported model](20_exported_model.md) (FMU) | – | – | – | Done in Phase 5: pass with 20 µs steps |

- **Water energy is the weak point.** The 0.99% comes from one case, the suction slamming shut. It drops to 0.40% at 100 µs and 0.18% at 50 µs, so it is a step-size error. The outlet slamming shut gives 0.43%, and every other case is under 0.02%. Use 100 µs or less to study a valve slamming. Settled values are not affected.
- **The 200 µs step used in Phase 2 is accurate enough.** Between 200 and 100 µs, settled values change by 0.045% at most and peaks by 0.10%.
- **The dry start and the start with a missing phase have no water balance**, because nothing is pumped.

### The model of the frozen test

| Largest change in a 0.2 s window, 500 → 125 µs | First second | After it |
|---|---:|---:|
| Current, % of rating | 0.33% | 0.10% |
| Power, % of rating | 0.43% | 0.20% |

The earlier 0.2% claim left out the first second. Starting peaks were not checked in that model. They do not affect its scores, because no method may use the first 2 s.

### Could these checks have failed?

- Using one iteration instead of two changes the current a million times more than going from two to six does, so the iteration check responds to a coarser solver.
- 35 to 53 of the 60 runs trip, depending on the method, at 12 to 16 different times. The closest value was 0.0007 from its limit.
- Tests feed in a run that blows up and a switch-off that never happens. Both are reported as failures.

### Not covered

- Steps are fixed, so there is no separate tolerance setting to tighten beyond the iterations.
- 60 runs cannot rule out a trip moving by one window when a signal sits almost exactly on its limit.
- Accurate solving does not make the assumed values right. 36 of 43 are assumptions.

## Run it again

```
python sim/verify.py      # about 3 minutes
python -m pytest tests
```
