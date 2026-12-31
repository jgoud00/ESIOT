# Phase 2 | Coupled physical model

**31 December 2026 · Simulation only. No real pump was tested.** Code: [plant.py](sim/plant.py), [scenarios.py](sim/scenarios.py). Values and sources: [configs/](configs/). Tests: [test_plant.py](tests/test_plant.py), [test_plant_vs_dynamic.py](tests/test_plant_vs_dynamic.py).

**Main result:** power remains the best signal, but "no false trips" does not carry over. With a contactor in the model, fixed power had 2 false trips in 200 healthy runs. In both, a deep voltage dip released the contactor and the motor was really off, which looks like a dry run.

This is a fuller model of the same Pedrollo F 32/160B pump. It does not replace the [frozen test](16_results.md), whose code, limits and results are unchanged.

## What is modelled

| Part | Added in this phase |
|---|---|
| Supply | Instantaneous three-phase voltage, source and cable impedance, unbalance, 5th and 7th harmonics, a lost phase |
| Contactor | Closing and opening delay, release on low voltage, each pole breaks at its next current zero |
| Motor | Same equations as before, now per phase, so it can run on two phases. Breakaway friction at standstill |
| Water | Sump level, suction lift and loss, valve with a linear area characteristic, check valve, required and available suction head |
| Faults | Partial and full loss of prime with recovery, outlet and suction restriction, jam, wear as internal leakage |
| Heat | Winding and frame temperature run inside the model and change the resistances |

**36 of the 43 parameters are assumed**, because the manufacturer does not publish them. Each has a central value, range, unit, source and status in [configs/](configs/).

## Does it agree with what we already had?

| Check | Result |
|---|---|
| Catalogue point, 400 V | 301 L/min and 25.1 m at 2,906 rpm (catalogue: 300 L/min, 25 m) |
| Separate steady-state solution, 0.80, 1.00 and 1.15 of rated voltage | Test limits: speed 0.1%, power 0.5%, current 1% |
| Model of the frozen test, on 42 random runs with the same simplifications | Every signal within 0.5% of rating after the first second |
| Settled power in = losses + shaft power | Within 0.5%, including on two phases and with harmonics |
| Pump head where available suction head equals required | 3% below the curve, as the definition requires |

Step size, energy and water balances are tested in the [numerical checks](18_numerical_checks.md).

These checks show that the equations are solved consistently. They do not show that a real pump behaves this way.

## Each fault against a healthy pump at the same voltage

Input power and current divided by the healthy value at the same voltage. [All cases and signals](results/physics_cases.csv)

| Case | Power, 0.80 → 1.15 of rated voltage | Current, 0.80 → 1.15 |
|---|---:|---:|
| Outlet valve 30% closed | 0.98 → 0.98 | 0.98 → 0.99 |
| Outlet valve 60% closed | 0.92 → 0.92 | 0.93 → 0.97 |
| Suction 60% closed | 0.97 → 0.97 | 0.97 → 0.99 |
| Half the water left in the pump | 0.58 → 0.61 | 0.66 → 0.89 |
| Outlet shut, pump full | 0.51 → 0.54 | 0.61 → 0.88 |
| **Dry, central dry load** | **0.34 → 0.39** | **0.51 → 0.86** |
| Dry, highest assumed dry load | 0.53 → 0.56 | 0.63 → 0.88 |
| Voltage unbalance 3% | 1.00 → 1.00 | 1.00 → 1.01 |
| Phase lost while running | 1.27 → 1.07 | 1.74 → 1.04 |

- **Power reads a dry run almost the same at every voltage. Current does not.** At high voltage a dry pump still draws 86% of its healthy current.
- **Restrictions of 10–60% are nearly invisible.** They change power by 8% at most, so no electrical limit here can report them reliably.
- **A shut outlet looks like a dry run.** Its power depends on the unpublished shutoff power: 0.41 of healthy at 700 W and 0.70 at 1,340 W (rated voltage).
- **A lost phase raises current, not lowers it.** The highest line carries 1.8 times normal current at rated voltage. A dry-run limit will not catch it, so the supervisor needs a separate rule. A motor that starts with a phase missing does not turn.

![Healthy and dry-run traces on the same supply](results/physics_traces.png)

## Motors below the IE3 efficiency reference

188 of the 400 frozen test motors are below 85.9%. Splitting the saved decisions there does not change the ranking: fixed power has no false trips in either group, and adjusted current has 22.9% below and 21.6% above. Missed dry runs with fixed power are 2.9% below and 1.5% above. [Table](results/physics_efficiency.csv)

## Which assumptions matter

40 new pumps, 400 runs, frozen limits. Each uncertain value was set to its low and high end for every pump while everything else, including the noise, stayed the same. [Full table](results/physics_sensitivity.csv)

With every value at its centre:

| Method | False trips, 200 healthy runs | Missed, 160 dry runs | Early stops, 120 mid-run dry runs |
|---|---:|---:|---:|
| Fixed current | 130 | 2 | 72 |
| Voltage-adjusted current | 42 | 1 | 24 |
| Fixed power factor | 89 | 4 | 31 |
| Voltage-adjusted power factor | 14 | 5 | 0 |
| **Fixed power** | **2** | **6** | **0** |
| Voltage-adjusted power | 2 | 4 | 0 |

The values that change fixed power most:

| Value changed | False trips (was 2) | Missed dry runs (was 6) | Why |
|---|---:|---:|---|
| Dry load at 0.5 of normal | 2 | **62** | A dry pump that still loads the motor uses too much power to be caught |
| Dry load at 0.1 of normal | 2 | 0 | |
| Contactor needs 85% voltage to close | **24** | 0 | It cannot pull in or re-close on a weak supply, so the pump is off |
| Contactor holds down to 20% voltage | **0** | 6 | It no longer releases in these dips |
| Leakage reactance, saturation or iron loss at an end of its range | 1–3 | 3–9 | |

Pipe, sump, suction, valve, cable, source, inertia, harmonics and cooling values changed fixed power by at most one missed run. Shutoff power and wear do not affect dry-run detection, but decide whether a shut valve is stopped: 1 to 38 of 40 runs.

- **Measure the dry load first.** It matters more than every other unknown in the pump.
- **The controller must know whether the contactor is closed.** It should ignore readings while it is open and just after it re-closes. The [Phase 4 supervisor](19_protection.md) does this and had no false trips.
- With 200 and 160 runs, a difference of a few trips is within chance. High stator resistance could not be judged, because only 2 of 40 motors could still meet the nameplate.

## Heating

The 60 pumps of the [earlier heating study](16_results.md), now with losses from this model and each pump's own static head. 45 °C day, 4 hours running. [Table](results/physics_heat.csv)

| Case | Typical winding temperature | Highest |
|---|---:|---:|
| Normal flow, rated voltage | 99 °C | 114 °C |
| Normal flow, 80% voltage | 106 °C | 125 °C |
| High flow, 115% voltage | 115 °C | 143 °C |
| Dry, rated voltage | 73 °C | 83 °C |

- **Using one shared 10 m static head was good enough.** Each pump's own value changes the winding by 1 K at most. No motor passed 155 °C.
- **One start adds 0.2–1.6 K**, so occasional starts can be left out of the hourly study.
- **A jam is urgent.** From 100 °C, the first motor passes 155 °C after 4.8 s and half of them within 12 s. One of 60 had not passed it after 24 s. [Table](results/physics_heat_fast.csv)

All heat values are assumed. The list of missing measurements is in [thermal.json](configs/thermal.json).

## Limits

- Loss of prime and cavitation are simplified. Between full and dry, head and load change in proportion to the water left. Real two-phase flow is not modelled.
- The pump is not modelled turning backwards.
- Seal heating is not modelled, so nothing here shows whether or when a dry pump is damaged.
- Pump wear is leakage only. Harmonics and unbalance heat the winding but extra rotor losses at high frequency are left out.
- No measured recording of this pump was available. This is not Level 5 evidence.

## Run it again

```
python -m pytest tests
python sim/scenarios.py cases
python sim/scenarios.py sensitivity    # several minutes
python sim/scenarios.py heat
python sim/scenarios.py efficiency
python sim/scenarios.py traces
```
