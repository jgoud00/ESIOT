# Pump Guardian | Level 5 simulation plan

**Goal** — Determine which electrical signal (fixed current, voltage-adjusted current or active power) gives the fewest false trips without missing dry runs on a small agricultural pump. Build a coupled physical model, calibrate it with measured data and test it against independent recordings. A convincing animation or a high synthetic classification score cannot establish physical accuracy.

- **Status, 31 December 2026** — Closed without measurements ([why](docs/measurement_status.md)). **Level 5 was not reached.** A ticked box was done in simulation, with small differences described in the linked results ([13](13_project_record_and_roadmap.md)). An open box was not done, or only in part.
- **Scope** — Keep [the simulation-only boundary and H1–H6](07_simulation_only_scope.md) and [the benchmark methods](06_simulation_plan.md). Use existing public measurements offline. No new field trials, live machinery, physical CAN or safety certification. Document the use of external records separately from the synthetic benchmark.
- **Planning assumption** — Start with one direct-on-line, three-phase, 50 Hz squirrel-cage motor driving a centrifugal pump. Use the Pedrollo F 32/160B, 2.2 kW, 400 V star. A 415 V run is a voltage variation. The starting arrangement and internal machine parameters remain assumptions. Give any single-phase or inverter-driven system a separate model and validation report.
- **Definition** — Level 5 is a project milestone, not an industry certification. Award it only for measured channels, conditions and machines that pass the independent tests below. Report unsupported cases as exploratory.

## 1. Establish what can be validated | Week 1

**Steps 1–2C** — [Motor references](11_step_2b_evidence.md), [restriction data](12_step_2c_results.md) and [consolidated status](13_project_record_and_roadmap.md).

**Initial results** — [Equipment selection and measurement audit](10_reference_pump_and_data.md). A pump and secondary datasets have been selected. Keep the matching-machine and independent evaluation requirements open.

- [ ] Find one matching pump and motor with published ratings, pump head versus flow, shaft power or efficiency versus flow, rated speed, suction requirements and recorded operating data. Prefer records with simultaneous three-phase voltage and current, speed, flow, suction and discharge pressure, timestamps and fault annotations. Include source impedance and pipe geometry where available.
- [x] Complete the initial source inventory, recorded checksums and three local audit scripts. Keep missing values and licensing conflicts visible.
- [ ] Audit each source for licence, revision, machine ID, drive type, supply, sampling rate, instrument uncertainty, units, operating points, repeat runs and usable fault labels. Record every parameter as measured, manufacturer-specified, fitted or assumed. Give estimates plausible bounds.
- [x] Inspect [University of Twente pump recordings](https://research.utwente.nl/en/datasets/motor-current-and-vibration-monitoring-dataset-for-various-faults/) for electrical comparisons. Channel checks are complete. The drive topology remains unverified and there is no controlled voltage sweep. The [CIRA dataset](https://zenodo.org/records/18479728) describes 110 kW motors and eight files across units A–C. Reserve it for industrial context. Do not transfer its absolute targets to a small farm pump.
- [ ] Before fitting, split complete recording sessions into calibration, development and sealed evaluation groups. Keep derivatives of one recording together. Store file checksums, split IDs and allowed uses. Prefer independent repeat sessions at nominal voltage, changed voltage and changed hydraulic load. Require matched fault recordings for any fault-specific physical claim.
- [x] Produce a [coverage table](research/level5/coverage.csv) with one row per machine, regime and signal. Record the source, independent run count, uncertainty, acceptance limit and verdict. A pump curve used for fitting cannot also serve as independent validation.
- **Decision** — If matched recordings are missing, continue the coupled Level 4 simulation. Report any independently supported subsystems separately. If recorded voltage never varies, the voltage robustness claim remains simulation-only. Never combine unrelated machines into one measured reference.

## 2. Assign one owner to each task

| Owner | Sole responsibility | Boundary |
|---|---|---|
| OpenModelica + Modelica Standard Library | Solve grid, motor, shaft, pump, water circuit, heat and physical contactor dynamics together | Export one Windows x64 FMI 2.0 Co-Simulation unit (FMU) with its own solver. Keep the native model as a numerical reference. |
| Python 3.12 x64 + FMPy | Schedule experiments, advance the FMU, apply input events and record outputs | One coordinator owns simulation time. No second integration of plant states in Python. |
| NumPy, SciPy and pandas | Simulate acquisition, fit parameters offline, extract features and analyse results | Exchange numeric arrays and versioned files. Never replace plant outputs with fault-specific current templates. |
| scikit-learn | Train, calibrate and evaluate small classifiers | Return probabilities and an advisory label or UNKNOWN. No relay access. |
| Python supervisor | Enforce R0–R5, trip, retry and lockout | Sole writer of the contactor request. The FMU determines physical contact state. |
| python-can VirtualBus + Python gateway | Exercise frame encoding, loss, heartbeat and farmer alerts | Both endpoints run on one channel in the same Python process per run. No physical bus timing claims. |
| Blender → GLB → Three.js | Author the pump geometry offline and display recorded results | Blender is a build tool. The viewer reads time-stamped data and never runs physics or controls the relay. |
| pytest | Run contract, numerical, safety and reproducibility tests | Run headless without a browser, broker or GPU. |

- **Keep out of the core build** — MATLAB, Simulink, Wokwi, a second Modelica runtime, OpenFOAM, Streamlit, a database and a cloud service. A future CFD study may supply reviewed offline parameters. It must not become a second live hydraulic solver.
- **Evidence for the interfaces** — [OpenModelica FMI export](https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/fmitlm.html), [FMPy manual stepping example](https://github.com/CATIA-Systems/FMPy/blob/main/src/fmpy/examples/custom_input.py), [Modelica shaft-driven pump](https://doc.modelica.org/Modelica%204.0.0/Resources/helpDymola/Modelica_Fluid_Machines.html), [virtual CAN limitations](https://python-can.readthedocs.io/en/stable/interfaces/virtual.html) and [Three.js GLTFLoader](https://threejs.org/docs/pages/GLTFLoader.html). These describe interfaces. The tests below establish whether the selected builds work together.

## 3. Prove compatibility before modelling the full pump | Week 1

- [x] Use one stable Windows x64 OpenModelica installation with its matching compiler. Pin one compatible Standard Library version. Build in a short local path and test from the actual project path with spaces. Avoid global compiler and DLL search-path changes.
- [x] Isolate the simulator in its own Python 3.12 x64 environment. Leave the existing research scripts and Blender's bundled Python independent. Resolve the core dependencies together, run dependency checks and lock exact versions and hashes after passing tests. Record OS, compiler, library, solver, FMU build flags and package versions.
- [x] Export a minimal switched electrical load, then a representative motor with shaft and wet pump. Inspect the FMU metadata for FMI 2.0 Co-Simulation, win64 binary, input/output names, types, causality and units. Reject a Model Exchange-only export. Select and verify the internal solver explicitly, starting with CVODE where supported.
- [x] From FMPy, initialize, start, apply a sag, restore supply, open the contactor, check current decay, terminate and repeat in a fresh process. Compare with native OpenModelica using exactly the same prescribed event times. Check missing DLLs, solver failures and repeatability. Test a malformed input and a failed step. Mark failed runs invalid and retain logs.
- [x] Exercise one virtual CAN event and timeout in the same process. Load one local GLB and trace in an offline browser using a local static server. Pin Three.js core and addons to the same release. Use uncompressed GLB initially to avoid decoder dependencies.
- [x] Rebuild in a clean environment from the lock and repeat. Log pass/fail per component in a compatibility matrix. Measure wall time and disk use per simulated minute before scheduling large sweeps.
- **Stop condition** — If the coupled FMU fails, isolate the failing component in a minimal model, check initialization and solver settings, then retest. Native Modelica export to a trace file can support offline analysis while blocked. Label this as replay only. It cannot prove that a trip changes the running plant.

## 4. Freeze the signal and timing contract

- **Inputs** — A versioned scenario file specifies motor and pump IDs, seed, event ticks, supply magnitude in per unit of rated line-to-line RMS, frequency in Hz, phase disturbances, valve fraction in [0,1], source level in m and mechanical disturbances in N·m. The supervisor supplies a separate Boolean contactor request. Generate the AC waveform inside the plant.
- **Measurement path** — Define voltage tap location and phase sequence. Use instantaneous terminal line-to-line voltages Vab, Vbc, Vca in V and line currents Ia, Ib, Ic in A. Keep RMS and peak fields distinct. For a three-wire system compute total power with a consistent two-wattmeter convention, for example Vab × Ia − Vbc × Ic. Test against a balanced load with known power factor.
- **Truth path** — Store shaft angle in rad, speed in rad/s, torque in N·m, flow in m³/s, absolute pressure in Pa, temperature in K, fault onset, severity and actual contact state separately. Convert to RPM, L/min, bar and °C only for display. Test that the classifier cannot see truth, future data, file names or scenario IDs.
- **Clock** — Start with a 200 µs communication interval and 5 kHz acquisition. Use integer ticks and derive FMI time from tick × interval. The internal solver may substep. At tick k apply scheduled inputs and the existing relay request, advance once, then sample at k+1. Newly computed requests take effect at the next interval boundary. Never advance the model from wall time, CAN timestamps or animation frames.
- **Timing** — Evaluate sensor validity and hard protection on the fast path as samples arrive, with explicitly specified causal filters and delays. Feature windows contain 1,000 past samples (200 ms, ten cycles at 50 Hz). Use a 200 ms classifier stride initially. Count one second of sustained qualifying evidence in simulation time. Reset on recovery or invalid input. Log onset, first evidence, confirmation, command, contact opening and alert separately.
- **Files** — Store each run under a unique ID with a versioned JSON manifest, numeric NPZ traces, separate truth data, event log and downsampled JSON replay. Record checksums, seeds, parameter sources, steps, thresholds and code revision or source hash. Reject missing fields, bad units, non-finite plant states and out-of-order timestamps. Mark intentional sensor dropouts explicitly.

## 5. Build and verify the plant | Weeks 2–4

- [x] **Week 2, electrical and mechanical** — Model three-phase source impedance, cable losses, contactor, dynamic induction machine, inertia, friction and shaft coupling. Include starting current, slip and torque transients. Verify no-load, rated load, acceleration, coast-down, phase sequence, sag and recovery. Avoid unconditional slip clipping or assuming current always changes monotonically with voltage.
- [x] **Week 3, hydraulics** — Connect the motor shaft to the pump so hydraulic torque feeds back into motor speed. Use measured head and power curves, reservoir level, suction and delivery elevation, pipe friction, local losses, fluid inertia, check valve and delivery valve. Verify the pump/system curve intersection at several speeds and valve settings. Test zero speed, startup against static head and zero delivery flow without division by zero. Preserve shutoff losses.
- [x] **Week 4, thermal and sensors** — Couple copper and mechanical losses to a thermal network with ambient cooling and temperature-dependent winding resistance. Avoid counting losses twice. Add sensor bandwidth, gain, offset, saturation, quantization, jitter and noise only once. Check aliasing with oversampled reference traces before accepting spectral features.
- [x] **Fault causes** — Sweep discharge restriction from 10% to 60% with a defined valve characteristic. Separate suction restriction, high static head, shutoff, mechanical jam, wear, electrical imbalance, phase loss and sensor failure. Compare healthy voltage changes with a fault at the same voltage. Include combined faults and recovery.
- [x] **Dry run and cavitation** — A flooded, single-phase liquid pump model alone cannot validate loss of prime. Add a documented transition from wet to partially primed to dry operation with defensible residual drag and thermal losses. Compare available and required suction head for cavitation risk. Treat unknown two-phase behaviour and unmeasured vibration signatures as uncertain. Never inject a class-specific spectral marker directly into measured current.
- **Numerical acceptance** — Compare native and exported models under the same prescribed inputs. Repeat at 200, 100 and 50 µs communication steps, retaining identical physical sampling and controller cadence. Tighten internal tolerances separately. Initial targets are under 1% change in settled RMS current, speed, head and flow between the finest two runs, under 2% in startup peak and under one controller decision interval in trip timing with unchanged event order. Use rated-scale absolute tolerances near zero. Investigate missed events even if averages pass.
- **Conservation** — Check mass continuity and integrated energy from electrical input through stored energy, hydraulic work and losses. Define the control volume and sign convention first. Target residual below 1% of input energy over powered reference runs. Check zero-input coast-down against initial stored energy. Report residuals and every failed run.

## 6. Calibrate and challenge the model | Weeks 5–6

- [ ] Fit bounded parameters on calibration recordings only. Fit steady pump curves and motor losses first, then transients and thermal constants where recordings permit. Track unidentifiable parameters as ranges. Compare results across plausible parameter sets and the original ±20% sensitivity study where physically valid.
- [ ] Match voltage waveforms, load, starting state, temperature, sensor bandwidth and sample rate. Align to an observed event using a rule fixed on development data. Do not shift each test waveform to minimize error.
- [ ] Freeze model, processing, tolerance definitions and test IDs before evaluating independent recordings. Record the denominator, instrument uncertainty and operating range for each metric. A missing measurement receives **unverified**.
- [ ] Evaluate the proposed limits below per regime. Use the mean absolute error divided by the mean absolute measured magnitude for nonzero steady signals. Use absolute error near zero with a predeclared instrument-based limit. Evaluate peaks and durations per event. Report run counts, worst cases, bias, uncertainty and overlays as well as averages.

| Measured quantity | Proposed initial acceptance limit |
|---|---|
| Settled line RMS current per phase and active power | ≤5% each |
| Settled shaft speed | ≤2% |
| Settled head and flow | ≤5% each |
| Starting current peak and acceleration time to 95% of settled speed | ≤10% each |
| Temperature at a matching sensor location | ≤5 °C mean absolute error |
| Selected harmonics above the instrument noise floor | ≤15% amplitude error per selected harmonic |

- **Level 5 decision** — For the coupled pump claim, require independent electrical, speed and hydraulic measurements on the same machine across nominal and changed load and supply, plus transient records for any transient claim. Require measured dry-run onset and current response for a dry-run realism claim. Publish pass, fail or unverified for each condition. A failed test remains in the report. Any refit needs a new untouched evaluation set. These limits are engineering proposals, not measured results.

## 7. Close the protection loop and evaluate AI | Weeks 7–8

- [x] First run a voltage sag and recovery with healthy water delivery, then repeat with loss of prime at the same voltage. Compare measured current, healthy reference, residual, speed, flow and trip decision on one plot. Demonstrate that a confirmed trip opens the contactor and the shaft coasts down. Check that restoring voltage cannot bypass lockout.
- [x] Fit I_ref(V) on healthy training runs at a defined load. Compute r = I_meas / I_ref(V) using matching RMS definitions. Flag out-of-range voltage, tiny denominators and invalid sensors. Check the original ±5% residual target at nominal load on independent healthy simulation runs. Vary head separately to test ambiguity.
- [x] Implement R0–R5 and P1–P6 from the original protocol. Test simultaneous faults, post-sag grace, intermittent evidence, retry limits, manual reset, stale signals, sensor failure, classifier failure and UNKNOWN. The classifier may advise R4. It cannot override hard trips. A communication outage cannot prevent local protection.
- [x] Keep CAN status 0x100, event 0x101, heartbeat 0x102 and command 0x200. Define payload length, byte order, scaling, sequence, checksum and timeout before coding. Inject deterministic delay, loss, corruption, duplicates and stale commands using simulation ticks. Reject unsafe commands. Run the gateway and supervisor endpoints in one process with separate bus instances. Verify unchanged local trip timing with the gateway disconnected.
- [x] Train logistic regression first, then compare SVM or a small MLP. Use the original 60/20/20 grouped synthetic split with held-out operating profiles. Group related seed variants and overlapping windows together. Keep the external physical evaluation separate. Select thresholds and UNKNOWN behaviour on validation only.
- [ ] Compare B0–B5 and BP on identical pre-trip traces for diagnostic metrics. For closed-loop outcomes, rerun each arm from matching initial conditions with identical external disturbances and seeds. After a trip the trajectories can diverge. Never reuse another controller's post-trip waveform as a live response.
- [ ] Freeze H1–H6, thresholds, seeds and exclusions before the final test. Use at least five seeds, target ten. Report false trips per healthy pump-hour at dry-run recall ≥0.95, onset-to-trip and confirmation-to-trip latency, macro-F1, AUPRC, confusion including UNKNOWN, coverage, calibration, paired run-level confidence intervals and the planned multiple-test correction. Report missed trips separately. If the recall target is unreachable, say so. Label all controller scores **simulation-only**.

## 8. Demonstrate and release | Weeks 9–10

- [x] Build an offline Three.js replay of the tank, valve, motor, shaft, pump, pipes and contactor. Drive shaft position from recorded angle, flow cues from signed flow, water level from the reservoir and alarms from event timestamps. Preserve event boundaries and transient peaks when downsampling. Mark slow motion and unvalidated effects visibly.
- [x] Provide pause, scrub, side-by-side baseline comparison and synchronized traces (runs F and G of the [replay](25_replay.md); no interactive experiments are offered). For interactive experiments, collect scenario edits into a new validated input file, run the same coordinator and load the new result. Keep edited demos outside the locked benchmark. A dropped display frame must never alter physics.
- [x] Package model sources, pinned dependencies, setup and rebuild instructions, test fixtures, data provenance, split manifest, reproducible experiment command, failed-run log, validation matrix, controller report and offline replay. Respect source redistribution licences. Verify one clean rebuild and one complete replay with networking disabled after dependencies are staged.
- [x] Prioritize measured validation, solver checks and protection tests if the schedule slips. Defer graphics and extra fault classes first. The ten-week estimate depends on data access and measured simulation throughput.

## First demonstration to build

- **Case A** — Start a primed pump and apply a recoverable supply dip inside the allowed protection envelope. Show the voltage, current, residual and recovery.
- **Case B** — Repeat the same supply trace and remove suction after recovery. Show hydraulic torque, measured current, confirmation timer, trip request, contact opening, coast-down and alert.
- **Case C** — Repeat B with all CAN messages dropped. The local trip sequence must match B. Record the missing remote alert.
- **Evidence** — Save synchronized traces, assertions and manifests for all three. Call this an integration demonstration until the corresponding measured-data tests pass.
