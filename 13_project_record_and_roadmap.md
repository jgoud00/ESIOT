# Pump Guardian | Project record and implementation roadmap

**31 December 2026 · Simulation only · All phases closed, release waits for authors and licence**

The project asks whether a small agricultural pump can be protected using its electrical signals when supply voltage and water demand both change. The main question is now: **which electrical signal best detects a dry run when supply voltage is unstable: current, power factor or active power, with or without voltage adjustment?** The target is fewer false trips while detecting at least 95% of simulated dry runs. The [scope](07_simulation_only_scope.md) records why the question changed. The [time-based test](16_results.md) is complete in simulation, and a [supervisor](21_improvements.md) with retry and lockout uses its result.

## 1. Where the project stands

| Work | Status | What exists |
|---|---|---|
| Research protocol, screening, literature review and gaps | Completed at metadata and abstract level | [Protocol](01_research_protocol.md), [review](03_literature_review.md), [gap analysis](04_gap_analysis.md), [citation audit](08_citation_verification_notes.md) |
| Simulation scope and design | Written | [Original proposal](05_solution_proposal.md), [benchmark](06_simulation_plan.md), [scope](07_simulation_only_scope.md), [active engineering plan](09_level_5_plan.md) |
| Step 1 and Step 2 | Reference selected and initial data audited | [Equipment decision](10_reference_pump_and_data.md), [pump curves](research/level5/pedrollo_curve.csv), [coverage matrix](research/level5/coverage.csv) |
| Step 2B | Motor and startup data acquired | [Evidence review](11_step_2b_evidence.md), [43 starts](research/level5/step2b/startups.csv), [24 cycle files](research/level5/step2b/cycles.csv) |
| Step 2C | Targeted search, extraction and electrical analysis completed | [Investigation](12_step_2c_results.md), [10 operating conditions](research/level5/step2c/motor4_summary.csv), [74 trace columns](research/level5/step2c/motor4_trace_rms.csv) |
| Steady-state small test | Completed, exploratory | [Script](sim/small_test.py), [results](results/small_test.csv), [plot](results/small_test.png). Active power did best, then voltage-adjusted current, then fixed current. Assumed motor values. |
| Novelty check | Completed, rapid search | [Findings](14_novelty_check.md). Comparison still usable with a narrow claim. One thesis must be read by hand; IEEE Xplore and Scopus not searched. |
| Target-specific experimental validation | Closed without data, by decision | [Status](docs/measurement_status.md). Zero independent matched Pedrollo sessions. |
| Time-based simulation and frozen test | Completed, simulation only | [Protocol](15_test_protocol.md), [results](16_results.md), [code](sim/dynamic.py). H1, H6 and H7 supported on 400 new virtual pumps. |
| First-trip analysis | Completed, added after the test | [Rules](docs/scoring_amendment.md), [summary](results/first_trip_summary.csv), [tests](tests/test_trip_timing.py). Current methods often stopped the pump before water loss. Frozen verdicts unchanged. |
| Coupled physical model | Completed, simulation only | [Results](17_physical_model.md), [code](sim/plant.py), [values and sources](configs/). Three-phase supply, contactor, motor, water, faults and heat. 36 of 43 values assumed. |
| Numerical checks | Completed for the Python model | [Limits and verdicts](18_numerical_checks.md), [code](sim/verify.py). All passed; water energy only just when a suction valve slams shut. Repeated on the exported model in Phase 5. |
| Sensors and supervisor | Completed, simulation only | [Rules and results](19_protection.md), [code](sim/supervisor.py), [thresholds](configs/protection.json). P1–P4 held on every tick. H5 failed: 95% of dry trips within 1.77 s against a goal of 1.5 s. P5 and P6 belong to the CAN phase. |
| Improved protection | Completed, simulation only | [Results](21_improvements.md). H5 passed: 95% of dry trips within 1.08 s. No missed dry run, no false trip. Finding all currents 30% high failed its limit (71% against 80%). The first round had failed three limits. |
| Motor heating | Completed, simulation only | [Code](sim/thermal.py), [table](results/thermal.csv). All heat values assumed. Not part of the frozen test. |
| Paper draft | Drafted, needs review | [Word file](paper/dry_run_paper.docx). |
| OpenModelica and FMU route | Completed on one computer | [Exported model](20_exported_model.md), [compatibility report](results/compatibility.md). Agrees with the Python model within 1% in 24 cases. The switched load failed at 200 µs steps and passed at 20 µs. Not needed for the current paper. |
| Fault naming | Completed, simulation only | [Results](22_diagnosis.md). Better than rules (macro-F1 0.71 against 0.57). **H4 failed**: a restricted outlet cannot be named. The advice never changed a trip. |
| Messages | Completed, simulation only | [Results](23_messages.md). P5 and P6 held in 30 runs over six links. |
| 3D replay | Completed | [Page](25_replay.md). Works offline. |
| Wider benchmark | Completed, simulation only | [Results](24_benchmark.md). Five methods, five seeds. |
| Release | Code and results on GitHub, paper still a draft | [Checklist](docs/release_checklist.md). No pump protection accuracy, safety certification, hardware timing or field performance claims. |

**Level 4** is the intended coupled physical simulation. It needs a working plant with verified electrical, shaft, water and thermal interactions. **Level 5** also requires calibration and independent measured tests on the machine and operating conditions being claimed. Level 4 was reached on 31 December 2026 in simulation: the electrical, shaft, water and [heating](sim/thermal.py) parts are linked and numerically checked ([results](16_results.md)). Loss of prime is simplified and the motor and heat values are assumed. Level 5 is not complete. A motor-only success must be reported under the motor's own identity.

### Research accounting

The [screening log](research/corpus/screening_log.csv) contains 4,495 OpenAlex candidates from 60 successful searches plus 25 supplemental rows. The 4,520 decisions comprise 366 inclusions, 4,153 exclusions and one merged duplicate (M023). The corpus contains 366 distinct DOIs, 348 nonempty abstracts, 132 open-access flags and 29 manual-citation flags. P001 has a 2027 issue year and is a documented exception. The [stored DOI audit](research/corpus/doi_verification_summary.json) reports 366 resolutions at the time of checking. Resolution establishes link availability at that time. The review cites 99 records and the five rendered reports cite 100 distinct records altogether. [Usage details](research/corpus/citation_usage.json).

The literature search was selective. Counts from Step 2B and Step 2C are separate dataset search results and may overlap. Never add those counts to the paper corpus. Before submitting a publication, verify the underlying papers for quoted performance figures, record exact pages and conditions and keep the unresolved Nguyen citation out of any claim.

## 2. Reference pump and evidence boundaries

The target is a **Pedrollo F 32/160B**, three-phase, 50 Hz, 400 V line-to-line in star. The [manufacturer publication](research/level5/pedrollo_F_EN_50Hz.pdf) gives 2.2 kW output, 4.9 A listed current and a 2,900 rpm curve reference. The 230 V delta rating belongs to an alternate connection. At 415 V the chosen base gives 1.0375 per unit. Keep the 2021 selector revision separate.

- Begin with clean water and a wet pump. At 300 L/min, target 25 m total head, approximately 2.00 kW shaft input and 2.21 m chart NPSH. Water power is about 1.22 kW. At zero delivery the catalogue gives 31 m shutoff head. Shaft loss there is unknown.
- The head table supplies eight values. Seven shaft-power and suction values were digitized from curves. Derived efficiency is a consistency check. Never train on the curve and then count its fit as an independent experiment.
- Direct-on-line starting, two poles and a squirrel-cage motor are initial assumptions. Derive speed from torque and inertia. Do not force rated speed, fixed current or a predetermined fault response.
- The nominal pump does not yet have identified winding parameters, saturation, inertia, transient current, thermal constants, seal drag, loss-of-prime dynamics or a measured farm installation. Give each uncertain parameter a source, unit, admissible range, sensitivity test and owner before fitting. If no defensible range exists, flag the affected result.

### What each dataset can answer

| Evidence | Verified material | Intended use and constraint |
|---|---|---|
| [TU Graz CREATOR](research/level5/step2b/creator.json) | 3.7 kW test motor, measured circuit parameters, no-load and locked-rotor files, six drive cycles | Check the implementation of the motor equations. Different machine, vehicle-derived cycles and noncommercial terms. |
| [AGH](research/level5/step2b/agh.json) | 43 startup current traces including ten healthy starts, roughly 1,151 samples/s | Check onset detection across voltage labels. Paired shafts add inertia. Do not infer running-pump voltage response. |
| [Kirloskar study](research/level5/step2c/kirloskar_voltage.csv) | 350 V delta, 3 HP, adjustable supply. Reported 8 A at 190 V. | Compare qualitative voltage trends. No independent phase traces or confirmed constant-frequency record. No threshold transfer. |
| [NLN Motor 2](research/level5/nln_waveforms.csv) | 46 six-channel columns, including healthy and bearing conditions at 75% speed | Check electrical acquisition. Speed-matched cases have different hydraulic loads. Equipment matching is inferred. |
| [NLN Motor 4](research/level5/step2c/motor4_summary.csv) | 29 healthy columns and 45 across nine restrictions at 70% speed | Challenge fault naming. Hydraulic summaries are condition-level. No time-aligned suction pressure or confirmed cavitation onset. |
| [Delton QB-80](research/level5/qb80_groups.csv) | 180 recordings represented by 52,777 windows over nine dates, four local raw workbooks | Compare patterns under restrictions and air entrainment. Current is held RMS. Pressure conversion is unreliable. Pump identity and date can reveal labels. |
| [CIRA](research/level5/cira_audit.csv) | Eight unit-day files, 144,930 rows, 58,255 missing cells and gaps up to 172 s | Investigate missing telemetry. Three 110 kW machines cannot provide a farm motor temperature target. |
| [Oviedo](research/level5/18500146/ReadMe_RawData_HysteresisBasedStudyCavitationPump.txt) | 19-sheet acoustic workbook | Hold outside fitting and redistribution. The latest record and author README still disagree on the licence. |

The [original coverage matrix](research/level5/coverage.csv) is the initial survey. Use Step 2B and 2C as dated additions. Their data do not increase the number of independent target runs.

### Why the control logic needs an uncertainty response

Motor 4 showed 21.39 A in the healthy reference, 14.36 A with strong inlet restriction and 14.60 A with a closed outlet. Those last two values differ by about 0.24 A. The measured outlet pressures were 0 and 1.7 bar respectively. The corresponding flows were 25 and 0 m³/h. The source labels cannot prove loss of prime. Each reported current is the median across trace columns of the mean of three channel RMS values. These figures come from the external rig.

Use both cases to check whether an electrical-only classifier becomes overconfident. Keep true head and flow hidden from the classifier. An anomaly may justify a protective response even when the cause stays UNKNOWN. An alert should communicate what was observed and how certain the diagnosis is.

## 3. Implementation sequence

> **History.** Steps 3 to 8 are the original plan. Section 1 says what was done. Step 6 item 4 (fitting to measurements) was not done.

The week numbers are planning estimates from the [active plan](09_level_5_plan.md). Start at Step 3. Record the build, inputs, command, exit status, test results and failures in the handoff after each milestone. The proposed paths below describe future work.

### Step 3 • Compatibility and reproducibility • Week 1

1. Inventory Windows architecture, free disk, installed Python interpreters, compiler and OpenModelica paths. Save the list before changing anything. Python 3.12 already ran the research audits. Recheck the actual interpreter used for the simulator.
2. Use one OpenModelica compiler and one pinned Modelica Standard Library. Export a switched load as a Windows x64 FMI 2.0 Co-Simulation FMU. Record solver and tolerances. Inspect the XML, platform binary, units, causality and input types.
3. Create a separate Python environment for FMPy, numeric packages, scikit-learn, python-can and tests. Keep research dependencies and Blender's interpreter independent. Test loading, initialization, known input changes, step status, teardown and repeat execution from a fresh process.
4. Compare the same supply step and switch opening in native OpenModelica and in Python. Repeat with a motor, shaft and wet pump. Test the actual project path with spaces. Inject malformed inputs and verify a failed solve is logged and excluded.
5. Test two virtual CAN endpoints in one process. Load a local GLB in an offline Three.js viewer. Freeze versions and hashes only after tests pass. Rebuild in a clean environment and measure time and disk per simulated minute.

**Exit evidence** — Compatibility matrix, reproducible environment lock, FMU export recipe, native-versus-FMU overlay, repeatability log and resource estimate. If export fails, isolate the smallest failing model. File replay can support analysis but cannot demonstrate relay feedback.

### Step 4 • Electrical plant and shaft • Week 2

- Build one dynamic induction motor with a shared shaft, inertial load and friction. Use the CREATOR case first. Verify referred quantities, winding temperature, leakage and magnetizing curves, no-load losses and the sign convention for speed and torque.
- Use static tests and the two Artemis variants for setup, BCDC for development and both WLTP variants as proposed reserved checks. Group related derivatives and check input versus output clocks. Quantify speed, torque and power mismatch separately.
- Add a three-phase source, feeder impedance, switching delay and contactor state. Test start, rated load, coast-down, transient sag, recovery and phase loss. Verify that electrical demand can influence terminal voltage. A hardcoded inrush waveform cannot establish transient realism.
- Introduce a separate Pedrollo parameter file with all estimated values labelled. Verify per-unit scaling, phase order, direct-start assumptions and rated-slip plausibility.

**Exit evidence** — Parameter register, motor-only reference tests and energy balance, validation overlays, logged uncertainty and failing cases. Do not transfer CREATOR resistances or Grundfos inertia.

### Step 5 • Hydraulic circuit, heat and acquisition • Weeks 3–4

- Couple the pump to the rotating shaft. Combine pump head and shaft power with reservoir elevation, suction and delivery friction, fittings, pipe inertia, check valve and outlet valve. Verify the operating-point intersection for low, nominal and high static head. Derive reaction torque from the physical load, with a separate treatment of near-zero speed.
- Introduce loss of prime through the suction boundary and a documented wet-to-dry transition with residual drag. Treat partial priming, cavitation and thermal damage as uncertain wherever measurements are missing. Test wet shutoff and empty suction separately.
- Model copper, mechanical and casing losses with thermal storage and cooling. Account for loss terms once. Check coast-down against stored energy. Verify mass continuity and target integrated powered energy residual below 1% on reference runs.
- Simulate acquisition once. Test finite bandwidth, aliasing, drift, gain, clipping, quantization, jitter, dropout, channel swap and stuck values. Preserve plant truth, ideal electrical signals and sensor outputs as distinct channels.
- Compare communication steps of 200, 100 and 50 µs with identical sampling and commands. Target under 1% change in settled RMS current, speed, head and flow, under 2% in startup peak and under one decision interval in trip timing between the finest runs. Set absolute tolerances near zero.

**Exit evidence** — Coupled model, operating-point plots, dry-versus-wet state traces, conservation and convergence tests, sensor quality report. Verify physical behaviour before generating a large dataset.

### Step 6 • Scenario generation and independent validation • Weeks 5–6

1. Define each run with a stable ID, model version, parameter hashes, seed, initial state, supply profile, load, disturbances, fault onset, severity and expected observation interval. The original plan proposes 120-second runs, at least five seeds per cell and about 300 core and 600 total runs. Confirm the final count from the actual matrix and time budget first.
2. Test steady voltage, steps, ramps, oscillation, sag, recovery, imbalance and phase loss. Cross healthy operation, dry run, restriction, jam, wear and changing head with the electrical conditions. Hold out entire voltage profiles, severities, loads and parameter families. Treat combinations of faults separately.
3. Group complete related runs before a proposed 60/20/20 train, development and test split. Store the split manifest and a separate external-recording register. Restrict calibration, scaling and feature selection to training or designated calibration data. Exclude ambiguous transition windows from training and report them separately in evaluation.
4. Fit uncertain parameters only on matched calibration records. Align on an observed event with one predeclared rule. Freeze the model and preprocessing before independent testing. Specify measurement uncertainty, valid operating ranges and the number of independent sessions. Never optimize a time shift on a reserved trace.
5. Continue simulation if the required target data remain unavailable. Record each missing channel as unverified. A [request draft](research/level5/step2c/data_request.md) is ready for possible future outreach. No outreach has occurred.

| Proposed acceptance test on matched measurements | Initial target |
|---|---|
| Per-phase current, active power, head and flow | ≤5% normalized mean absolute error each |
| Speed | ≤2% normalized mean absolute error |
| Startup current peak and time to 95% settled speed | ≤10% per event |
| Temperature at the same physical sensor location | ≤5 °C mean absolute error |
| Selected measurable harmonics above noise floor | ≤15% amplitude error per harmonic |

For settled nonzero signals, divide mean absolute error by mean absolute measured magnitude. Predeclare absolute limits for near-zero values. Publish bias, worst run and uncertainty alongside averages. A failure after unsealing requires a new independent dataset for any refit. A missing signal cannot receive a pass.

**Exit evidence** — Signed-off scenario matrix, immutable split IDs, data card, measured-versus-simulated plots where justified, failure register and condition-specific validation verdict. Keep model validation and classifier evaluation separate.

### Step 7 • Rules, machine learning and communications • Weeks 7–8

- Fit the healthy reference I_ref(V) at a documented load and define r = I_meas / I_ref(V). Check the ±5% nominal-load residual goal on independent healthy simulation runs. Reject tiny denominators and extrapolation. Test high and low head before interpreting an abnormal residual.
- Start with logistic regression, then test an SVM or small MLP. Compare voltage-only compensation with causal load proxies from electrical data. Tune confidence calibration and abstention on development runs. Include an explicit UNKNOWN outcome and a missing-model test. Never feed the label, simulator state, RPM, pressure, run ID or future samples into the electrical-only model.
- Implement STARTING, RUNNING, CONFIRMING, TRIP, RETRY, LOCKOUT and SENSOR_FAULT. R0 handles invalid sensing. R1 handles supply faults. R2 handles stall or overcurrent. R3 handles sustained underload. R4 combines corroborated hydraulic evidence and classifier advice, and needs rule evidence to trip. R5 logs advisory events. Set thresholds from declared evidence and document all timer resets.
- Check P1–P6 from the benchmark. Invalid required sensing during operation must request opening by the next supervisor tick. Explicit reset is required after lockout or sensor fault. The classifier alone cannot trip or veto hard rules. A persistent qualifying R3 condition must trip within 1 s plus one supervisor tick after the defined debounce. Verify link independence and frame/state consistency. Distinguish relay command time from contact motion.
- Encode status 0x100, event 0x101, heartbeat 0x102 and command 0x200. Freeze units, scaling, signedness, byte order, CRC-8 settings, counters, overflow behaviour and timeout handling in one interface specification. Test duplicates, reordering, stale commands, corruption, outages, reconnection and full queues. The simulated ESP32 gateway translates alerts and cannot directly operate the relay.

**Exit evidence** — Rule/state table, reproducible model bundle, calibration plots, six property checks, frame test vectors and closed-loop traces. Preserve failure cases and report PC timing as PC timing.

### Step 8 • Benchmark, visualization and release • Weeks 9–10

| Comparison | What must stay comparable |
|---|---|
| B0 fixed current, B1 voltage-scaled, B2 load reference and voting | Same observation budgets and scenario families. Include the plain power limit BP. Record calibration time and label B2 as a proxy. |
| B3 compensated rules, B4 supervised classifier plus compensation | Same hard rules and sensor inputs. Isolate the contribution from classifier advice. |
| B5 ablations | Remove compensation, context, spectral features or abstention one at a time. Test confirmation length and model size. |

Freeze the protocol before opening the test set. Compare diagnoses on identical pre-trip traces. For protection outcomes, give each controller its own closed-loop run with matched initial conditions and external events. A trip changes later plant behaviour. Report misses as misses and include real denominators for hours, events, seeds and runs.

| Hypothesis | Decision to record |
|---|---|
| H1 • Fewer false trips | At dry-run recall ≥0.95, support requires a ≥50% reduction in false trips per healthy pump-hour versus B0 with a paired 95% interval excluding zero. Withdraw the claim below 25% or if the interval includes zero. Report 25–50% as a partial effect that does not meet the support criterion. Report unreachable recall or an undefined relative change when baseline trips are zero. |
| H6 • Best signal | Primary for the revised question. Active power versus voltage-adjusted current at dry-run recall ≥0.95, with the same ≥50% support and <25% withdrawal rule as H1. Supported in the [frozen simulation test](16_results.md). |
| H2 • Added context | Check a two-percentage-point gain and consistency across voltage and load splits. Predeclare the primary endpoint. |
| H3 • Compact classifier | Compare macro-F1, parameter count, stored size and PC latency. A loss over five percentage points misses the proposed criterion. |
| H4 • Fault naming | If partial-blockage naming F1 is below 0.60 or confounder confusion exceeds 30%, downgrade the claim to anomaly detection. |
| H5 • Protection behaviour | Report every invariant violation. Separate onset, confirmation, command and opening timestamps. The original target is p95 ≤1.5 s including the 1 s confirmation, with rejection over 2 s. Keep the stricter R3 timing check separate. |

Use at least five seeds, targeting ten. Pair controllers by scenario and seed. Bootstrap independent run groups and apply the original multiple-comparison correction to H1, H2, H4 and H6. Report macro-F1, per-class precision and recall, AUPRC, unknown rate, coverage versus error, Brier score, confusion matrix, p50 and p95 latency, false trips per healthy hour and counts of numerical failures. Include negative findings.

**Demonstration** — First show a healthy dip and recovery inside the permitted envelope. Repeat with lost prime and show the request, contact opening, coast-down and alert. Repeat the second case with communications disabled. The trip sequence must stay the same. Finally replay severe inlet restriction and wet outlet shutoff so the audience can see why the fault name may be uncertain.

**Viewer** — Build offline GLB assets in Blender. Drive the Three.js shaft from recorded angle, water motion from signed flow and indicators from logged events. Display synchronized waveforms, uncertainty and active protection rule. Allow pause, seek, slower playback and paired comparisons. Keep live scenario edits outside the locked benchmark. A dropped display frame must never change the simulation.

**Release evidence** — Include a clean rebuild log, dependencies and solver versions, model files, scenario manifests, data dictionary, tests, failure log, comparison tables with confidence intervals, source permissions, report and offline demo. Publish only files with appropriate redistribution rights. Label synthetic and external measurements separately in every figure. If time runs short, defer presentation polish and optional fault types first.

## 4. Integration rules and files to create

| Proposed location | Contents and authority |
|---|---|
| `plant/` | OpenModelica sources and export recipe. One coupled FMU owns all physical state. |
| `configs/` | Separate machine files, initial conditions, sensor definitions and protocol versions. Each field records SI unit, origin and uncertainty. |
| `sim/` | Python/FMPy coordinator, acquisition, features, rules, classifier adapter, CAN and gateway. The supervisor is the only writer of the contactor request. |
| `tests/` | Unit, numerical, interface, state-machine, safety and replay tests. Keep a small deterministic fixture for each. |
| `runs/<run_id>/` | Manifest, measured channels, separate truth, event log, warnings and replay data. Avoid overwriting completed runs. |
| `results/` | Tables, uncertainty, validation decisions, model cards and report figures. Record generating inputs and code revision. |
| `viewer/` | Local HTML and Three.js assets plus GLB and downsampled reads. No dependency on animation timing for numerical steps. |

Use an integer clock. At each boundary apply scheduled inputs and the previously issued command, advance the FMU once, then acquire the resulting sample. The initial 200 µs interval gives 5 kHz. Use the last 1,000 samples for each 200 ms feature window. Evaluate hard protection on a separate causal fast path. A one-second persistence test must use simulated elapsed time. Define the fast supervisor period and physical opening delay explicitly before testing.

The electrical interface uses instantaneous line-to-line volts and line amps with documented phase sequence and tap position. Reconcile external phase references before calculating power. Internally use rad, rad/s, N·m, m³/s, Pa absolute and K. Convert to display quantities only at the boundary. A quality mask must distinguish injected sensor loss from an invalid numerical solution. Abort and log a failed numerical run.

## 5. After the simulation project

If matched recordings become available, reopen the evidence audit before changing the target machine. Require repeat runs, machine ID, supply configuration, synchronized voltage and current, RPM, inlet and outlet pressure, flow, uncertainty and a verified loss-of-prime event. Record the licence and ensure calibration and independent evaluation remain disjoint. Report any validation only within the demonstrated range.

Possible later work includes hardware-in-the-loop comparison, embedded timing and memory measurements, physical CAN testing, real sensing and supervised field evaluation. These require a new scope and suitable facilities. No current artifact qualifies the design for operating equipment. A separate CFD investigation would only be useful if it supplies parameters that can be independently checked.

## 6. Maintenance

Update this record and [the handoff](HANDOFF.md) when a milestone has test evidence. Keep the [active engineering checklist](09_level_5_plan.md) aligned. For extensions to Step 2C add a new versioned evidence folder, preserve raw material and update hashes. A change to a source dataset must not silently rewrite a claimed result. All paths in section 4 are proposed until the corresponding files exist.
