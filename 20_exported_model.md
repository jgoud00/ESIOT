# Phase 5 | The plant as an exported OpenModelica unit

**Simulation only. No real pump was tested.** Models: [SwitchedLoad.mo](plant/SwitchedLoad.mo), [PumpGuardian.mo](plant/PumpGuardian.mo). Python side: [fmu_runner.py](sim/fmu_runner.py), [fmu_check.py](sim/fmu_check.py).

The same physics as [plant.py](sim/plant.py) is written as equations, solved by OpenModelica and exported as one FMI 2.0 Co-Simulation unit (FMU) for Windows. The unit owns every physical state. Python sets the inputs, advances 200 µs, then reads the result.

This checks two things: that the export works on this computer, and that two different solvers agree. **Both use the same assumed values, so agreement says nothing about a real pump.**

## Limits, written before the unit was built (31 December 2026)

| Check | Pass if |
|---|---|
| Type of export | FMI 2.0 Co-Simulation with a win64 binary; units and directions declared; CVODE as the solver |
| Switched load, unit against stand-alone OpenModelica | Current within 1% of its peak at every step; current stops within one step |
| Repeat in the same process and in a new one | Identical |
| Full pump, 0.2 s values of current, speed, head and flow, after the first second | Within 1% of rating of both references |
| Full pump, highest current while starting and after an event | Within 2% |
| Energy: input − losses − shaft work − change in stored energy | Under 1% of the input |
| Protection on the exported unit | Same rules trip in the same order as on plant.py, each within one 0.2 s window; no violation of P1, P2 or P4 |
| Unknown name, wrong type, not a number, failed step | Each is refused or reported, and the run is marked invalid |

Limits are not changed afterwards. A failed limit is reported as **fail**.

---

## Results

Everything above this line was written before the first build. Every limit passed with 20 µs steps. **The switched load failed with the planned 200 µs steps.**

| Check | Worst result | Limit | Verdict |
|---|---|---|---|
| Type of export | FMI 2.0 Co-Simulation, win64, CVODE, units declared | – | Pass |
| Switched load, 200 µs steps | 2.48% of peak | 1% | **Fail** |
| Switched load, 20 µs steps | 0.0001% of peak | 1% | Pass |
| Time the switched current stops | Same step | 1 step | Pass |
| Repeat, same process and new process | No difference | Identical | Pass |
| Full pump against stand-alone OpenModelica, 24 cases | 0.23% of rating (current) | 1% | Pass |
| Full pump against plant.py, 24 cases | 0.94% of rating (current, phase lost, [explained](21_improvements.md)) | 1% | Pass, only just |
| Highest current, starting | 0.06% | 2% | Pass |
| Highest current, after an event | 0.95% | 2% | Pass |
| Energy | 0.012% of input | 1% | Pass |
| Protection, 40 cases | Same rules, same order, same time; no violations | One window | Pass |
| Bad input and failed step | All refused or reported | – | Pass |

![Current and speed of the three solvers during a dip](results/fmu_overlay.png)

Tables: [switched load](results/fmu_load.csv), [full pump](results/fmu_pump.csv), [protection](results/fmu_protection.csv), [failed runs](results/fmu_failed_runs.csv) (none in the final set). Commands, versions and file hashes: [compatibility report](results/compatibility.md).

### Why 200 µs steps failed

A contact breaks the current when it next passes through zero. The exported unit looks for that moment only at the end of each step it is given, so it can act up to 200 µs late. Stand-alone OpenModelica finds the exact moment. Only the step where the current breaks was wrong.

The runner now splits each 200 µs step into ten 20 µs steps, and still records every 200 µs. This choice was made **after** seeing the failure. The limit stayed at 1%, and both results are in the table.

### The numerical checks from Phase 3, repeated

| Check | Worst result | Limit |
|---|---|---|
| 20 µs against 10 µs steps, 0.2 s values | 0.009% of rating | 1% |
| 20 µs against 10 µs steps, highest current | 0.008% | 2% |
| Water: work unaccounted for | 0.49% (suction shut) | 1% |
| Sump volume | 0.0002% of the water pumped | 1% |

The water checks cover 22 of the 24 cases. The other two pump no water.

### Protection

The Phase 4 [supervisor](sim/supervisor.py) ran unchanged on the exported unit, for 32 s in each of 40 cases (6,400 ticks). Every trip came in the same 0.2 s window as on plant.py. It was run again on 31 December after a [correction to the contact check](21_improvements.md).

- With one voltage sensor stuck, both versions stopped at 6.2 s under rule R0, but gave different reasons: "V bc stuck" here and "voltages do not add to zero" on plant.py.
- The first version left out one case: a phase lost **after** the voltage sensors. The exported model now has a break at that point, and the case agrees.
- The [improved rules](21_improvements.md) have no result on the unit. A run was started and stopped early ([26](26_final_checks.md)).
- The 2,400-run comparison of methods was not repeated on the unit.

## Problems found and fixed

- **Memory damage when a unit was closed.** FMPy and OpenModelica used different Windows memory libraries. The runner now gives the unit matching functions.
- **Current 0.8% high after the pump ran dry.** The priming equation came to rest on its own threshold and restarted the solver at almost every step. The first comparison still passed (0.81% against 1%), but the error was real. That equation and the check valve no longer restart the solver, and priming now settles over about 2 ms.
- **11 of 24 stand-alone runs were rejected at first.** They were complete. A few of their rows fell just beside a 200 µs tick and my reading script missed them. All 24 count in the results above.
- **Stand-alone runs crashed.** Some side files had not been copied, and each copy reserved memory for threads it did not need.

## Cost

One simulated minute takes about one minute on one core, with a peak of about 122 MB of memory. The first 39 protection cases took 9.8 minutes with 10 running at once, while other checks were also running. At that rate the 2,400-run comparison would take about 10 hours, so plant.py stays the tool for large sets of runs and the unit is the check on it.

## What this does not show

- **Nothing about a real pump.** Both models use the same assumed values and the same physics. A wrong assumption is wrong in both.
- The build was repeated on this computer only, not on a second one.
- The virtual CAN message and the offline 3D view of the older Phase 5 steps were done later: [23](23_messages.md) and [25](25_replay.md).

## How to rerun

    python sim/fmu_runner.py build
    .venv-fmu/Scripts/python sim/fmu_check.py load
    .venv-fmu/Scripts/python sim/fmu_check.py pump
    .venv-fmu/Scripts/python sim/fmu_check.py protect
    .venv-fmu/Scripts/python sim/fmu_check.py rebuild
    .venv-fmu/Scripts/python -m pytest tests/test_fmu.py
