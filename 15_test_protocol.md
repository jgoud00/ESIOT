# Phase 2 | Test rules, fixed before the test

**Fixed 31 December 2026, before any test pump was simulated.** Code: [sim/dynamic.py](sim/dynamic.py). Limits: [results/limits.csv](results/limits.csv).

**What was already known.** The steady [small test](sim/small_test.py) and the calibration pumps both showed power doing best. The hypotheses below are therefore not blind guesses. The test checks whether the result holds on new virtual pumps with limits that can no longer move.

## Question

Which electrical signal best detects a dry run when supply voltage and water load change: current, power factor or active power? Each is tried with a fixed reference and a reference adjusted for voltage, giving six methods. Power factor was added after the [novelty check](14_novelty_check.md).

## Rules every method shares

- The signal is divided by that pump's own healthy value at 300 L/min, learned at commissioning. "Fixed" uses the value at 400 V. "Adjusted" uses a curve learned at 0.80, 0.90, 1.00 and 1.10 of rated voltage.
- Windows are 0.2 s. A method trips after five windows in a row at or below its limit (1 s).
- No method may trip in the first 2 s after switch-on.
- One limit per method for all pumps. It is the lowest value that catches **97.5%** of dry runs on 200 calibration pumps. The spare 2.5% is meant to keep test detection above 95%.

## Virtual pumps

200 calibration pumps (seed 100) and 400 different test pumps (seed 200). All meet the Pedrollo F 32/160B nameplate and catalogue curve. Unpublished values are drawn at random:

| Value | Range | Status |
|---|---|---|
| Stator resistance, leakage reactance (each side) | 1.5–4 Ω, 2–6 Ω | Assumed |
| Saturation share, iron loss, friction loss | 0–0.5, 30–100 W, 15–60 W | Assumed |
| Rotor resistance, magnetising reactance | Solved from nameplate | Derived. Pump kept only if efficiency is 84–90% |
| Inertia | 0.004–0.012 kg·m² | Assumed |
| Dry shaft load, share of normal | 0.10–0.50 | Assumed |
| Static head, pipe length (50 mm) | 5–15 m, 10–50 m | Assumed |

## Runs

24 runs of 14 s per pump, 9,600 in the test.

| Case | Runs per pump | What happens |
|---|---:|---|
| Healthy | 10 | No fault |
| Dry | 5 | Water lost at 4–6 s, over 0.2–3 s |
| Dry start | 3 | Switched on without water |
| Blockage | 3 | Pipe friction ×4 at 4–6 s |
| Valve almost shut | 3 | Pipe friction ×400 at 4–6 s |

Every run also has: flow 100–380 L/min, voltage 0.80–1.15 with a step to another value in that range at 3–6 s, slow swing up to ±3%, a dip to 40–90% for 0.1–1 s in half the runs, 49.5–50.5 Hz, and winding resistance 1.00–1.25 times its commissioning value.

Sensors: 1% drift (one standard deviation) in current and voltage since commissioning, 1° phase error, 0.5% noise per window.

## Scoring

- **False trip:** a healthy run with any trip. Reported per run, because simulated time is too short for a fair hourly rate.
- **Missed dry run:** a dry or dry-start run with no trip by 14 s. For a mid-run dry run, only windows after water loss begins count.
- **Detection time:** water loss beginning to trip, including the 1 s confirmation.
- Blockage and shut-valve trips are reported separately. They are not counted as errors, because stopping may be right, but the "dry run" label would be wrong.
- Intervals resample whole pumps, 5,000 times.

## Hypotheses

Each compares false trips at the frozen limits. Both methods must catch at least 95% of test dry runs.

| ID | Claim |
|---|---|
| H1 | Voltage-adjusted current gives fewer false trips than fixed current |
| H6 (main) | Fixed power gives fewer false trips than voltage-adjusted current |
| H7 | Fixed power gives fewer false trips than voltage-adjusted power factor |

**Supported:** at least 50% fewer, and the interval (98.3%, for three comparisons) excludes zero. **Withdrawn:** under 25% fewer, or the interval includes zero. Anything else is reported as partial. If a method has no false trips, report the rule-of-three upper limit (3 / 400 pumps = 0.75%), not "zero risk".

**Secondary, descriptive only:** false trips at exactly 95% detection, results by voltage, flow and dry load, and a repeat with three times the sensor error.

## Not covered

Voltage imbalance, lost phase, harmonics, worn pumps, cavitation, variable-speed drives, heating over time, submersible pumps and any real hardware.
