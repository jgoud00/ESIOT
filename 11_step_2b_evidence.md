# Step 2B | Which equipment can we validate?

> Step 2C added a running-voltage study and Motor 4 waveforms after this investigation. See the [combined record and roadmap](13_project_record_and_roadmap.md) for current decisions and the next milestone.

**Decision** — Keep the Pedrollo F 32/160B as the 400 V farm-pump reference. Use the separate Grundfos bench as the strongest pump comparison and TU Graz as the best documented induction motor test. No single rig in this search qualifies for a Level 5 farm-pump claim. The next work is the compatibility test in [section 3](09_level_5_plan.md), followed by a motor-only check before adding hydraulic load.

## Evidence by question

| Question | Strongest evidence | Limit on the inference |
|---|---|---|
| Can we reproduce an induction motor with known parameters? | TU Graz CREATOR design, equivalent circuit, test files, power measurements | A 3.7 kW research motor. Verify the equations here. Never copy its parameters into the 2.2 kW Pedrollo. |
| Can we recognize a motor starting at different supply settings? | AGH has 43 current traces with voltage labels, including 10 healthy starts | Extra inertia from a second motor. No hydraulic load, simultaneous measured voltage trace or calibrated farm-pump current limit. |
| Which pump has the best electrical and hydraulic evidence? | NLN-EMP Motor 2, inferred Grundfos NK 80-250/270 and MG160MA from speeds and sheets | Condition summaries for flow and pressure. The matched-speed healthy and bearing groups are useful comparisons. No confirmed dry-run onset or independent fixed-frequency voltage sweep. |
| Can we distinguish inlet and outlet restriction? | Delton QB-80 records across nine dates | Sensor scaling and synchronization limitations. Air entrainment cannot label loss of prime. |
| What supports the farm application? | Pedrollo head, shaft power, suction and electrical specifications | Zero independent matched sessions. Catalogue checks alone do not establish physical accuracy. |

See [the first audit](10_reference_pump_and_data.md) for the existing machines, [condition coverage](research/level5/coverage.csv) and equipment selection. Keep the five sources in separate experiments.

## New recordings and motor data

### TU Graz CREATOR

Heidarikani et al., [CREATOR Case, Induction Motor Data](https://doi.org/10.3217/kh3v7-dhn98), CC BY-NC 4.0. [Archive](research/level5/step2b/Induction_motor.zip) · [technical documentation](research/level5/step2b/CREATOR_Machine_Data_2024-11-02.pdf) · [drive-cycle inventory](research/level5/step2b/cycles.csv).

- The electrical properties file specifies 400 V line-to-line, star, 50 Hz, 6.9 A and 3.7 kW nominal power.
- Under Measurement_results/Equivalent_circuit_parameters, the reference values are 2.329852 Ω stator and 1.011977 Ω rotor resistance at 20 °C, 11.445 and 10.648 mH leakage inductance respectively and 226 mH reference magnetizing inductance. The archive also gives varying parameters. Check the reference convention, temperature and frequency before use.
- The archive includes no-load and locked-rotor MAT files. Six vehicle-derived duty cycles have 24 CSVs covering torque and speed inputs plus input and output power measurements. All 24 passed finite-value and increasing-time checks. These are not synchronized pump tests.
- Proposed test design before fitting: use published parameters and static tests for setup, both Artemis variants for development, both BCDC variants for checks and both WLTP variants for reserved evaluation. Group related variants. Verify units, time alignment, drive losses and sign conventions first. Report numerical discrepancies by cycle. No model was fitted or validated here.

### AGH University of Krakow

Baranowski, Jarzyna, Rad and Piątek, [startup current data](https://zenodo.org/records/17048028), CC BY 4.0. [Archive](research/level5/step2b/agh.zip) · [trace inventory](research/level5/step2b/startups.csv).

| Machine code | Condition | Raw files | Voltage labels |
|---|---|---:|---:|
| p0 | Healthy | 10 | 112–183 V |
| p1 | One broken rotor bar | 10 | 110–190 V |
| p2 | Two broken rotor bars | 10 | 112–182 V |
| pi | Damaged ring | 13 | 115–196 V |

The archive's opis.txt describes voltage coding. Its sample rate of 1,150.748 Hz agrees with the raw timestamp interval. Files contain time and one signal. Record duration is not acceleration time. Check transducer gain and the voltage reference before interpreting absolute values. Use healthy traces to test start detection at different settings. Keep each raw file together with its filtered and spectral derivatives. Each condition has one physical motor, so a fault comparison is confounded by machine identity.

## Dry run and supply changes

- [Vertical-farm actuator study](https://www.mdpi.com/2624-7402/8/10/441) reports mean pump powers of 78.8 W for normal operation and 47.8 W for a combined dry/low-load condition. The test allows reduced water supply as well as removal. No corresponding onset-resolved dataset was linked in its availability statement. This informs a qualitative trend only. Do not set a trip ratio from these averages.
- [Kini, Bansal and Aithal](https://researcher.manipal.edu/en/publications/performance-analysis-of-centrifugal-pumps-subjected-to-voltage-va/) report voltage variation and imbalance experiments on a centrifugal pumping system. The institutional record did not supply a matching signal archive. [Chulalongkorn thesis metadata](https://doi.org/10.14457/cu.the.2011.1403) describes experimental and simulated motor sag responses. It does not establish a pump-specific voltage sweep.
- [Vertical motor-pump testbed](https://doi.org/10.17632/x2hrn4vfrt.1) lists synchronized current and RPM but describes bearing oil pressure. This cannot substitute for water-side differential head. No raw files from these leads were counted as acquired.

## Search and verification

- [Ten DataCite dataset queries](research/level5/step2b/search.csv) returned 24 distinct DOI strings, including versions. Matching model-name queries returned zero records. The search also used manufacturer, university, thesis and paper pages. IEEE DataPort was inaccessible to web search. These results describe coverage of this search only.
- The [local evidence folder](research/level5/step2b/) retains dc0–dc9 metadata in query order, repository records and both downloaded packages. Run **python scripts/audit_step2b.py** from the project root to check published MD5 values, ZIP member integrity, raw file time axes and CSV inventories. No downloaded code is executed. Respect the noncommercial restriction on TU Graz data when sharing.
- **Level 5 remains open.** Require machine identity, independent repeat sessions at nominal and changed load and voltage, synchronized supply and current, speed, flow, suction and discharge pressure, sensor accuracy and timestamped loss of prime for a dry-run claim. Keep a complete session untouched before model fitting. If no matching public release appears, publish the simulation results and separately scoped motor tests without claiming field validation.
