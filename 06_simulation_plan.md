# Simulation and Evaluation Plan: Pump Guardian

> Retain the scenario design, baseline comparisons, safety properties and metrics below. Reports 09 and 13 replace the earlier schedule, Python plant and generated fault signatures with a coupled OpenModelica plant and Python coordinator. The research question was revised on 31 December 2026: see section 2.0 of `07_simulation_only_scope.md`. H6 and the power-limit arm (BP) were added with it.

**Project:** Edge-AI Pump Guardian — voltage-compensated fault diagnosis and protection for small farm pumps  
**Phase:** Simulation-only (no real pump, water, mains hardware, or field data in this phase)  
**Companion documents:** `04_gap_analysis.md` (hypotheses H1–H5), `05_solution_proposal.md` (architecture), `07_simulation_only_scope.md` (claim boundaries)

---

## 1. Purpose and experimental logic

The simulation must answer one central question rigorously:

> Under controlled voltage variation, unbalance, sags, and load/head changes, does a voltage-compensated current diagnosis with a deterministic safety supervisor and a tiny abstaining classifier outperform fixed-limit and simple voltage-scaled protection on the same pump-fault scenarios — and for which fault classes does the evidence stop supporting naming?

The study is designed as a **controlled benchmark**, not a demonstration. It has four experimental blocks:

1. **Baseline and calibration block (RQ1):** build healthy calibration data across voltage/load conditions; fit `I_ref(V)` and compare fixed, voltage-scaled, and learned baselines on healthy runs.
2. **Detection and comparison block (RQ2, RQ4):** inject dry-run, jam/blockage, supply-fault, and confounder scenarios; compare B0–B4 on identical runs and splits.
3. **Fault-naming block (RQ3):** evaluate the tiny classifier with abstention on separable and ambiguous classes (especially blockage and cavitation), including confounder scenarios.
4. **Supervisor/resource block (RQ4, RQ5):** fault-inject sensors, communication, and model abstention; verify state-machine safety invariants and PC-emulated resource budgets.

All primary endpoints and thresholds in §10 are fixed before the final test run.

---

## 2. Software architecture and reproducibility

### 2.1 Proposed package layout

```
pump_guardian/
  sim/
    config.py          # defaults and YAML loaders
    pump.py            # pump/system curves, affinity scaling
    motor.py           # steady-state/dynamic induction motor model
    supply.py          # balanced/unbalanced/sag/swell/single-phase voltage profiles
    faults.py          # dry-run, blockage, cavitation, wear, sensor faults
    sensors.py         # ADC/noise/dropout/fault injection
    features.py        # window features (200 ms, 50 Hz, 10 cycles)
    baseline.py        # I_ref(V), r(t), calibration/extrapolation
    classifier.py      # tiny models, abstention/calibration
    supervisor.py      # fixed-priority rules + state machine
    can_bus.py         # virtual CAN encode/decode/heartbeat
    gateway.py         # ESP32 alert logic (Python twin of Wokwi demo)
    scenarios.py       # seeded scenario generator
    runner.py          # run manifests, data writer, split assignment
    metrics.py         # event/window metrics, CIs, plots
  configs/             # motor/pump/scenario/threshold YAML files
  tests/               # unit + property + invariant tests
  results/             # metrics, tables, figures, run manifest
```

Primary stack: Python 3.12, NumPy/SciPy, scikit-learn (classifiers), PyYAML, pytest, `python-can` virtual bus for the CAN demo. No paid or proprietary tools are required. Simulink is optional for a small cross-check of motor/pump dynamics; Wokwi is optional for the ESP32 alert display.

### 2.2 Reproducibility contract

- Every run has a `run_id`, scenario config hash, seed, code version, and split label (`train`/`val`/`test`).
- One command regenerates the scenario manifest, datasets, baselines, final results tables, and figures from seeds.
- Final test set is evaluated once after model/threshold freeze; any later change is recorded as a new experiment version.
- Abstract data and metadata are not modified; simulator outputs are written separately under `sim/` and `results/`.

---

## 3. Simulator specification

### 3.1 Time bases

| Layer | Resolution | Rationale |
|---|---|---|
| Supply profile | 1 ms (interpolated from scenario events) | Capture sags, steps, re-acceleration |
| Mechanical dynamics | 1 ms (Euler/RK4) | Motor–pump speed/torque transients |
| Current waveform synthesis | 5 kHz (1000 samples per 200 ms window) | 10 cycles at 50 Hz; supports harmonic/spectral features |
| Feature/supervisor tick | 200 ms | 10-cycle RMS; matches one-second = 5-window confirmation |
| CAN status period | 200 ms | Deterministic heartbeat demonstration |
| Run length | 120 s baseline; 60–180 s range | Start, healthy, onset, fault persistence, retry/recovery |

A full electromagnetic transient simulation is not required for every run. The primary engine uses a **hybrid quasi-steady model**: mechanical speed/torque dynamics plus an equivalent-circuit current magnitude map, with synthesised waveform harmonics/modulation informed by fault mode parameters. For a validation subset, the same scenarios may be cross-checked in Simulink or a dq-frame model; discrepancies are reported rather than hidden.

### 3.2 Pump model parameters and equations

Use dimensionless curves or the quadratic form:

- `H_p(Q, N) = a0 N² − a1 N Q − a2 Q²`
- `H_sys(Q) = H_st + k Q²`
- Solve for `Q*` by root finding on the physically meaningful branch; `H* = H_sys(Q*)`.
- `P_h = ρ g Q* H* / 3600` (Q in m³/h, H in m, P in W), `T_L = P_h / (η_p ω)`.
- Nominal operating range (simulation defaults, not universal claims): 0.75–3.7 kW motors; 5–30 m³/h; 10–40 m head; 45–70% pump efficiency. Exact defaults and ranges live in `sim/configs/` and are justified as representative small farm-pump values, then varied in sensitivity runs.

Fault transformations:

| Condition | Pump/load change | Current expectation after compensation |
|---|---|---|
| Healthy | Nominal curves | `r ≈ 1` |
| Dry run | Hydraulic load factor reduced substantially; flow → 0; torque falls (parameter range e.g. 0.2–0.5 of nominal hydraulic load) | `r < 1` (magnitude depends on magnetising current) |
| Jam / blockage | System resistance `k` or static head increased; flow reduced; torque may rise or shift; severities 10–60% area reduction | `r > 1` for high-head/closed-valve cases, but may be near 1 or below for some operating points |
| Closed valve | `k → high`, flow ≈ 0 | High or moderate current depending on pump curve; confounder for jam/blockage |
| Cavitation (incipient/developed) | Slight head/flow degradation; torque modulation/noise at blade-pass and broadband frequencies | RMS `r` near 1; spectral/noise features change |
| Impeller wear | Curve coefficients degrade gradually; efficiency drops | Slow drift in `r` and spectral shape |
| Bearing wear (optional) | Periodic torque modulation at defect frequencies | Subtle sidebands; advisory class only |
| Load/head variation | `H_st` and `k` vary across low/nominal/high | `r` changes with load even at constant voltage; dominant confounder |

All fault parameter ranges must be recorded in a data card. Where literature abstracts do not provide exact parameters, values are clearly marked as simulation assumptions, not measured facts.

### 3.3 Motor and supply model

- **Equivalent circuit:** stator resistance/reactance, referred rotor resistance/reactance, magnetising reactance; Thevenin torque and current equations; mechanical inertia and friction. Defaults are typical small induction-motor values, documented and varied ±20% in sensitivity analysis.
- **Dynamic modes:** normal running, start-up/inrush, voltage sag with re-acceleration, single-phasing fault. Post-sag currents may exceed normal levels [227, 270]; the simulator explicitly generates the re-acceleration peak so the supervisor's grace logic can be tested.
- **Balanced voltage variation:** slow ramp, step, oscillation across 0.80–1.15 p.u.; voltage measurement includes sensor noise.
- **Unbalance (three-phase):** negative-sequence factor 0–8%; model increases negative-sequence current and heating/derating consistent with unbalance literature [226, 239]; voltage and current measurement features include unbalance.
- **Sag/swell:** depth 0.5–0.9 p.u. and duration 0.1–2 s, plus recovery.
- **Single phasing:** one phase lost; if the supervisor model is three-phase, detect via voltage/current unbalance; if single-phase pump variant is used, this is out of scope and documented.
- **Current waveform:** fundamental RMS from the motor map plus harmonics (5th/7th etc.), fault-induced sidebands/noise (cavitation), and bearing modulation where enabled. Waveform synthesis parameters are recorded per scenario.

### 3.4 Sensor and data-quality model

- Three-phase or single-phase voltage/current channels as configured; ADC quantisation (12-bit), noise (SNR range e.g. 40–60 dB), optional bias/drift.
- Sensor fault injection: stuck value, dropout/zero, gain error, high noise, voltage/current channel swap, timestamp jitter.
- Window losses: dropped samples or delayed windows to test supervisor robustness.

### 3.5 CAN and gateway simulation

- `python-can` virtual bus with periodic status (`0x100`), event (`0x101`), heartbeat (`0x102`), command (`0x200`) frames and CRC-8.
- Fault injection: lost frames, corrupted CRC, bus-off intervals, gateway offline; supervisor must keep local protection and buffer events (bounded) with sequence numbers.
- Gateway maps fault class/rule to farmer-friendly alert text and stores an alert log with evidence (timestamp, state, `r`, voltage, confidence). Wokwi ESP32 demo, if built, must decode the same payload schema and display the same alerts; it is a demo, not evidence of hardware performance.

---

## 4. Datasets and scenario design

### 4.1 Runs and labels

Each run is a 120 s (default) time series with a `run_id`, pump/motor parameters, voltage profile, load profile, fault/confounder type and severity, onset time (if fault), and seed. Ground truth includes:

- window-level state label (for training/evaluation) with a transition guard band (e.g., ±1 s around onset excluded from training and reported separately);
- event-level label with physical onset, detected event time, and trip time;
- confounder labels for load/head changes and closed-valve scenarios.

### 4.2 Scenario matrix

**Core factorial (H1/H2 primary):**

- Conditions: healthy, dry run, jam/blockage (one moderate severity, e.g., 40%), supply fault (undervoltage/sustained sag, overvoltage, unbalance/single phasing subset).
- Voltage profiles: nominal; slow ramp 0.85→1.12 p.u.; step +10%; step −15%; oscillation ±6%; unbalance 4% (three-phase); sag 30% for 0.5 s; maybe 6–7 profiles.
- Load/static head: low, nominal, high (3 levels).
- Minimum 5 seeds per cell; target ≥300 core runs.

**Extended/confounder set (H3/H4 and fault naming):**

- Blockage severity: 20%, 40%, 60%; closed valve; low-head/high-flow operation; high-head/low-flow operation.
- Cavitation: incipient and developed; varying flow coefficients.
- Impeller wear: mild and moderate; bearing modulation optional.
- Sensor faults: current stuck, current dropout, voltage dropout, noise bursts; some during healthy operation and some during fault.
- Communication faults: CAN loss, corrupted frames, gateway offline.
- Unseen-condition test splits: hold out entire voltage band (e.g., 0.90 p.u. ramp segment or 6% unbalance), a fault severity (e.g., 60% blockage), and a pump parameter set.
- Target total ≥600 runs (core + extended + safety tests). The exact matrix is fixed in a manifest before final runs.

### 4.3 Splits and leakage prevention

- **Run-wise split:** all windows from a run belong to exactly one split.
- **Stratified by condition, voltage profile, and fault severity.**
- **Primary split:** 60% train / 20% validation / 20% test (by run), with test kept locked until final evaluation.
- **Generalisation splits:** `unseen-voltage` (held-out voltage band/profile), `unseen-load` (held-out static-head level), and `unseen-severity` (held-out blockage severity or fault magnitude). Models are trained on the remaining runs and evaluated on the held-out group.
- No random window splitting for any headline metric. A window-random split may be run only as a leakage demonstration and labelled as such.

---

## 5. Features and baseline models

### 5.1 Window features

From 200 ms windows (10 cycles at 50 Hz):

- Current: RMS, peak, crest factor, THD, selected harmonics (2nd–7th), noise floor, sideband/PSD foot energy around fundamental, current unbalance (three-phase).
- Voltage: RMS, deviation from nominal, unbalance factor, sag depth/duration, waveform quality/THD.
- Baseline: `I_ref(V)`, `r` mean/min/max/std, residual `I − I_ref`, slope over last 5 windows.
- Transient/context: time since start, inrush ratio, post-sag flag/time, recent stability (rolling std of `r`), phase label (STARTING/RUNNING/CONFIRMING).

All features are causal within the window; no future information leaks into a decision.

### 5.2 Baseline implementations

| Arm | Training/calibration | Threshold/decision | Notes |
|---|---|---|---|
| **B0 Fixed limit** | Calibrate nominal healthy steady current from healthy training runs at nominal voltage | Lower/upper limits chosen on validation only | Mirrors fixed-threshold controllers [92] |
| **B1 Voltage-scaled limit** | Fit simple linear scaling of healthy current with voltage | Limit = scaled nominal + validation margin | Fair simple alternative to physics baseline |
| **B2 Load-reference + voting proxy** | Active-power-style reference after a shortened simulated reference period (30 s vs 30–60 min in [12]); tolerance bands "less/normal/more"; 2-of-3 voting | Trip when two of three votes exceed tolerance | Tsvetkov-inspired proxy; abstract-level only, not exact reproduction |
| **BP Power limit** (added 31 December 2026) | Healthy active power at nominal voltage and normal load | Trip when power stays below a fixed share of that value | Same voltage and current sensors as B4; tests H6 |
| **B3 Rule-only supervisor** | `I_ref(V)` polynomial from healthy calibration; no classifier | Fixed-priority rules + one-second confirmation + state machine | Tests whether AI adds value |
| **B4 Proposed** | `I_ref(V)` (plus `u` if unbalance available); tiny classifier on features with abstention | Supervisor rules + classifier advisory; one-second confirmation | Primary arm |
| **B5 Ablations** | B4 minus voltage compensation; B4 minus spectral/load features; B4 without abstention; larger MLP/1D-CNN | Same supervisor | Isolate contributions |

For every threshold-based arm, thresholds are selected on **validation** healthy/fault runs under a stated criterion (e.g., false-alarm budget ≤1 alarm per pump-hour on healthy validation runs) and then frozen; recall and latency are measured on test. Threshold choice is reported so no arm gets an unfair oracle threshold.

### 5.3 Classifier details

- Models: logistic regression, linear SVM, small MLP (e.g., 12–20 inputs → 16 hidden → 6 classes), optional 1D-CNN on raw window features only if within PC-emulated budget.
- Class set: `HEALTHY`, `DRY_RUN`, `JAM_OR_BLOCKAGE`, `CAVITATION`, `SUPPLY_FAULT`, `UNKNOWN` (abstention); optional `BEARING_WEAR` only if supported by scenarios.
- Class imbalance handled via class weights or metric choice; no test-time resampling.
- Abstention: confidence threshold and/or OOD score selected on validation; report coverage–risk curve, unknown rate by class, and calibration (ECE, Brier). Temperature scaling may be fit on validation only.
- Supervised training uses windows from training runs only; validation used for hyperparameters, calibration, and thresholds; test run once.

---

## 6. Supervisor verification plan

### 6.1 Unit and transition tests

- Exhaustive test of every allowed transition and every forbidden transition (e.g., `TRIP → RUNNING` without manual reset/retry must fail).
- Timer tests: one-second confirmation equals 5 consecutive 200 ms windows; confirmation resets or accumulates per specified policy; no off-by-one.
- Retry tests: transient dry-run allows configured retries with cool-down and voltage check; hard supply/sensor fault goes directly to `LOCKOUT`; manual reset required after lockout.
- Post-sag grace: recovery current above normal does not falsely trip as jam if it decays within the grace window; if it persists, the correct trip occurs.
- Rule priority: inject simultaneous conditions (e.g., low current + undervoltage; high current + sensor fault) and verify precedence.

### 6.2 Property-based and fault-injection tests

Properties to assert over all runs:

1. **P1 (fail-safe):** If the relay is on and current/voltage sensing required for protection becomes invalid, then within one supervisor tick the relay is opened and state is `SENSOR_FAULT` or `LOCKOUT`.
2. **P2 (no uncommanded restart):** From `LOCKOUT`/`SENSOR_FAULT`, state does not leave to `STARTING`/`RUNNING` without an explicit manual reset input.
3. **P3 (trip authority):** No classifier output can prevent a hard rule (R0–R2) trip, and no classifier output alone can trigger a trip.
4. **P4 (bounded confirmation):** A persistent R3 dry-run condition trips within `1.0 s + one tick` (excluding sensor debounce) when the state is `RUNNING`.
5. **P5 (link-loss independence):** Loss of CAN/gateway does not change relay trip behaviour; events are buffered up to capacity and sequence numbers remain monotonic until wraparound.
6. **P6 (heartbeat/state truth):** Every CAN status frame is consistent with the internal state; CRC/sequence checks reject corrupted/replayed frames in the gateway.

Fault injection runs cover stuck/dropout/biased sensors, noisy bursts, sag/recovery, packet loss/corruption, and model forced abstention. Safety tests are simulated; they are not a substitute for hardware safety validation.

---

## 7. Metrics

### 7.1 Detection and classification

- **Event-level recall per fault class:** fraction of fault runs where the correct trip/alert occurs within the event window. Primary classes: dry run, jam/blockage, supply fault; cavitation reported as advisory detection.
- **Window-level macro-F1 and per-class precision/recall/F1** on test runs (with transition guard band).
- **AUPRC and AUROC** for (a) healthy vs any fault, (b) healthy vs blockage (anomaly detection), and (c) blockage vs confounders (naming difficulty). AUPRC is primary because prevalence is low.
- **Confusion matrix** at event and window level, with explicit `UNKNOWN` row/column.
- **Abstention metrics:** coverage (% decided), selective accuracy/risk, unknown rate per class; for cavitation and blockage, report the fraction that the system correctly abstains on rather than mislabels.
- **False alarms per pump-hour:** total false trip events on healthy test runs divided by healthy pump-hours; also window-level false-positive rate and false-alarm type (voltage-only vs load-only).
- **Fault detection latency:** time from physical fault onset to (i) supervisor entry into `CONFIRMING`, (ii) `TRIP`/alert; report p50/p95/mean, separated by class and hard vs confirmed rules. Include the intentional 1 s confirmation in reported trip latency.
- **Retry/lockout correctness:** fraction of transient dry-run runs that restart successfully after water returns; fraction of persistent dry-run runs that lock out; fraction of hard faults that do not auto-retry.

### 7.2 Safety, robustness, and resource metrics

- **State-machine:** transition coverage, property-test pass rate, fault-injection pass rate.
- **Robustness curves:** performance vs voltage deviation (−20% to +15%), unbalance (0–8%), static-head level (low/nominal/high), SNR, calibration extrapolation distance, and sensor fault type.
- **PC-emulated resource profile:** parameter count, model size (FP32 and simulated INT8), feature extraction + inference time per window p50/p95 in the Python environment, estimated duty-cycle budget against 200 ms tick. Explicitly labelled **PC-emulated, not MCU-measured**. If TFLite Micro export is done, report file size only; no hardware timing claim.
- **CAN/gateway:** event delivery rate, corrupted-frame rejection, queue capacity, time-to-alert in simulation.

### 7.3 Statistical analysis

- Primary comparisons use **≥5 seeds** (target 10 if runtime allows), with runs as the unit for event-level metrics.
- Report mean ± standard deviation and **bootstrap 95% confidence intervals** over runs (cluster bootstrap by run and seed where appropriate).
- H1/H2 comparisons are paired by scenario/seed where possible; report the paired difference and CI. For proportions, use cluster-aware bootstrap rather than naïve window-level tests.
- Multiple primary comparisons use Holm–Bonferroni control within the pre-registered family (H1: false-alarm reduction at matched recall; H2: macro-F1/AUPRC improvement; H4: blockage naming vs anomaly).
- Sensitivity analysis varies motor/pump parameters ±20% in a subset to show whether conclusions are parameter-dependent.

---

## 8. Pre-registered hypotheses and decision rules

Thresholds are design targets for the simulation; if missed, the claim is revised or withdrawn. They are not evidence that any result has been achieved.

| ID | Primary endpoint | Success / support criterion | Falsification / downgrade rule |
|---|---|---|---|
| **H1** | False alarms per pump-hour on healthy voltage-sweep runs at matched dry-run recall ≥0.95 (validation-selected thresholds, test evaluated) | B4/B3 voltage-compensated arm reduces false alarms by ≥50% vs B0 fixed limit with paired-bootstrap 95% CI excluding 0 | <25% reduction or CI includes 0 → withdraw "major false-alarm reduction" claim; report observed effect |
| **H2** | Macro-F1 / AUPRC on held-out fault runs; ablation with vs without operating context/spectral features | Adding context features improves primary metric by ≥2 percentage points consistently across voltage/load splits | <2 points or inconsistent → claim limited to voltage compensation only; context value downgraded |
| **H3** | Resource-performance trade-off | Tiny model within PC-emulated budget loses ≤5 macro-F1 points vs larger model on dry-run/supply classes | Larger loss → report budget-performance trade-off; do not claim tiny model parity |
| **H4** | Blockage-vs-normal anomaly detection vs blockage-vs-confounder naming | Report both; if blockage naming F1 <0.60 or confounder confusion >30%, downgrade label to "blockage/load anomaly — inspect" | If naming F1 is high (>0.80) with low confusions, the stronger claim is supported; if unstable across splits, downgrade |
| **H5** | Safety property tests | All P1–P6 properties pass on all runs; trip latency p95 target ≤1.5 s from confirmed hydraulic fault (including 1 s confirmation) | Any invariant violation or p95 >2 s → fix and rerun; unresolved → report as limitation and do not claim supervisor readiness |

H6 (BP versus voltage-adjusted current) is defined in `07_simulation_only_scope.md` §5 and joins the Holm–Bonferroni family. It was added after an exploratory test and must be confirmed on new runs.

For H1/H4/H6, the test set is evaluated once after freeze; exploratory post-hoc analyses are labelled exploratory.

---

## 9. Ablation and sensitivity plan

- Remove voltage compensation (`r` replaced by raw current) → shows the value of G1.
- Replace learned `I_ref(V)` with linear/voltage-scaled baseline → tests whether learned calibration is necessary.
- Remove load/head variation from training and test on held-out load → tests generalisation.
- Remove spectral features from classifier → tests whether cavitation/blockage performance relies on them.
- Remove abstention → shows how many confident errors replace useful `UNKNOWN` outcomes.
- Remove classifier (B3) → tests whether learned naming adds value over rules.
- Vary confirmation window (0.4 s, 1.0 s, 1.5 s) → trade-off between latency and false trips.
- Vary motor/pump parameters ±20% and sensor noise → robustness envelope.
- Leakage demonstration: compare run-wise split vs random-window split to quantify inflation (reported as methodology evidence, not headline result).

---

## 10. Four-week execution plan and stop/go gates

| Week | Tasks | Deliverable | Stop/go gate |
|---|---|---|---|
| **1** | Implement pump/system/motor equations, supply profiles, 200 ms window features, healthy calibration; unit tests (power balance, affinity scaling, voltage/current monotonicity, sag re-acceleration); initial runs. | `sim/` core + tests + healthy dataset | Healthy `r` stable (<±5% variation across voltage grid after compensation at nominal load); otherwise fix model before adding faults. |
| **2** | Fault/confounder/sensor/communication scenario generator; run core + extended matrix with seeds; manifest and data card; sanity checks and class-overlap plots. | Dataset + manifest + data card | Every run traceable and seed-reproducible; transition guard bands and no NaN/alignment errors. |
| **3** | Supervisor state machine + rules + CAN/gateway simulation; property/fault-injection tests; feature classifier, abstention, calibration; B0–B4 pilot on validation only. | Working pipeline + validation pilot + property tests | All P1–P6 properties pass; no test-set access yet. |
| **4** | Freeze protocol/thresholds; run final test once; compute metrics/CIs; ablations and sensitivity; write results, limitations, and updated README/HANDOFF. | Final tables/figures, results report, packaged repo | Results reported with CIs whether positive or negative; no claims beyond simulation scope. |

If the simulator diverges or the schedule slips, priority order is: (1) simulator + healthy/fault core, (2) supervisor property tests, (3) B0–B4 comparison, (4) classifier extensions/abstention, (5) Wokwi/Simulink demos, (6) optional bearing scenarios. Dropping optional items must be recorded in `HANDOFF.md`.

---

## 11. Threats to validity

| Threat | Type | Mitigation / reporting |
|---|---|---|
| Simulator parameters are assumptions, not measured farm-pump values | Construct validity | Document parameter ranges and sources; sensitivity ±20%; avoid universal claims |
| Synthetic current waveform may simplify real cavitation/bearing signatures | Internal validity | Acknowledge; test only separability under modelled physics; validate subsystem in Simulink optionally |
| Load/head latent confounder | Identifiability | Include load/head scenarios; report blockage/load confusion and downgrade naming claims if needed |
| Thresholds selected on validation may still overfit small validation sets | Statistical conclusion validity | Pre-register selection rule; ≥5 seeds; bootstrap CIs; freeze test; report threshold sensitivity |
| Seed variability | Statistical conclusion validity | ≥5 seeds; report per-seed dispersion; no cherry-picking |
| PC-emulated resource profile misread as MCU timing | Construct validity | Label "PC-emulated"; report model size separately; no hardware claim |
| Abstract-level baseline proxy (B2) misrepresents Tsvetkov [12] | External validity / fairness | Label proxy; implement only documented abstract behaviour; do not claim exact replication |
| Corpus search limited by API quota/abstract-only evidence | External validity of review | Report limitations; avoid universal novelty claims; cite scoped "reviewed corpus" wording |

---

## 12. Expected outputs

- Python simulation package, scenario configs, and tests.
- Reproducible dataset of runs/windows with manifest, data card, and split file.
- Results: baseline comparison table (B0–B5), per-class confusion matrices, abstention/calibration curves, robustness curves, latency tables, property-test report, PC-emulated resource profile.
- Updated `README.md`, `HANDOFF.md`, and a results report clearly separating observed simulation findings from hypotheses and future hardware work.

No result is claimed until the final test run is complete. The plan is successful if it produces a trustworthy answer — including negative findings — to RQ1–RQ5.

---

## References (cited in this document)

[12] A. N. Tsvetkov. "Adaptive control algorithms for electric drives of irrigation pumping units in the context of agricultural digitalization: bench studies and on-farm verification." *Agrarian science*, 2026. https://doi.org/10.32634/0869-8155-2026-409-08-175-180 (corpus P012)

[92] M. K. Kirar. "IoT Based Remote Monitoring, Control, and Protection of Irrigation Water Pumping System." *Journal of operation and automation in power engineering*, 2023. https://doi.org/10.22098/joape.2023.9265.1647 (corpus P092)

[226] V. Kryvonosov, S. Prokopenko. "Mathematical model of an induction motor for functional diagnostics under supply network voltage unbalance." *Energy and automation*, 2026. https://doi.org/10.31548/energiya4(86).2026.079 (corpus P226)

[227] Marina Konuhova. "Modeling of Induction Motor Response to Voltage Sags with Re-Acceleration Analysis." *Energies*, 2025. https://doi.org/10.3390/en18215682 (corpus P227)

[239] Jonathan Munoz Tabora, Maria Emilia De Lima Tostes, Edson Ortiz De Matos, Ubiratan Holanda Bezerra, Thiago Mota Soares, Bruno Santana De Albuquerque. "Assessing Voltage Unbalance Conditions in IE2, IE3 and IE4 Classes Induction Motors." *IEEE Access*, 2020. https://doi.org/10.1109/access.2020.3029794 (corpus P239)

[270] J.C. Gomez, M.M. Morcos, C.A. Reineri, G.N. Campetelli. "Behavior of induction motor due to voltage sags and short interruptions." *IEEE Transactions on Power Delivery*, 2002. https://doi.org/10.1109/61.997914 (corpus P270)
