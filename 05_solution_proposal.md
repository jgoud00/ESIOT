# Solution Proposal: Voltage-Compensated Edge-AI Fault Diagnosis and Protection for Small Farm Pumps — A Simulation Study

> Historical design proposal. The active scope is simulation only. Report 09 defines the open-source toolchain and report 13 records the implementation sequence. The research question was revised on 31 December 2026: see section 2.0 of `07_simulation_only_scope.md`.

**Revised project title:** *Voltage-Compensated Edge-AI Fault Diagnosis and Protection for Small Farm Pumps: A Simulation Study*  
**Short name:** Pump Guardian (simulation-first)  
**Status:** Proposal for a simulation-only study. No real pump, water, mains electrical hardware, or field deployment is claimed in this phase.

---

## 1. Executive summary

Small farm pump controllers typically protect a motor with a fixed current limit or add flow/level sensors to detect dry running. Both approaches have limits. A fixed current limit cannot separate a supply-voltage change from a pump fault: voltage variation and unbalance move the induction-motor pump operating point and current [219, 226, 239], while inrush, voltage sags, and re-acceleration can produce currents well above normal [227, 270]. Flow and level sensors solve dry-run detection more directly and quickly [17, 48], but add plumbing, cost, and fouling points.

The literature offers three strong pieces but has not joined them: (i) low-cost current-signature or electrical-signature pump diagnostics [140, 151, 158, 161]; (ii) low-cost microcontroller protection with relay logic and voltage/current measurement [48, 92, 265]; and (iii) load-referenced active-power monitoring with majority voting, validated on a drip-irrigation pump station but without voltage compensation and with 14 s dry-run / 85 s cavitation detection [12]. Edge-AI studies show that small models can run on microcontrollers [279, 352, 357, 360, 363, 366], and acoustic TinyML for pumps is feasible but currently binary and modest in accuracy [30].

**Proposed solution.** Pump Guardian learns a healthy pump-current reference as a function of measured supply voltage (and, where available, voltage unbalance) and computes a voltage-compensated current ratio `r(t) = I_meas(t) / I_ref(V(t))`. A deterministic, fixed-priority **safety supervisor** holds trip authority and runs a finite state machine with one-second confirmation for hydraulic fault suspicions, retry/lockout policy, and sensor/communication fault states. A tiny classifier receives voltage-compensated features and names a fault only when confident, otherwise abstains. The supervisor sends status and event frames over a simulated CAN link to an ESP32 gateway, which raises a farmer-facing alert. The first implementation is Python (seeded, testable); Simulink and Wokwi are optional demonstration layers, not required for the core claims.

**What is new.** A voltage-compensated healthy-current baseline for farm-pump diagnosis, a fair baseline comparison across controlled voltage sweeps, a safety-supervisor-plus-tiny-AI co-design, and a reproducible simulation benchmark with run-wise splits. This addresses the revised gaps in `04_gap_analysis.md`.

---

## 2. Problem statement

### 2.1 One-paragraph problem statement

Small farm irrigation pumps are often controlled by low-cost relays or microcontrollers that use fixed current thresholds or extra flow/level sensors to protect the motor. Under unstable rural supply voltage, a fixed current threshold can mistake a voltage-driven current change for a pump fault or fail to notice a real dry-running/blockage event hidden inside the voltage effect. Meanwhile, a controller that only trips on supply faults or requires flow/level sensors cannot name hydraulic faults from voltage and current alone, and machine-learning diagnostics that achieve high accuracy on laboratory vibration or pressure data do not fit a low-cost, voltage-unstable farm-pump deployment. There is no reproducible, voltage-swept simulation benchmark that compares fixed-limit protection with voltage-compensated, load-aware fault diagnosis and names plausible faults with calibrated abstention on a constrained supervisor.

### 2.2 Research gap summary

The detailed gap register is in `04_gap_analysis.md`. The six core gaps are:

- **G1:** No voltage-compensated healthy-current baseline for low-cost pump diagnosis.
- **G2:** Fault naming from voltage and current alone is not demonstrated with abstention.
- **G3:** Partial blockage and load-confounded faults remain ambiguous from current magnitude alone.
- **G4:** No fair comparison of fixed-limit vs voltage-compensated diagnosis across voltage sweeps.
- **G5:** No deterministic safety supervisor co-designed with a learned classifier on an MCU-class target.
- **G6:** No open, leakage-free, voltage-swept simulation benchmark with confounders and run-wise splits.

### 2.3 Simulation-scoped research questions

| ID | Research question | Addressed by |
|---|---|---|
| **RQ1** | Can a healthy reference `I_ref(V, ...)` learned from calibration data make the current residual more stable across balanced voltage variation than a fixed current limit? | Simulator, baseline fit, voltage-sweep experiments |
| **RQ2** | Under unbalanced supply, sags, and load/head variation, how much does voltage compensation reduce false alarms and improve dry-run/jam detection relative to fixed-limit and voltage-scaled thresholds? | Comparative experiments, H1–H2 |
| **RQ3** | What fault classes can a small voltage-compensated classifier separate from current and voltage features under confounders, and when must it abstain? | Feature study, classifier comparison, confusion/calibration analysis |
| **RQ4** | Can a fixed-priority supervisor with one-second confirmation, retry/lockout, and fail-safe sensor handling satisfy explicit safety invariants while using the classifier only as advisory evidence? | State-machine implementation, property tests, fault injection |
| **RQ5** | Is the resulting supervisor/classifier pipeline plausible within a PC-emulated MCU-class budget, and what remains unverified until hardware exists? | Resource accounting, parameter quantisation, latency budget, explicit limitations |

---

## 3. Design principles

1. **Physics before AI.** Voltage compensation comes from a pump–motor model and calibration; the classifier is an add-on, not the source of the baseline.
2. **Voltage is a measured input, not a pre-filter.** The system explicitly estimates expected current at the present voltage and flags both residual magnitude and voltage quality.
3. **Safety is deterministic and fail-safe.** Fixed-priority rules trip the relay; the classifier can advise, prioritise, and name faults but cannot veto a hard safety trip. A sensor or model anomaly must not silently disable protection.
4. **Abstention is a feature.** The classifier must be able to output `UNKNOWN` when the evidence is outside its training distribution or ambiguous, especially for partial blockage and cavitation.
5. **Fair baselines or no claims.** Fixed limit, voltage-scaled limit, load-referenced voting (inspired by Tsvetkov [12]), rule-only, and learned variants are evaluated on identical runs and splits.
6. **Simulation honesty.** Every metric is labelled simulation-only; hardware timing, sensor accuracy, and field reliability are future work.

---

## 4. System architecture

### 4.1 High-level block diagram

```
                    ┌────────────────────────────────────────────────────────────┐
                    │                 Pump Guardian Supervisor MCU (simulated)    │
  Supply voltage    │  ┌─────────────┐   ┌──────────────────┐   ┌───────────────┐ │
  + current sensor  │  │ Acquisition │──▶│ Voltage-aware    │──▶│ Tiny fault    │ │
  (simulated) ──────┼─▶│ RMS/feature │   │ healthy baseline │   │ classifier    │ │
                    │  │ extraction  │   │ I_ref(V, u)      │   │ (with abstain)│ │
                    │  └─────────────┘   │ r = I / I_ref    │   └───────┬───────┘ │
                    │                    └────────┬─────────┘           │         │
                    │                             ▼                     ▼         │
                    │                 ┌───────────────────────────────────────┐   │
                    │                 │ Fixed-priority safety supervisor      │   │
                    │                 │ state machine + trip/retry/lockout    │   │
                    │                 └───────────────────┬───────────────────┘   │
                    │                                     │ CAN frames (sim)      │
                    └─────────────────────────────────────┼───────────────────────┘
                                                          ▼
                                               ┌─────────────────────┐
                                               │ ESP32 alert gateway │
                                               │ (simulated/Wokwi)   │
                                               │ phone/dashboard     │
                                               └─────────────────────┘
```

In the first build all blocks are Python modules driven by a physics-inspired simulator. A CAN virtual bus (`python-can`) carries encoded frames between supervisor and gateway modules. The ESP32/Wokwi layer is a demonstration of alert decoding and display; it does not add experimental claims.

### 4.2 Component responsibilities

| Component | Responsibility | Not responsible for |
|---|---|---|
| **Plant/fault simulator** | Generate supply voltage, pump hydraulic operating point, motor current, fault/confounder scenarios, and ground truth | Proving real pump behaviour |
| **Acquisition/feature extractor** | 200 ms windows (10 cycles at 50 Hz), RMS current/voltage, voltage unbalance/sag flags, harmonic/THD/noise features, waveform quality | Diagnosing faults directly |
| **Healthy baseline model** | Learn expected current as function of voltage (and unbalance where applicable) from healthy calibration runs | Handling faults |
| **Tiny classifier** | Map voltage-compensated features to fault class + confidence, with `UNKNOWN` | Final trip authority |
| **Safety supervisor** | Priority rules, state machine, timers, retry/lockout, fail-safe sensor handling, event record | Training models |
| **CAN/alert gateway** | Encode/decode status and event frames, raise alert, handle link loss and queued alerts | Safety tripping |

---

## 5. Physics and signal model

### 5.1 Pump and system

A centrifugal pump's operating point is the intersection of its head–flow curve and the system curve. For simulation, a dimensionless/quadratic approximation is sufficient and transparent:

- Pump head at speed `N`: `H_p(Q, N) = a0 N² − a1 N Q − a2 Q²` (positive in the useful region).
- System head: `H_sys(Q) = H_st + k Q²`, where `H_st` is static head (e.g., water-table lift + delivery elevation) and `k` captures pipe/filter friction.
- Operating flow `Q*` solves `H_p(Q, N) = H_sys(Q)`. Hydraulic power `P_h = ρ g Q* H*`; shaft torque `T_L = P_h / (η_p ω)`.
- Affinity relations scale nominal curves with speed; faults modify the curve or efficiency:
  - **Dry running / no water:** hydraulic load drops sharply; pump runs against residual friction and seal losses, so load torque and current fall (e.g., effective hydraulic efficiency/load factor reduced to 0.2–0.5 of normal). In a real pump the exact current drop depends on motor magnetising current and pump design; simulation uses a range.
  - **Jam / blockage / closed valve:** system resistance `k` or static head rises; flow falls; torque can rise or fall depending on operating point. Partial blockage severities (10–60% flow-area reduction) and initial static-head values must be sampled to expose non-monotonic current responses.
  - **Cavitation:** local pressure drops below vapour pressure; head/flow degrade slightly and torque develops broadband and blade-pass modulation; current gains sideband/noise energy [47, 54, 61, 188, 189].
  - **Impeller wear/damage:** pump curve coefficients degrade and efficiency falls; slow drift in residual and spectral shape [140, 202].
  - **Bearing degradation:** periodic torque modulation at defect frequencies; optional advanced scenario [140, 309, 319].
  - **Load/head variation:** static head and friction change naturally, producing the dominant confounder for current-only diagnosis.

**Identifiability caveat.** Without a flow or head sensor, the same current ratio can result from different combinations of head, blockage, and impeller condition. The simulation therefore treats load/head as a **latent nuisance variable**, evaluates scenarios across multiple operating points, and reports where classification is impossible rather than tuning the model to synthetic artefacts. This is consistent with load-point-dependent current diagnostics in the literature [140].

### 5.2 Induction motor and voltage effects

A three-phase squirrel-cage induction motor can be represented by its per-phase equivalent circuit and mechanical dynamics:

- Synchronous speed `ω_s = 4π f / p`; slip `s = (ω_s − ω)/ω_s`.
- Electromagnetic torque from the equivalent circuit (Thevenin form) as a function of supply voltage magnitude `V`, slip, and motor parameters; mechanical equation `J dω/dt = T_e − T_L − Bω`.
- Stator RMS current follows from the equivalent circuit. For faster scenario generation, a precomputed current/torque map over `(V, ω, T_L)` with interpolation can be calibrated against the circuit equations.

Voltage scenarios:

1. **Balanced variation:** `V ∈ [0.80, 1.15] p.u.` slow ramp, step, and oscillation (e.g., 0.5–30 s periods), covering under- and over-voltage.
2. **Unbalance (three-phase variant):** voltage unbalance factor `u = |V_neg|/|V_pos|` from 0% to 8%; negative-sequence current increases heating and shifts torque [226, 234, 239]. For a single-phase motor variant, voltage magnitude only, with unbalance represented as a derating/current perturbation if desired.
3. **Sag/swell:** 0.5–0.9 p.u. depth, 0.1–2 s duration, then recovery. Post-sag re-acceleration currents can be large [227, 270]; the simulator includes the re-acceleration transient.
4. **Single-phasing / phase loss (three-phase variant):** one phase open; severe current unbalance and torque pulsation [232, 265].

The **healthy current baseline** is learned only from labelled healthy runs across voltage/load conditions:

- `I_ref(V)` = low-order polynomial (degree 2–3) or monotone piecewise-linear model fitted per pump/voltage regime; for three-phase with unbalance measurement, `I_ref(V, u)` or a voltage-sequence-based correction.
- `r(t) = I_rms(t) / I_ref(V(t))`; also residual `I_rms(t) − I_ref(V(t))`.
- Calibration protocol options: (a) per-pump baseline learned from healthy runs across observed voltage range; (b) nameplate/class default if no calibration; (c) online slowly-adapted baseline during confirmed healthy steady state with drift clamping. The simulation compares these options and tests extrapolation beyond the calibrated voltage range.

**Important.** Voltage compensation removes the voltage-driven part of current change; it does **not** remove load/head-driven change. The project must report separately how much of each residual is explainable by load/head, and avoid claiming that `r = 1` always means "healthy" at any load.

### 5.3 Feature vector for the tiny classifier

At 200 ms windows aggregated over the confirmation horizon, candidate features are:

- compensated residual statistics (`r` mean, std, min, max, slope over 1 s);
- voltage features (RMS, deviation from nominal, unbalance factor, sag flag, waveform quality);
- current waveform features (THD, 2nd–7th harmonics or selected bins, PSD "foot" around fundamental [47], high-frequency noise fraction, sideband energy around fundamental, current unbalance for three-phase);
- transient features (start-up inrush ratio, time since start, re-acceleration after sag);
- optionally a compact 1D sequence of `r` and harmonic energies for a 1D-CNN baseline.

No flow, pressure, vibration, or acoustic feature is assumed in the low-cost configuration. Adding vibration is evaluated as a future/upper-bound comparison if time permits, not as part of the core low-cost claim.

---

## 6. Voltage-compensated diagnosis logic

### 6.1 Fault taxonomy and label policy

| Label | Primary evidence | Supervision / confidence policy |
|---|---|---|
| `HEALTHY` | `r` near 1, voltage within bounds, no anomaly | — |
| `SUPPLY_UNDERVOLTAGE` / `SUPPLY_OVERVOLTAGE` | Direct voltage rule | Deterministic; trip on sustained limit |
| `SUPPLY_UNBALANCE` / `SINGLE_PHASING` | Voltage unbalance/phase rule (three-phase) | Deterministic; hard trip |
| `VOLTAGE_SAG_TRANSIENT` | Voltage dip profile plus re-acceleration window | State-machine ride-through or trip per thresholds; not learned |
| `DRY_RUN` | Low `r` with normal voltage, persistent; optionally classifier confidence | One-second confirmation; retry allowed |
| `JAM_OR_BLOCKAGE` | High `r` / sudden torque load with normal voltage; classifier confidence | Fast overcurrent rule trips on severe jam; partial/non-severe may confirm and alert |
| `CAVITATION_SUSPECTED` | Spectral/noise features; lower confidence | Advisory / maintenance alert; trip only if an independent rule condition is met |
| `BEARING_WEAR_SUSPECTED` | Periodic spectral features (advanced) | Advisory only |
| `SENSOR_FAULT` | Current/voltage invalid (stuck, dropout, out-of-range, inconsistent) | Fail-safe trip, no auto-retry |
| `UNKNOWN` | Classifier confidence below threshold or out-of-distribution | No learned trip; rule layer may still trip on hard evidence |

Rule-derived labels take precedence over classifier labels. For example, a classifier may say `DRY_RUN` while voltage is below the undervoltage threshold; the alert must say supply fault because the direct measurement is more reliable.

### 6.2 Fixed-priority safety supervisor

The supervisor operates at a 200 ms tick on 200 ms signal windows (50 Hz; 10 cycles per window). Priority order from highest to lowest:

1. **R0 Sensor validity and self-test.** Range, flatline, implausible rate of change, or missing samples → `SENSOR_FAULT`. If the current or voltage sensing needed for protection is invalid, open the relay and lock out until restored. This is fail-safe. A sensor glitch must never suppress protection.
2. **R1 Hard supply fault.** Sustained undervoltage/overvoltage outside configured bounds, single phasing, or unbalance above limit (three-phase) → immediate hard trip; no automatic restart for phase loss/severe unbalance; undervoltage/overvoltage may follow retry policy after voltage returns.
3. **R2 Stall/overcurrent/jam.** `r` or raw current above an overcurrent threshold (with a start-up grace period and post-sag re-acceleration grace period) → immediate trip; retry policy depends on cause. A sag recovery must not be treated as a jam if voltage is restored and current decays within the grace window [227, 270].
4. **R3 Undercurrent / dry-run suspicion.** `r` below threshold with voltage normal, persisting for `T_confirm = 1.0 s` (5 consecutive 200 ms windows) → trip with `DRY_RUN`; allow up to `N_retry = 2` restarts after cool-down; if still dry, `LOCKOUT` requiring manual reset. This mirrors the retry/lockout safety pattern used in low-cost controllers [17] while adding voltage compensation.
5. **R4 Model-advised hydraulic anomaly.** If the classifier is confident for `JAM_OR_BLOCKAGE` or `DRY_RUN` but the hard rule is not yet met, the supervisor may enter `CONFIRMING` for up to 1 s and trip only if independent rule evidence also persists. Repeated model confidence is not sufficient: the model alone cannot trip on any class (property P3 in `06_simulation_plan.md`).
6. **R5 Advisory alerts.** Cavitation/bearing/unknown patterns are logged and sent to the ESP32 gateway with low-urgency status; they do not cut the pump unless independent safety rules fire.

All thresholds are configuration parameters for the simulation with documented defaults and sensitivity analysis. They are **not** claimed as universal field settings; per-pump calibration and standards compliance remain future work.

### 6.3 State machine

States: `INIT`, `IDLE`, `STARTING`, `RUNNING`, `CONFIRMING`, `TRIP`, `RETRY_WAIT`, `LOCKOUT`, `SENSOR_FAULT`.

| State | Entry condition | Behaviour | Exit conditions |
|---|---|---|---|
| `INIT` | Power-on/reset | Self-test sensors, relay feedback; load baseline parameters | Pass → `IDLE`; fail → `SENSOR_FAULT` |
| `IDLE` | Start command | Relay off; monitor voltage | Start command + voltage in window → `STARTING` |
| `STARTING` | Start | Bypass undercurrent for start window; check stall/overcurrent; wait for current stable | Stable → `RUNNING`; overcurrent/timeout → `TRIP`/`LOCKOUT`; voltage fault → `TRIP` |
| `RUNNING` | Healthy operation | Update `r`, features; run rules at 200 ms | Anomaly → `CONFIRMING` or immediate `TRIP` for hard rules |
| `CONFIRMING` | Suspected hydraulic anomaly | Accumulate 1 s evidence; classifier may be queried; no reset of timers | Fault persists → `TRIP`; normal → `RUNNING` (log event) |
| `TRIP` | Fault confirmed | Open relay; latch fault class, rule ID, features, confidence; send CAN event; decide retry eligibility | Retry allowed → `RETRY_WAIT`; hard fault/retries exhausted → `LOCKOUT` |
| `RETRY_WAIT` | Transient hydraulic fault | Cool-down timer; voltage must be normal | Timer done → `STARTING`; manual stop/voltage fault → `IDLE`/`LOCKOUT` |
| `LOCKOUT` | Hard fault, sensor fault, or retries exhausted | Relay off; require manual reset; send alert | Manual reset + health check → `IDLE` |
| `SENSOR_FAULT` | Invalid sensor | Relay off; attempt sensor recovery; alert | Sensor valid + manual reset → `IDLE` |

Post-sag handling: if a sag occurs, the supervisor enters a bounded re-acceleration grace window; it does not immediately label the recovery current as a jam. If overcurrent or unbalance persists beyond the grace window, it trips.

### 6.4 Tiny classifier and abstention

**Models compared:** majority/rule baseline; logistic regression; linear SVM (if available); small MLP (e.g., 12 inputs → 16 hidden → 6 classes); 1D-CNN only if it fits the PC-emulated budget. The primary model target is a compact MLP or SVM with handcrafted features, matching the STM32/TinyML evidence that small MLPs on compact features can achieve millisecond-scale inference [357].

**Abstention rule:** `UNKNOWN` if max softmax/probability < `τ_conf` (e.g., 0.70) or if the feature vector is outside the calibrated healthy/fault envelope (e.g., Mahalanobis distance or energy score > threshold) or if top-2 class probabilities are within a margin. Thresholds selected on validation runs, reported with precision–coverage curves. Calibration measured with expected calibration error (ECE) and reliability diagrams. No post-hoc test tuning.

**Training protocol:** run-wise splits; group by pump size and voltage profile; hold out entire fault severities and voltage bands to test extrapolation. Train/validation/test disjoint by run seed. Data augmentation only on training runs if used. Model selection on validation; test evaluated once.

---

## 7. CAN and ESP32 alerting design

### 7.1 CAN frame set (simulation protocol)

A compact, versioned frame set is enough for the demo and testable in Python and Wokwi:

| Frame | ID (example) | Direction | Payload fields |
|---|---|---|---|
| Status | `0x100` | Supervisor → ESP32 | sequence, state, fault class, rule ID, `r` (scaled), voltage (scaled), confidence, heartbeat counter, CRC-8 |
| Event | `0x101` | Supervisor → ESP32 | event ID, timestamp ms, fault class, rule ID, retry count, `r`, voltage, confidence, CRC-8 |
| Command | `0x200` | ESP32/test bench → Supervisor | manual reset, start/stop (simulated), nonce/sequence |
| Heartbeat | `0x102` | Supervisor → ESP32 | uptime, state, error flags |

The simulator enforces the same encoding/decoding and checks frame loss, corruption, and timeout. The phone alert mapping is: `DRY_RUN` → "No water / dry run detected — check suction/water level"; `JAM_OR_BLOCKAGE` → "High load/possible blockage — inspect valve and impeller"; supply classes → "Supply voltage/phase problem — check supply"; `CAVITATION_SUSPECTED` → maintenance advice; `UNKNOWN` → "Unclassified anomaly — inspection advised."

### 7.2 Why CAN, and what it is not claiming

CAN is a differential, multi-drop, noise-tolerant wired bus widely used in vehicle and industrial control, and is a reasonable internal link inside a pump control panel between a motor-side supervisor and a gateway. No farm-pump CAN study was found in this corpus; the choice is an engineering design decision, not a literature-derived standard. The proposal compares CAN conceptually with UART/RS-485 on wiring and error checking, and leaves physical transceiver, isolation, termination, and EMC design to hardware future work. The ESP32 is used as a gateway because it can host Wi-Fi/BLE and phone-alert bridges; the supervisor is an MCU-class target because the safety loop must remain simple and deterministic.

### 7.3 Communication-fault behaviour

If the CAN link or ESP32 fails, the supervisor **continues local protection** and stores events in a bounded circular buffer with sequence numbers; the gateway can request replay after reconnect. Link loss is reported as `COMM_FAULT` in the gateway health view and via a local panel indicator, but it does not disable the relay trip. This follows the principle that remote alerting is convenience, not safety authority.

---

## 8. Baselines and experimental arms

The evaluation plan (`06_simulation_plan.md`) compares at least these arms on identical scenarios, labels, and run-wise splits:

| Arm | Description | Purpose |
|---|---|---|
| **B0 Fixed limit** | Nominal fixed current threshold calibrated at nominal voltage | Standard low-cost baseline |
| **B1 Voltage-scaled limit** | Threshold scales with voltage using a simple transfer relation (e.g., linear/I²) | Simple alternative to learning `I_ref(V)` |
| **B2 Load-reference + voting proxy** | Active-power-style load reference set after a steady window + two-of-three voting, inspired by Tsvetkov [12] | Closest published method; clearly labelled as abstract-level proxy, not exact reproduction |
| **B3 Rule-only supervisor** | Voltage-compensated ratio rules and state machine, no ML | Tests whether AI adds anything |
| **B4 Voltage-compensated + classifier** | Learned baseline + tiny classifier with abstention, supervised by rules | Proposed method |
| **B5 Ablations** | B4 without voltage compensation; B4 without load/spectral features; B4 without abstention; larger model | Isolate each claimed contribution |

For B2, the corpus provides only the abstract of [12], not equations or thresholds. The simulation must state this explicitly and implement a transparent proxy (e.g., steady-state active-power reference after a simulated reference-formation period, tolerance bands, majority voting), not claim exact replication.

---

## 9. Safety, security, and ethical considerations

- **Fail-safe relay logic:** loss of sensor validity or supervisor heartbeat opens the relay; lockout requires manual reset; no automatic restart after phase-loss or repeated dry-run lockouts.
- **No safety certification claim.** The state machine is formally tested in simulation, but real electrical safety requires compliant hardware, isolation, fusing, earthing, and local electrical codes.
- **Alert clarity:** messages avoid overclaiming confidence; `UNKNOWN` and "inspect" messages are used when evidence is weak. The system should not tell a farmer to bypass protection.
- **Data and privacy:** simulation uses synthetic voltage/current traces; no farmer data are collected in this phase. If field data are added later, consent, storage minimisation, and local processing should be addressed.
- **Security (future):** CAN frames in a physical product need authentication/replay protection if reset/start commands cross a network; in simulation, command frames are test-bench only, and this limitation is documented.
- **Bias and generalisation:** pump sizes, single-phase vs three-phase supply, and soil/water conditions differ. The simulation investigates a parameter range, not every farm; uncertainty is reported.

---

## 10. Novelty and contributions

1. **Voltage-referenced healthy-current baseline and residual (`r`) for low-cost farm-pump diagnosis**, combining motor/pump physics with calibration and evaluating extrapolation beyond calibrated voltages.
2. **A reproducible voltage-swept pump-fault simulation benchmark** with dry-run, blockage severity, cavitation, supply faults, and load/head confounders, run-wise splits, and baseline implementations.
3. **A fair empirical comparison** of fixed limit, voltage-scaled limit, load-reference-voting proxy, rule-only, and learned classifiers across voltage and load conditions.
4. **A safety-supervisor co-design** with fixed-priority rules, 1 s confirmation for hydraulic suspicions, retry/lockout, fail-safe sensor handling, and simulated CAN-to-ESP32 alerting.
5. **An honest identifiability analysis** showing which fault labels (especially partial blockage and cavitation) are and are not supportable from voltage and current alone.

---

## 11. Implementation plan (four weeks, simulation-first)

| Week | Work | Output |
|---|---|---|
| **1** | Build Python simulator: pump curve/system curve, induction-motor voltage model, 200 ms window extraction; healthy calibration runs across voltage grid; baseline `I_ref(V)` and `r`; unit checks (power balance, affinity scaling, current increases with load, sag recovery). | `sim/` core, scenario schema, tests, healthy dataset |
| **2** | Add fault/confounder generator (dry run, blockage severities, cavitation, bearing/wear optional, supply faults, load variation, sensor faults); run scenario matrix with ≥5 seeds; verify labels and class overlap. | Dataset, data card, run manifest, sanity plots |
| **3** | Implement supervisor state machine, rule priorities, retry/lockout, CAN simulation, ESP32/Wokwi alert demo; fault-injection property tests. Implement feature extraction, classifier, abstention; B0–B5 baselines. | Working pipeline, property tests, baseline pilot |
| **4** | Freeze protocol, run final evaluation (single test pass), compute metrics with bootstrap CIs, ablation and sensitivity; write results/limitations; package code + report. | Final results table, figures, updated README/HANDOFF |

Detailed protocols, metrics, and acceptance criteria are in `06_simulation_plan.md`. Simulink is optional for cross-checking the motor/pump dynamics; it is not on the critical path. Wokwi/ESP32 is a demo layer; simulation results do not depend on it.

---

## 12. Limitations and risks

| Risk | Impact | Mitigation |
|---|---|---|
| Synthetic pump/motor parameters not representative | Results may not transfer to real farm pumps | Parameter ranges from literature and nameplate classes; report sensitivity; no field claims |
| No flow/head sensor makes load non-identifiable | Blockage/load confusion limits fault naming | Explicit confounders, abstention, separate anomaly vs naming claims, identifiability analysis |
| Baseline extrapolates poorly outside calibrated voltage range | `r` biased at unseen voltages | Fit monotone/physics-constrained model; test extrapolation split; fallback to voltage-scaled rule + conservative thresholds |
| Class imbalance and low fault prevalence | Accuracy misleading | Prevalence-weighted metrics, per-class recall, AUPRC, false alarms per pump-hour, run-wise splits |
| Label leakage via windows/seed | Inflated scores | Group splits by run/voltage/fault severity; freeze test once |
| Model overconfidence/quantisation | Wrong fault names | Abstention, calibration, rule precedence, rule-only comparison; no hardware claims |
| State-machine bugs | Safety violations | Property-based tests, explicit invariants, exhaustive transition coverage, fault injection |
| "Tsvetkov proxy" misrepresentation | Unfair baseline or false claim | Label as abstract-level proxy; implement only what abstract describes; report exactly |
| Scope creep into hardware | Unvalidated claims, time loss | Simulation-only scope (`07_simulation_only_scope.md`); future work list only |

---

## 13. What the project will deliver

- A seeded Python simulation package and scenario configuration for voltage-swept farm-pump health/fault scenarios.
- A voltage-compensated baseline and residual computation with documented calibration and extrapolation tests.
- A deterministic supervisor state machine with property tests and a simulated CAN/ESP32 alert path.
- A rigorous evaluation report comparing B0–B5 with run-wise splits, ablations, calibration, latency, and safety metrics.
- An honest limitations section stating that hardware, real-water, field reliability, and standards compliance are not established.

This is a complete, defensible simulation-phase contribution and a clean foundation for a later hardware/HIL validation.

---

## References (cited in this document)

[12] A. N. Tsvetkov. "Adaptive control algorithms for electric drives of irrigation pumping units in the context of agricultural digitalization: bench studies and on-farm verification." *Agrarian science*, 2026. https://doi.org/10.32634/0869-8155-2026-409-08-175-180 (corpus P012)

[17] Dhiraj Rathod, Sumit Rajput, Mohit Pawar, Pravin Pawar, Rajesh Pashikanti. "Design and Implementation of a Smart Water Pump Control System with Dry-Run Protection." *IEEE Technology & Engineering Management Conference - Asia Pacific (TEMSCON-ASPAC)*, 2026. https://doi.org/10.1109/temscon-aspac69489.2026.11832938 (corpus P017)

[30] Thommas K. S. Flores, Thiago C. Jesus, João Carlos N. Bittencourt, Ivanovitch Silva, Daniel G. Costa. "TinyML Fault Detection in Water Pump Systems: Leveraging Acoustic Analysis on the Edge." *IEEE International Workshop on Metrology for Industry 4.0 & IoT (MetroInd4.0&IoT)*, 2026. https://doi.org/10.1109/metroind4.0iot69397.2026.11653144 (corpus P030)

[47] Yasuhiro Kamino, Makoto Kanemaru, Ryotaro Shinozuka, Tomoyuki Iwawaki, Ken Hirakida, Koji Irikiin, Toshihiko Miyauchi. "Cavitation Detection Method for Pumps Based on Motor Current Signature Analysis." *Electrical Engineering in Japan*, 2025. https://doi.org/10.1002/eej.23508 (corpus P047)

[48] K Sai Ranjani, Sarvesan Lathika, T. Jaya, Srigitha. S. Nath. "Design and Execution of an ATmega328P-Based Agricultural Motor Controller with Dry-Run and Overcurrent Protection." *2025 10th International Conference on Smart Structures and Systems (ICSSS)*, 2025. https://doi.org/10.1109/icsss66939.2025.11346287 (corpus P048)

[54] Weitao Zeng, Peijian Zhou, Yanzhao Wu, Denghao Wu, Maosen Xu. "Multicavitation States Diagnosis of the Vortex Pump Using a Combined DT-CWT-VMD and BO-LW-KNN Based on Motor Current Signals." *IEEE Sensors Journal*, 2024. https://doi.org/10.1109/jsen.2024.3446170 (corpus P054)

[61] Yuejiang Han, Jiamin Zou, Alexandre Presas, Yin Luo, Jianping Yuan. "Off-Design Operation and Cavitation Detection in Centrifugal Pumps Using Vibration and Motor Stator Current Analyses." *Sensors*, 2024. https://doi.org/10.3390/s24113410 (corpus P061)

[92] M. K. Kirar. "IoT Based Remote Monitoring, Control, and Protection of Irrigation Water Pumping System." *Journal of operation and automation in power engineering*, 2023. https://doi.org/10.22098/joape.2023.9265.1647 (corpus P092)

[140] Vincent Becker, Thilo Schwamm, Sven Urschel, Jose Alfonso Antonino-Daviu. "Two Current-Based Methods for the Detection of Bearing and Impeller Faults in Variable Speed Pumps." *Energies*, 2021. https://doi.org/10.3390/en14154514 (corpus P140)

[151] Zahra Araste, Ali Sadighi, Mohammad Jami Moghaddam. "Support Vector Machine-Based Fault Diagnosis of a Centrifugal Pump Using Electrical Signature Analysis." *Iranian Conference on Signal Processing and Intelligent Systems (ICSPIS)*, 2020. https://doi.org/10.1109/icspis51611.2020.9349554 (corpus P151)

[158] Muhammad Irfan, Alwadie A, Adam Glowacz. "Design of a Novel Electric Diagnostic Technique for Fault Analysis of Centrifugal Pumps." *Applied Sciences*, 2019. https://doi.org/10.3390/app9235093 (corpus P158)

[161] Samir Alabied, Alsadak Daraz, Khalid Rabeyee, Ibrahim Alqatawneh, Fengshou Gu, Andrew D. Ball. "Motor Current Signal Analysis Based on Machine Learning for Centrifugal Pump Fault Diagnosis." *2019 25th International Conference on Automation and Computing (ICAC)*, 2019. https://doi.org/10.23919/iconac.2019.8895057 (corpus P161)

[188] Yin Luo, Xiong Zhixiang, Hui Sun, Shouqi Yuan, Jianping Yuan. "Research on the induction motor current signature for centrifugal pump at cavitation condition." *Advances in Mechanical Engineering*, 2015. https://doi.org/10.1177/1687814015617134 (corpus P188)

[189] Yin Luo, Shouqi Yuan, Jianping Yuan, Hui Sun. "Induction motor current signature for centrifugal pump load." *Proceedings of the Institution of Mechanical Engineers, Part C: Journal of Mechanical Engineering Science*, 2015. https://doi.org/10.1177/0954406215585596 (corpus P189)

[202] Parasuram P. Harihara, Alexander G. Parlos. "Sensorless Detection of Impeller Cracks in Motor Driven Centrifugal Pumps." *ASME International Mechanical Engineering Congress and Exposition (IMECE)*, 2008. https://doi.org/10.1115/imece2008-66273 (corpus P202)

[219] P. Giridhar Kini, Ramesh C. Bansal, R. S. Aithal. "Performance Analysis of Centrifugal Pumps Subjected to Voltage Variation and Unbalance." *IEEE Transactions on Industrial Electronics*, 2008. https://doi.org/10.1109/tie.2007.911947 (corpus P219)

[226] V. Kryvonosov, S. Prokopenko. "Mathematical model of an induction motor for functional diagnostics under supply network voltage unbalance." *Energy and automation*, 2026. https://doi.org/10.31548/energiya4(86).2026.079 (corpus P226)

[227] Marina Konuhova. "Modeling of Induction Motor Response to Voltage Sags with Re-Acceleration Analysis." *Energies*, 2025. https://doi.org/10.3390/en18215682 (corpus P227)

[232] Ahmed Dawood, Mohamed A. Ismeil, Hany S. Hussein, B. M. Hasaneen, A. M. Abdel-Aziz. "An Efficient Protection Scheme Against Single-Phasing Fault for Three-Phase Induction Motor." *IEEE Access*, 2024. https://doi.org/10.1109/access.2024.3351106 (corpus P232)

[234] Khaled Laadjal, Acácio M. R. Amaral, Mohamed Sahraoui, Antonio J. Marques Cardoso. "Machine Learning Based Method for Impedance Estimation and Unbalance Supply Voltage Detection in Induction Motors." *Sensors*, 2023. https://doi.org/10.3390/s23187989 (corpus P234)

[239] Jonathan Munoz Tabora, Maria Emilia De Lima Tostes, Edson Ortiz De Matos, Ubiratan Holanda Bezerra, Thiago Mota Soares, Bruno Santana De Albuquerque. "Assessing Voltage Unbalance Conditions in IE2, IE3 and IE4 Classes Induction Motors." *IEEE Access*, 2020. https://doi.org/10.1109/access.2020.3029794 (corpus P239)

[265] M. Sudha, P. Anbalagan. "A Novel Protecting Method for Induction Motor Against Faults Due to Voltage Unbalance and Single Phasing." *Annual Conference of the IEEE Industrial Electronics Society (IECON)*, 2007. https://doi.org/10.1109/iecon.2007.4460176 (corpus P265)

[270] J.C. Gomez, M.M. Morcos, C.A. Reineri, G.N. Campetelli. "Behavior of induction motor due to voltage sags and short interruptions." *IEEE Transactions on Power Delivery*, 2002. https://doi.org/10.1109/61.997914 (corpus P270)

[279] Ashish Gurusiddha Kamble, Swapnil Gadgune. "Vibration–Current Signature Fusion with a Self-Learning Edge Monitor for AI-Enabled Fault Detection in Industrial Induction Motors." *International Journal of Electronics and Communication Engineering*, 2026. https://doi.org/10.14445/23488549/ijece-v13i12p112 (corpus P279)

[309] Duy Tang Hoang, Hee Jun Kang. "A Motor Current Signal-Based Bearing Fault Diagnosis Using Deep Learning and Information Fusion." *IEEE Transactions on Instrumentation and Measurement*, 2019. https://doi.org/10.1109/tim.2019.2933119 (corpus P309)

[319] Sukhjeet Singh, Navin Kumar. "Detection of Bearing Faults in Mechanical Systems Using Stator Current Monitoring." *IEEE Transactions on Industrial Informatics*, 2016. https://doi.org/10.1109/tii.2016.2641470 (corpus P319)

[352] Kai-Po Chan, Owen Haney, Chang-Hsing Lee, Yue-Qi Wu, Wei-Chen Yeh, Yen-Jen Chen. "An Edge AI-Based Anomaly Detection System for Predictive Motor Maintenance." *International Joint Conference on Computer Science and Software Engineering*, 2026. https://doi.org/10.1109/jcsse68839.2026.11596737 (corpus P352)

[357] Yahui Huang, Wei Wang. "Lightweight Edge AI for Real‐Time Fault Diagnosis of Industrial Motors Using STM32 and TinyML." *Engineering Reports*, 2026. https://doi.org/10.1002/eng2.71221 (corpus P357)

[360] Mohamed Yanis Hiou, Hamza Akroum. "Real-Time Low-End Embedded AI-Based Motor Anomaly Detection for Industrial Applications." *International Conference on Electrical Sciences and Technologies in Maghreb*, 2026. https://doi.org/10.1109/cistem68888.2026.11807831 (corpus P360)

[363] Kang An, Jingfeng Lu, Quanjing Zhu, Xiaoxian Wang, Clarence W. De Silva, Min Xia, Siliang Lu. "Edge Solution for Real-Time Motor Fault Diagnosis Based on Efficient Convolutional Neural Network." *IEEE Transactions on Instrumentation and Measurement*, 2023. https://doi.org/10.1109/tim.2023.3276513 (corpus P363)

[366] Siliang Lu, Gang Qian, Qingbo He, Fang Liu, Yongbin Liu, Qunjing Wang. "In Situ Motor Fault Diagnosis Using Enhanced Convolutional Neural Network in an Embedded System." *IEEE Sensors Journal*, 2019. https://doi.org/10.1109/jsen.2019.2911299 (corpus P366)
