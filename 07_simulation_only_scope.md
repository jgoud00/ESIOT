# Simulation-Only Scope: Pump Guardian

> Use this document for the simulation boundary, research question and H1–H6. The [engineering plan](09_level_5_plan.md) governs software choices, modelling and schedule. [Report 13](13_project_record_and_roadmap.md) records the current status.

**Project:** Voltage-Compensated Edge-AI Fault Diagnosis and Protection for Small Farm Pumps — simulation track  
**Trigger:** Faculty directive that simulation is the first priority.  
**Status:** This document **supersedes** the problem statement, gap list, and solution scope for the current phase. `04_gap_analysis.md` and `05_solution_proposal.md` remain as the literature-grounded research reference and the future hardware roadmap.

---

## 1. Scope boundary

**What this project is now:** a software-only, reproducible simulation of a small farm pump monitoring and protection system, including a synthetic pump–motor–voltage scenario generator, an edge-supervisor simulator with deterministic safety rules and a tiny learned classifier, simulated CAN-to-ESP32 alerting, and a falsifiable benchmark comparing fixed-limit, voltage-scaled, load-referenced, and voltage-compensated approaches.

| In scope (simulation is the experimental instrument) | Out of scope in this phase (future hardware/HIL work) |
|---|---|
| Synthetic pump hydraulic curves, system curves, induction-motor equivalent circuit, voltage profiles (balanced/unbalanced/sag/swell/single-phase) | Real pumps, motors, water, mains electricity, panel hardware |
| Scripted fault/confounder scenarios: dry run, blockage severities, cavitation, jam, impeller wear, supply faults, load/head variation, sensor faults | Real sensor accuracy, fouling, calibration drift, EMC, relay wear |
| Voltage-compensated healthy baseline `I_ref(V)` learned from calibration runs; residual ratio `r = I_meas / I_ref(V)` | Per-pump field calibration, nameplate-class defaults validation |
| Deterministic safety supervisor: fixed-priority rules, state machine (STARTING/RUNNING/CONFIRMING/TRIP/RETRY/LOCKOUT/SENSOR_FAULT), 1 s confirmation, retry/lockout | Hardware watchdog, brown-out behaviour, ISO 13849 / IEC 61508 certification |
| Tiny classifier (logistic/SVM/MLP) with voltage-compensated features, confidence threshold, abstention (`UNKNOWN`) | Quantised INT8/TFLite Micro on-device profiling, real MCU timing |
| CAN virtual bus (`python-can`) with status/event/heartbeat/command frames, CRC-8, fault injection (loss/corruption) | Physical CAN transceiver, isolation, termination, bus arbitration timing |
| ESP32 alert gateway (Python twin of Wokwi demo): decodes frames, maps to farmer-friendly text, queues alerts | Wi-Fi/BLE provisioning, phone app, cloud backend, battery management |
| Reproducible benchmark: run-wise splits, bootstrap CIs, ablations, leakage demonstration, data card | Field deployment, farmer user study, long-term reliability |

**Rule for all claims:** report only what the simulated experiments measure. Never present PC-emulated profiling as edge-hardware performance, or synthetic detection scores as field performance. Every metric table, figure, and conclusion must carry the label **simulation-only**.

---

## 2. Revised Problem Statement

### 2.0 Research question (revised 31 December 2026)

> **Which electrical signal best detects a dry run when supply voltage is unstable: current, power factor or active power, with or without voltage adjustment?**

**Why it changed.** The original question asked whether voltage-compensated current beats a fixed current limit. A steady-state [small test](sim/small_test.py) ([results](results/small_test.csv)) supported that, but a plain active-power limit using the same voltage and current sensors did better than both. Voltage-adjusted current is now one of the methods compared, not the assumed winner. Power factor was added after the novelty check.

**How to report it.** This revision was made after seeing the small test, so that test is exploratory and cannot confirm the new question. The confirming time-based test used limits frozen beforehand ([protocol](15_test_protocol.md), [results](16_results.md)). It replaces the seed count and hourly false-trip rate planned in report 06. Power-based pump monitoring already exists [P012], and power-based dry-run trips are already sold and patented ([novelty check](14_novelty_check.md)). The contribution is the controlled comparison across voltage and water load, not power monitoring itself.

### 2.1 One-line PS

*Small farm pump controllers often use fixed current limits or extra flow/level sensors. Under unstable rural voltage a fixed current limit can confuse a healthy pump with a dry one, and extra sensors add plumbing cost. Active-power and power-factor protection already exist, but the sources reviewed do not measure how fixed current, voltage-adjusted current and active power trade false trips against missed dry runs on the same pump as voltage and water load change.*

### 2.2 Detailed PS

Small agricultural pumping systems are typically three-phase or single-phase induction-motor sets used for irrigation, with limited instrumentation and intermittent operation. Under unstable supply:

1. **Voltage magnitude and unbalance move the pump operating point** and motor current, degrading efficiency and altering fault signatures [P219, P239, P226].
2. **Voltage sags cause transient overcurrents and re-acceleration peaks** that can exceed direct-start magnitudes and mimic jam/blockage faults [P270, P227].
3. **A fixed current limit struggles to separate a dry pump from a healthy one across voltage and water load.** In the small test (simulation only, assumed motor values), the overlap was greatest at **high** voltage, where magnetising current raises the dry-run current towards the healthy value. False trips came from healthy pumps at low flow. This corrects an earlier uncited statement that dry runs are missed at low voltage.
4. **Sensor-based dry-run protection is fast and reliable** (1–2 s with flow sensor [P048], 5 s with retry/lockout [P017]) but adds plumbing, cost, and fouling points.
5. **Load-referenced active-power monitoring with majority voting** achieved 96.4% correct identification on a drip-irrigation station but requires 30–60 min reference formation, reports 14 s dry-run / 85 s cavitation detection, and does not report voltage compensation [P012]. In the small test, active power varied little with voltage, so this may matter less than it does for current.
6. **Current-only ML diagnosis achieves high lab accuracy** on vibration/pressure rigs but rarely addresses voltage variation, load confounders, or MCU-class constraints [P140, P104, P060].
7. **No open simulation benchmark** provides controlled voltage sweeps, labelled dry-run/blockage/cavitation/supply-fault/confounder scenarios, run-wise splits, and fair baseline comparison for small farm pumps.

---

## 3. Revised Gap Analysis (simulation-only)

These six gaps (`G1`–`G6`) with sub-problems `PG1`–`PG12` replace the original four gaps for the simulation phase. Each is scoped to what a software simulation can close; hardware-only concerns are explicitly deferred.

### G1 — No voltage-compensated healthy-current baseline for low-cost pump diagnosis
- **PG1** No voltage-normalised healthy-current baseline
- **PG2** Load/operating-context confounder not modelled with voltage
- **PG3** Unbalanced/sag transients treated as ordinary faults
- **How simulation closes it:** Fit `I_ref(V)` from healthy calibration runs across voltage grid (0.80–1.15 p.u., balanced/unbalanced), compute `r = I_meas / I_ref(V)`, compare against fixed/voltage-scaled thresholds on held-out voltage/load profiles.

### G2 — Fault naming from voltage and current alone is not demonstrated with abstention
- **PG4** Overlapping current signatures across fault types
- **PG5** Blockage/valve/impeller ambiguity
- **PG6** No calibrated abstention/confidence for low-cost classifiers
- **How simulation closes it:** Define label taxonomy with explicit overlap/confound scenarios and `UNKNOWN` class. Evaluate per-class recall and calibration, not just overall accuracy. Treat cavitation and partial blockage as lower-confidence classes.

### G3 — Partial blockage and load-confounded faults remain ambiguous from current alone
- **PG7** Operating-point and head variation not characterised
- **PG10** Confuser scenarios and label ambiguity under-specified
- **How simulation closes it:** Include partial blockage at multiple severities (10–60%) and operating points, plus closed-valve, high-head, low-head, impeller-wear confounders. Report where blockage is separable vs not.

### G4 — No fair comparison of fixed-limit vs voltage-compensated diagnosis across voltage sweeps
- **PG8** Leakage-prone random-window evaluation practice
- **PG9** No open, reproducible voltage-swept simulation benchmark
- **How simulation closes it:** Implement B0–B5 arms on identical runs/splits. Ablate voltage compensation, load context, confirmation window, classifier complexity. Pre-register baseline table with ≥5 seeds, run-wise held-out scenarios, macro-F1, AUPRC, per-class recall, false alarms/pump-hour, detection latency, calibration.

### G5 — No deterministic safety supervisor co-designed with a learned pump classifier on an MCU-class target
- **PG11** MCU resource/latency feasibility asserted, not measured
- **PG12** CAN/ESP32 alerting and comm-fault behaviour not studied
- **How simulation closes it:** Specify state machine and rule priority table. Simulate sensor dropout, noise, voltage sags, model abstention; assert safety invariants (fail-safe, no uncommanded restart, rule precedence, bounded trip latency, link-loss independence). PC-emulated resource profile only.

### G6 — No open, leakage-free, voltage-swept simulation benchmark for farm-pump fault diagnosis
- **How simulation closes it:** Build seeded Python simulator + benchmark release: scenario YAML, data dictionary, label schema, baseline results, evaluation script. One-command regeneration from seeds; documented model equations; train/val/test split manifest by run; baseline results table.

---

## 4. Revised Solution: Pump Guardian (Simulation)

### 4.1 Concept

**Pump Guardian (simulation)** is a software-only reference implementation and benchmark:

```
Plant/fault simulator (pump curve + motor EC + voltage profiles)
        │
        ▼
Acquisition (200 ms windows @ 50 Hz: RMS V/I, unbalance, THD, harmonics)
        │
        ▼
Healthy baseline I_ref(V)  ──►  r = I_meas / I_ref(V)  +  spectral/load features
        │                                            │
        ▼                                            ▼
┌─────────────────────────────────────────────────────────────────┐
│ Deterministic Safety Supervisor (fixed-priority rules + FSM)    │
│  R0: Sensor validity → SENSOR_FAULT                             │
│  R1: Hard supply fault (U/V, phase loss, unbalance) → TRIP      │
│  R2: Stall/overcurrent/jam → TRIP (with post-sag grace)         │
│  R3: Undercurrent/dry-run (1 s confirm) → TRIP, retry, LOCKOUT  │
│  R4: Classifier advice + rule evidence → CONFIRMING → TRIP      │
│  R5: Advisory alerts (cavitation/bearing/unknown) → log + CAN   │
└─────────────────────────────────────────────────────────────────┘
        │
        ▼
CAN virtual bus (status 0x100, event 0x101, heartbeat 0x102, cmd 0x200)
        │
        ▼
ESP32 Alert Gateway (Python) → Farmer text: "No water — check suction" /
       "High load — inspect valve" / "Supply voltage problem" /
       "Cavitation suspected — maintenance" / "Unclassified — inspect"
```

### 4.2 What is new (simulation-scoped claims)

1. **Voltage-referenced healthy-current baseline and residual `r`** for low-cost farm-pump diagnosis, with explicit separation of voltage variation, unbalance, and sag conditions.
2. **A reproducible voltage-swept pump-fault simulation benchmark** with dry-run, blockage severity, cavitation, supply faults, and load/head confounders, run-wise splits, and baseline implementations.
3. **A fair empirical comparison** of fixed limit, voltage-scaled limit, load-reference-voting proxy (Tsvetkov-style [P012]), rule-only, and learned classifiers across voltage and load conditions.
4. **A safety-supervisor co-design** with fixed-priority rules, 1 s confirmation for hydraulic suspicions, retry/lockout, fail-safe sensor handling, and simulated CAN-to-ESP32 alerting.
5. **An honest identifiability analysis** showing which fault labels (especially partial blockage and cavitation) are and are not supportable from voltage and current alone.

### 4.3 What is NOT claimed

- Real-water or real-pump validation
- Proven field reliability
- Partial-blockage diagnosis accuracy (only anomaly detection)
- Energy savings
- Compliance with electrical safety standards
- Hardware latency, EMI, relay wear, brown-out behaviour
- That no prior work exists outside the reviewed corpus

---

## 5. Falsifiable hypotheses (H1–H5 from `04_gap_analysis.md`)

| ID | Hypothesis | Test | Falsified if |
|---|---|---|---|
| **H1** | Voltage compensation reduces false trips under voltage fluctuation vs fixed limit at equal dry-run recall | Voltage-sweep scenarios, run-wise splits; compare false alarms/pump-hour at recall ≥0.95 | <25% reduction or bootstrap 95% CI includes 0 (support requires ≥50%, see `06_simulation_plan.md` §8) |
| **H2** | Adding load/operating context improves fault classification over voltage compensation alone | Ablation: `r` only vs `r` + context features; macro-F1/AUPRC | Improvement <2 points or inconsistent across voltage/load splits |
| **H3** | Voltage-compensated features enable a tiny MCU-sized classifier to match or beat a larger classifier on dry-run/supply classes | Compare logistic/MLP/1D-CNN parameter counts and PC-emulated latency | Small model loses >5 points macro-F1 on held-out runs |
| **H4** | Partial blockage separable as anomaly but not reliably nameable as blockage from current+voltage alone | Blockage-vs-normal anomaly vs blockage-vs-confounder naming | If naming F1 <0.60 or confounder confusion >30%, downgrade label |
| **H5** | Deterministic supervisor maintains safety invariants and bounded trip latency under sensor/comm faults and model abstention | Fault-injection property tests on state machine | Any invariant violation or p95 trip latency >2 s from confirmed fault |
| **H6** (added 31 December 2026, primary for the revised question) | An active-power limit gives fewer false trips than voltage-adjusted current at equal dry-run recall | New time-based voltage and load sweep with frozen limits; compare false alarms/pump-hour at recall ≥0.95 | <25% reduction or bootstrap 95% CI includes 0 (support requires ≥50%, as for H1) |

---

## 6. Evaluation protocol (from `06_simulation_plan.md`)

### 6.1 Primary metrics
- Event-level recall per fault class (dry run, jam/blockage, supply fault); cavitation as advisory
- Window-level macro-F1, per-class precision/recall/F1 on test runs (transition guard band)
- AUPRC for healthy vs any fault, healthy vs blockage, blockage vs confounders
- Confusion matrix with explicit `UNKNOWN` row/column
- False alarms per pump-hour on healthy voltage-sweep runs
- Fault detection latency: p50/p95 from physical onset to `CONFIRMING` and `TRIP`
- Retry/lockout correctness: transient restart success, persistent lockout, hard-fault no-retry
- Safety: transition coverage, property-test pass rate (P1–P6), fault-injection pass rate
- PC-emulated resource: parameter count, model size (FP32/INT8), feature+ inference time p50/p95, duty-cycle budget vs 200 ms tick

### 6.2 Statistical analysis
- Primary comparisons use ≥5 seeds (target 10), runs as unit for event-level metrics
- Mean ± SD and bootstrap 95% CIs over runs (cluster bootstrap by run and seed)
- H1/H2 paired by scenario/seed; cluster-aware bootstrap for proportions
- Holm–Bonferroni control within pre-registered family (H1, H2, H4)
- Sensitivity: motor/pump parameters ±20%

### 6.3 Ablations (pre-registered)
- Remove voltage compensation → value of G1
- Replace learned `I_ref(V)` with linear/voltage-scaled → necessity of calibration
- Remove load/head variation from training → generalisation
- Remove spectral features → cavitation/blockage dependence
- Remove abstention → confident errors vs `UNKNOWN`
- Remove classifier (B3) → AI value over rules
- Vary confirmation window (0.4/1.0/1.5 s) → latency/false-trip trade-off
- Leakage demonstration: run-wise vs random-window split

---

## 7. Historical four-week execution plan

| Week | Tasks | Deliverable | Stop/go gate |
|---|---|---|---|
| **1** | Pump/motor/supply models, 200 ms features, healthy calibration, `I_ref(V)`, `r`; unit tests (power balance, affinity, monotonicity, sag recovery) | `sim/` core + healthy dataset | Healthy `r` stable (<±5% variation across voltage grid after compensation at nominal load) |
| **2** | Fault/confounder/sensor/comm generator; core + extended matrix ≥5 seeds; manifest, data card, class-overlap plots | Dataset + manifest + data card | Every run traceable and seed-reproducible; no NaN/alignment errors |
| **3** | Supervisor FSM + rules + CAN/gateway; property/fault-injection tests; feature classifier, abstention, calibration; B0–B4 pilot on validation | Working pipeline + property tests | All P1–P6 properties pass; no test-set access yet |
| **4** | Freeze protocol/thresholds; final test run once; metrics/CIs, ablations, sensitivity; results report, limitations, README/HANDOFF | Final tables/figures, report, packaged repo | Results reported with CIs whether positive or negative; no claims beyond simulation scope |

Priority if schedule slips: (1) simulator + core scenarios, (2) supervisor property tests, (3) B0–B4 comparison, (4) classifier/abstention, (5) Wokwi/Simulink demos, (6) optional bearing scenarios. Dropped items recorded in `HANDOFF.md`.

---

## 8. Gaps explicitly out of scope for simulation

- Real industrial CAN captures, real machinery, real fleets, proprietary data
- Actual edge-hardware latency, RAM/flash, energy, thermal measurement
- EMI/EMC, physical sensor accuracy, isolated transceiver behaviour, true CAN controller arbitration/error timing
- Hardware root of trust, secure boot, TPM/secure-element, production OTA, IEC 62443 audit/pen-test
- Certified safety (ISO 26262/IEC 61508) and cyber-security compliance
- Real wide-area federation across physical sites, real digital-twin/LLM production operations
- Farmer user study, long-term field reliability, maintenance workflow integration

These are documented as future work in `05_solution_proposal.md` §11 and `HANDOFF.md`.

---

## 9. Deliverables checklist

The current implementation schedule is in [09](09_level_5_plan.md). The later research deliverables and remaining engineering milestones are tracked in [13](13_project_record_and_roadmap.md).

- [x] `01_research_protocol.md` — search, screening, reliability, limitations
- [x] `03_literature_review.md` — thematic review citing corpus PIDs
- [x] `04_gap_analysis.md` — revised gaps G1–G6, sub-problems, evidence matrix, hypotheses
- [x] `05_solution_proposal.md` — architecture, physics, logic, supervisor, CAN, baselines, limitations, 4-week plan
- [x] `06_simulation_plan.md` — simulator spec, datasets, features, baselines, supervisor verification, metrics, hypotheses, 4-week plan
- [x] `07_simulation_only_scope.md` — **this document** (current scope boundary)
- [x] `08_citation_verification_notes.md` — DOI status, missing abstracts, unverified Nguyen 2026, manual supplement details
- [x] `README.md` — project index, start-here table, corpus glance, limitations
- [x] `HANDOFF.md` — what's done/not done, next tasks, tools, Week-1 checklist
- [x] `sim/` — Python coordinator with OpenModelica plant and tests
- [x] `results/` — metrics, tables, figures, run manifest (after final evaluation)
- [x] Final rendering. `scripts/build_handbook.py` does this instead of `render_report.py`