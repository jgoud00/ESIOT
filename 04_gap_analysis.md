# Gap Analysis: Voltage-Compensated Edge-AI Fault Diagnosis and Protection for Small Farm Pumps

> The latest evidence assessment is in report 13. H1–H5 below are the original hypotheses. H1 has only an exploratory steady-state result; the others are untested. The research question was revised on 31 December 2026: see section 2.0 of `07_simulation_only_scope.md`.

**Project:** Edge-AI Pump Guardian — simulation-first research track  
**Inputs:** 366-paper corpus (`research/corpus/`), literature review (`03_literature_review.md`), and verification notes (`08_citation_verification_notes.md`)  
**Purpose:** Convert the literature synthesis into precise, defensible, testable gaps — and remove claims the evidence cannot support.

---

## 1. What changes from the original gap statement

The original project note listed four gaps. After checking the cited papers and the wider corpus, two gaps remain broadly valid, one must be narrowed, and one cannot rely on an unverified reference.

| Original gap | Verification result | Revised status |
|---|---|---|
| **G1. Voltage changes — closest study uses voting, no correction method** | Tsvetkov (2026) confirmed: learns an active-power load reference during start-up and uses tolerance control plus "two out of three" majority voting; the abstract reports no voltage compensation [12]. Voltage variation/unbalance is independently shown to shift pump operating point and efficiency [219], and unbalance affects modern IE2–IE4 motors [239]. | **Valid, narrowed:** the gap is not "voltage is ignored in protection" (Kirar uses voltage thresholds [92], and unbalance relays exist [232, 265]) but "no explicit healthy current baseline as a function of voltage for pump fault diagnosis/protection." |
| **G2. Fault naming — low-cost unit lacks dry-run protection [Kirar 2023]; another uses flow sensor [Sai Ranjani 2025]** | Kirar's abstract reports ATmega328P protections for thermal overload, single phasing, under/over-voltage, voltage imbalance, and reverse rotation, plus GSM/Android monitoring; dedicated dry-run, cavitation, blockage, or impeller diagnosis is not reported [92]. Sai Ranjani uses a current sensor **plus a flow sensor**, RTC, relay, and keypad, and reports dry-run/overcurrent shut-off within 1–2 s [48]. Rathod et al. also require tank-level and flow sensors, trip after 5 s, retry three times, then require manual reset [17]. | **Valid with wording fix:** low-cost controllers do have dry-run protection when a flow/level sensor is added. The gap is **fault naming from voltage and current alone**, without flow/level sensors, while keeping a safety-grade stop. |
| **G3. Partial blockage — STM32 monitor caught dry run but missed partial blockage [Nguyen et al. 2026]** | Nguyen et al. 2026 could not be identified in OpenAlex/Crossref searches as described; treated as unverified (`08_citation_verification_notes.md`). Independent evidence still supports the underlying difficulty: load-point-dependent current indicators were needed to separate bearing/impeller faults and reduce false alarms [140]; blockage studies rely on pressure/vibration/multi-sensor or flow [22, 37, 74, 125]; a current/torque/power-factor soft sensor for valve/blockage faults reports potential without demonstrating unambiguous separation [80]. | **Valid on independent evidence, not on Nguyen:** partial blockage/impeller clogging is difficult to detect reliably from current magnitude alone under varying load and may overlap with valve-position and bearing/impeller faults. Remove the Nguyen claim unless the paper is supplied and verified. |
| **G4. Fair comparison — fixed-limit vs voltage-corrected across voltages not found** | The corpus contains voltage-effect performance studies [219, 239], voltage-protection designs [92, 265], and load-point-aware current diagnosis [140], but no pump-fault study was found that compares fixed-limit and voltage-compensated diagnosis across controlled voltage sweeps on the same dataset. Reviews note inconsistent test rigs, preprocessing, and metrics [60, 104]. | **Valid as a scoped negative claim:** "to the best of our knowledge, within the reviewed corpus, no study compares fixed-limit and voltage-compensated current diagnosis across voltage sweeps for small farm-pump fault diagnosis." It must be framed as a simulation comparison (current scope), not real-water testing. |

---

## 2. Revised gap register

Twelve sub-problems (`PG1`–`PG12`) are grouped into six research gaps (`G1`–`G6`) with simulation-phase closure criteria. Each gap is phrased so the project can fail it honestly.

| Sub-problem | Description | Parent gap |
|---|---|---|
| PG1 | No voltage-normalised healthy-current baseline | G1 |
| PG2 | Load/operating-context confounder not modelled with voltage | G1 |
| PG3 | Unbalanced/sag transients treated as ordinary faults | G1 |
| PG4 | Overlapping current signatures across fault types | G2 |
| PG5 | Blockage/valve/impeller ambiguity | G3 |
| PG6 | No calibrated abstention/confidence for low-cost classifiers | G2 |
| PG7 | Operating-point and head variation not characterised | G3 |
| PG8 | Leakage-prone random-window evaluation practice | G4, G6 |
| PG9 | No open, reproducible voltage-swept simulation benchmark | G6 |
| PG10 | Confuser scenarios and label ambiguity under-specified | G3, G6 |
| PG11 | MCU resource/latency feasibility asserted, not measured | G5 |
| PG12 | CAN/ESP32 alerting and comm-fault behaviour not studied | G5 |

### G1 — No voltage-compensated healthy-current baseline for low-cost pump diagnosis

**Gap statement.** Low-cost pump protection measures voltage to trip on supply faults or measures current with a fixed limit, but does not model the healthy motor current as a function of supply voltage and pump operating context. Voltage variation and unbalance shift the operating point and current [219, 226, 239], while load-point-aware current analysis is needed for reliable mechanical diagnosis [140]. Tsvetkov's active-power reference is load-referenced and voted, but not voltage-normalised, requires 30/60 minutes of steady operation for reference formation, and reports 14 s dry-run and 85 s cavitation detection [12].

**Why it matters.** A fixed current limit calibrated at nominal voltage will false-alarm when voltage rises (higher current) and may miss dry running when voltage falls (current drop is partly supply-induced, not a full unload). The detector needs an expected-current model.

**How the simulation closes it.** Fit a baseline `I_ref(V, context)` from labelled healthy runs across a voltage grid (for example 0.80–1.15 p.u., balanced and unbalanced) and compute `r = I_meas / I_ref(V)`. Compare against a fixed nominal limit on identical runs.

**Minimum evidence.** On held-out voltage profiles, the compensated ratio must lower false-trip rate at fixed detection recall relative to fixed-limit and simple voltage-scaled thresholds, or the gap claim must be withdrawn for that regime. Acceptance target (design, not result): ≥50% reduction in false alarms per pump-hour at ≥95% dry-run recall, with bootstrap confidence intervals across ≥5 seeds.

**Related gaps.** PG1 (voltage-normalised baseline), PG2 (load/operating-context confounder), PG3 (unbalanced/sag transients).

---

### G2 — Fault naming from current and voltage alone is not demonstrated

**Gap statement.** Existing low-cost devices either (a) protect against supply/overload faults without dedicated hydraulic fault naming [92], or (b) detect dry run/overcurrent quickly by adding a flow or water-level sensor [17, 48]. ML-based pump diagnosis typically uses vibration, pressure, or multi-sensor rigs and laboratory conditions [60, 61, 74, 104, 105]; current-only studies demonstrate cavitation or impeller faults but often require spectral windows, multiple sensors, or controlled speed/load [47, 54, 61, 140]. No reviewed study reports a low-cost, voltage-compensated classifier that separates dry run, jam/blockage, supply fault, and cavitation suspicion with abstention on a microcontroller.

**Why it matters.** A farmer-facing alert that says only "fault" does not tell whether to check water supply, clear a blockage, or call an electrician. But naming every fault confidently from one current channel risks dangerous misdiagnosis.

**How the simulation closes it.** Define a small label taxonomy with explicit overlap/confound scenarios and an "abstain/unknown" class. Evaluate per-class recall and calibration, not just overall accuracy. Treat cavitation and partial blockage as lower-confidence classes; require confidence/abstention.

**Minimum evidence.** Per-class recall for dry-run and supply-fault classes ≥0.90 at ≤2% false-alarm windows on held-out runs; blockage-class recall reported honestly (target ≥0.75) with unknown-rate reported; the classifier must not be the sole trip authority.

**Related gaps.** PG4 (overlapping current signatures), PG5 (blockage ambiguity), PG6 (abstention/calibration).

---

### G3 — Partial blockage and load-confounded faults remain ambiguous from current alone

**Gap statement.** Blockage, closed-valve, impeller clogging, and load changes can all shift the operating point. The current response can be non-monotonic depending on the pump curve, static head, and flow. Block-point-dependent indicators improved false alarms and fault separation for variable-speed pumps [140]. Blockage-severity studies typically use pressure/vibration/current fusion or pressure-only signals [37, 74, 125]; microbrewery valve/blockage work uses current, torque, and power factor with SVM/MLP and reports potential, not established separation [80]. Thus current-only partial-blockage detection may be possible as an **anomaly trend** but is not reliably nameable as blockage by magnitude alone.

**Why it matters.** Overstating blockage detection is the largest scientific credibility risk in the original project. A pump can run at a partially blocked condition with normal current, or draw high current because of a closed valve or high head — all producing similar electrical effects.

**How the simulation closes it.** Include partial blockage at multiple severities (e.g., 10–60% area reduction) and operating points, plus closed-valve, high-head, low-head, and impeller-wear confounders. Use operating-context features (voltage, startup transient, current spectrum, flow-free estimated head proxies) and report where blockage is separable vs not. Test the claim "blockage is detected as an anomaly" separately from "blockage is named correctly."

**Minimum evidence.** Blockage-vs-normal AUPRC and blockage-vs-confuser confusion matrix under multiple voltage/head points. If blockage naming F1 remains below a pre-registered threshold (e.g., 0.60), the claim is downgraded to "blockage/load anomaly — inspect" rather than "blockage."

**Related gaps.** PG4, PG5, PG7 (operating-point variation), PG10 (confuser classes).

---

### G4 — No fair comparison of fixed-limit vs voltage-compensated diagnosis across voltage sweeps

**Gap statement.** Within the reviewed corpus, no pump-fault study evaluates fixed current limit, voltage-scaled limit, load-referenced baseline, and voltage-compensated residual on the same voltage-swept data with run-wise splits. Tsvetkov evaluates load-reference plus voting but not voltage compensation [12]; voltage-effect studies do not evaluate fault classifiers [219, 239]; ML reviews report inconsistent datasets and metrics [60, 104].

**Why it matters.** Without a common baseline, a high accuracy figure can be explained by voltage-correlated artefacts, balanced test sets, or thresholds tuned on the test distribution. A simulation benchmark can isolate the effect of voltage compensation cleanly.

**How the simulation closes it.** Implement each baseline as a first-class experimental arm with identical scenarios, labels, split protocol, and metric computation. Ablate voltage compensation, load context, confirmation window, and classifier complexity.

**Minimum evidence.** Pre-registered baseline table with ≥5 seeds, run-wise held-out scenarios, macro-F1, AUPRC, per-class recall, false alarms per pump-hour, detection latency, and calibration; statistical comparison with bootstrap confidence intervals. Any claimed improvement must survive voltage-unseen and load-unseen splits.

**Related gaps.** PG8 (leakage-prone evaluation), PG9 (no open benchmark).

---

### G5 — No deterministic safety supervisor co-designed with a learned pump classifier on an MCU

**Gap statement.** Embedded motor/pump AI studies focus on inference accuracy and latency [278, 279, 352, 357, 360, 363, 366]. Low-cost protection designs focus on deterministic relay logic and sensors [17, 48, 92, 265]. None of the reviewed studies combines (i) fixed-priority deterministic safety rules, (ii) a confidence-aware learned classifier with abstention, (iii) one-second confirmation and retry/lockout state machine, and (iv) fault-class alert transport over CAN to an ESP32 gateway.

**Why it matters.** Machine learning can misclassify out-of-distribution events; safety trips must remain predictable and testable. Float/quantised arithmetic, brown-outs, and supply noise can corrupt inference. A fixed-priority supervisor is the standard engineering answer: deterministic rules have final authority, AI only informs diagnosis and non-critical advice.

**How the simulation closes it.** Specify a state machine (`STARTING → RUNNING → CONFIRMING → TRIP → RETRY → LOCKOUT`, plus `SENSOR_FAULT` and `COMM_FAULT`) and rule priority table. Simulate sensor dropout, noise, voltage sags, and model abstention; assert safety invariants (e.g., no trip bypass on sensor fault; lockout requires manual reset; pump starts only when voltage within bounds).

**Minimum evidence.** Executable state-machine tests with transition coverage, fault-injection tests for sensor/communication loss, and bounded trip latency (e.g., p95 ≤ 1.5 s from confirmed fault, including the intentional 1 s confirmation delay). No claim of hardware validation; tests run in the simulator.

**Related gaps.** PG11 (MCU resource feasibility not tested on hardware), PG12 (CAN/ESP32 alerting not field-tested).

---

### G6 — No open, leakage-free, voltage-swept simulation benchmark for farm-pump fault diagnosis

**Gap statement.** Existing datasets are test-rig or industrial recordings [39, 55, 56, 145]; none provides a controlled voltage-sweep protocol with balanced/unbalanced supply, sag/fluctuation profiles, dry-run, blockage severity, cavitation, and confounders for small farm pumps. Evaluation practice often uses random window splits and balanced accuracy, which overstates field performance [60, 104]. A reproducible simulator with scenario configs, seeds, and a fixed metric harness is missing.

**Why it matters.** Reproducibility and fair baselines are the core contribution a simulation-only project can defensibly make.

**How the simulation closes it.** Build a seeded Python simulator (pump/motor/voltage/fault/sensor/communication models) plus a benchmark release: scenario YAML, data dictionary, label schema, baseline results, and an evaluation script.

**Minimum evidence.** One-command regeneration of all scenarios from seeds; documented model equations and parameter sources/ranges; train/val/test split manifest by run; baseline results table; data-quality checks (no NaN, aligned time bases, exact label onset); code and outputs versioned.

**Related gaps.** PG8, PG9, PG10, PG11, PG12.

---

## 3. Gap-to-claim-to-evidence matrix

| ID | Gap | Strongest corpus evidence | Evidence limitation | What simulation can prove | What it cannot prove |
|---|---|---|---|---|---|
| G1 | Voltage-compensated baseline missing | [12, 92, 140, 219, 239] | Abstracts only; no full-text extraction of baselines; no farm-pump voltage sweep dataset | Method reduces false alarms / improves recall vs fixed limits under simulated voltage sweeps | Real pump hydraulic parameters for all farms; real sensor accuracy |
| G2 | Fault naming from V+I alone not shown | [17, 48, 60, 61, 92, 104] | Some cited 2025–2026 papers lack abstracts (P036, P022) | A small classifier can separate defined classes with calibrated abstention in simulation | Field-grade diagnostic accuracy; legal/standards certification |
| G3 | Partial blockage ambiguous | [37, 74, 80, 125, 140] | No Nguyen 2026 verification; blockage physics simplified in simulation | Whether and when blockage is separable from load/valve/head confounders | Exact blockage severity in real pumps from current alone |
| G4 | No fair comparison across voltages | [12, 60, 104, 219, 239] | Scoped negative claim only (corpus-limited) | Controlled comparison of baselines and ablation of voltage compensation | Literature-wide absence of unpublished/other-language work |
| G5 | Safety supervisor + edge AI co-design missing | [17, 48, 92, 265, 279, 357, 363, 366] | No reviewed MCU implementation combines all elements | Deterministic state machine, priority rules, latency in simulation; PC-emulated resource profile | Real MCU timing, EMC, watchdog brown-out, relay wear, electrical safety |
| G6 | No open voltage-swept simulation benchmark | [33, 39, 55, 56, 60, 104] | Existing datasets not checked for licensing/full content | Reproducible generator, splits, metrics, baseline table | Representativeness of synthetic data; real-world distribution shift |

---

## 4. Falsifiable hypotheses

The simulation plan (`06_simulation_plan.md`) is designed around hypotheses that can fail. Thresholds are design targets, fixed before running the final evaluation.

| ID | Hypothesis | Test | Falsified if |
|---|---|---|---|
| **H1** | Voltage compensation reduces false trips under voltage fluctuation compared with a fixed current limit at equal dry-run recall. | Voltage-sweep scenarios, run-wise splits; compare false alarms per pump-hour at recall ≥0.95. | No significant reduction (bootstrap 95% CI includes 0, or <25% relative reduction). |
| **H2** | Adding load/operating context improves fault classification over voltage compensation alone. | Ablation: `r` only vs `r` + context features; macro-F1/AUPRC. | Improvement <2 points or not consistent across voltage/load splits. |
| **H3** | Voltage-compensated features enable a small MCU-sized classifier to match or beat a larger classifier on dry-run and supply-fault classes. | Compare logistic regression/MLP/1D-CNN parameter counts and PC-emulated latency. | Small model loses >5 points macro-F1 on held-out runs. |
| **H4** | Partial blockage is separable from normal at moderate severity as an anomaly, but not reliably nameable as blockage from current+voltage alone. | Blockage-vs-normal detection vs blockage-vs-confounder classification. | If blockage naming reaches high F1 (>0.80) with low confusions — then the original stronger claim gains support. |
| **H5** | The deterministic supervisor maintains safety invariants and bounded trip latency under sensor/communication faults and model abstention. | Fault-injection tests on state machine; property-based checks. | Any test violates a safety invariant (e.g., trip bypass, uncommanded restart) or p95 latency target. |

---

## 5. Novelty claims (defensible, simulation-scoped)

The project can claim the following contributions **for a simulation study**, provided the experiments support them:

1. **A voltage-referenced healthy-current baseline and compensated residual formulation** for small induction-motor farm pumps, with explicit separation of voltage variation, unbalance, and sag conditions.
2. **A voltage-aware fault-diagnosis benchmark** with dry-run, block/load, cavitation, supply-fault, and confounder scenarios, run-wise splits, and reproducible seeds.
3. **A systematic baseline comparison** of fixed limit, voltage-scaled limit, load-referenced voting (Tsvetkov-style), rule-only, and lightweight learned classifiers under identical voltage sweeps.
4. **A safety-supervisor co-design** in which deterministic priority rules retain trip authority and a small classifier provides fault names with abstention, with simulated CAN-to-ESP32 alerting and state-machine verification.

It must **not** claim: real-water or real-pump validation; proven field reliability; partial-blockage diagnosis accuracy; energy savings; compliance with electrical safety standards; hardware latency; or that no prior work exists outside the reviewed corpus.

---

## 6. What would falsify the overall project

The project's core value proposition is that a voltage-compensated current+voltage approach is meaningfully better than simple protection for small farm pumps. In simulation, this would be undermined if:

1. voltage-compensated residual does not beat a simple voltage-scaled threshold or Tsvetkov-style active-power baseline on held-out voltage/load profiles;
2. fault classes cannot be separated above chance once voltage, load, and confounders are varied, and the abstention rate makes alerts useless;
3. the supervisor and classifier cannot both fit MCU-class budgets (PC-emulated) without losing safety latency;
4. results depend on random-window leakage and disappear under run-wise splits.

Reporting these outcomes honestly is a valid research result. The gap analysis deliberately preserves that possibility.

---

## References (cited in this document)

[12] A. N. Tsvetkov. "Adaptive control algorithms for electric drives of irrigation pumping units in the context of agricultural digitalization: bench studies and on-farm verification." *Agrarian science*, 2026. https://doi.org/10.32634/0869-8155-2026-409-08-175-180 (corpus P012)

[17] Dhiraj Rathod, Sumit Rajput, Mohit Pawar, Pravin Pawar, Rajesh Pashikanti. "Design and Implementation of a Smart Water Pump Control System with Dry-Run Protection." *IEEE Technology & Engineering Management Conference - Asia Pacific (TEMSCON-ASPAC)*, 2026. https://doi.org/10.1109/temscon-aspac69489.2026.11832938 (corpus P017)

[22] Harshavardhan N, Karthik Radha, Ranjeeth R K, Ajil Raj M G, Jaya Suriya K. "Ml-Assisted Irrigation Advisory System and Flow- Based Dry Run Protection in Agricultural Pumps." *2026 International Conference on Computing, Intelligence, and Applications (CIACON)*, 2026. https://doi.org/10.1109/ciacon70148.2026.11688485 (corpus P022)

[33] Saif Ullah, Muhammad Farooq Siddique, Jong-Myon Kim. "Multi-sensor observer-based residual learning with Auto-Permutation Feature Importance for fault diagnosis of multistage centrifugal pumps under variable pressures." *Scientific Reports*, 2025. https://doi.org/10.1038/s41598-025-32726-z (corpus P033)

[37] Nagendra Singh Ranawat, Ankur Miglani, Pavan Kumar Kankar. "Blockage detection in centrifugal pump using semi-supervised machine learning based on SVM and LSTM." *Measurement Science and Technology*, 2025. https://doi.org/10.1088/1361-6501/adbb08 (corpus P037)

[39] Angelo Martone, Alessia D’Ambrosio, Michele Ferrucci, Assuntina Cembalo, Gianpaolo Romano, Gaetano Zazzaro. "Sensor-Based Monitoring Data from an Industrial System of Centrifugal Pumps." *Data*, 2025. https://doi.org/10.3390/data10060091 (corpus P039)

[47] Yasuhiro Kamino, Makoto Kanemaru, Ryotaro Shinozuka, Tomoyuki Iwawaki, Ken Hirakida, Koji Irikiin, Toshihiko Miyauchi. "Cavitation Detection Method for Pumps Based on Motor Current Signature Analysis." *Electrical Engineering in Japan*, 2025. https://doi.org/10.1002/eej.23508 (corpus P047)

[48] K Sai Ranjani, Sarvesan Lathika, T. Jaya, Srigitha. S. Nath. "Design and Execution of an ATmega328P-Based Agricultural Motor Controller with Dry-Run and Overcurrent Protection." *2025 10th International Conference on Smart Structures and Systems (ICSSS)*, 2025. https://doi.org/10.1109/icsss66939.2025.11346287 (corpus P048)

[54] Weitao Zeng, Peijian Zhou, Yanzhao Wu, Denghao Wu, Maosen Xu. "Multicavitation States Diagnosis of the Vortex Pump Using a Combined DT-CWT-VMD and BO-LW-KNN Based on Motor Current Signals." *IEEE Sensors Journal*, 2024. https://doi.org/10.1109/jsen.2024.3446170 (corpus P054)

[55] S. Bruinsma, R.D. Geertsma, R. Loendersloot, T. Tinga. "Motor current and vibration monitoring dataset for various faults in an E-motor-driven centrifugal pump." *Data in Brief*, 2024. https://doi.org/10.1016/j.dib.2023.109987 (corpus P055)

[56] Cem Ekin Sunal, Vladan Velisavljevic, Vladimir Dyo, Barry Newton, Jake Newton. "Centrifugal Pump Fault Detection with Convolutional Neural Network Transfer Learning." *Sensors*, 2024. https://doi.org/10.3390/s24082442 (corpus P056)

[60] Salman Khalid, Soo-Ho Jo, Syed Yaseen Shah, Joon Ha Jung, Heung Soo Kim. "Artificial Intelligence-Driven Prognostics and Health Management for Centrifugal Pumps: A Comprehensive Review." *Actuators*, 2024. https://doi.org/10.3390/act13120514 (corpus P060)

[61] Yuejiang Han, Jiamin Zou, Alexandre Presas, Yin Luo, Jianping Yuan. "Off-Design Operation and Cavitation Detection in Centrifugal Pumps Using Vibration and Motor Stator Current Analyses." *Sensors*, 2024. https://doi.org/10.3390/s24113410 (corpus P061)

[74] Shivam Gautam, Rajiv Tiwari, D J Bordoloi. "Diagnosis of different degree of blockage levels in the Centrifugal Pump Employing Vibration, Pressure and Current Data through Artificial Neural Network." *Journal of Dynamics, Monitoring and Diagnostics*, 2024. https://doi.org/10.37965/jdmd.2024.573 (corpus P074)

[80] Marcio Rafael Buzoli, Matheus Luis Despirito, Fabio Romano Lofrano Dotto, Pedro de Oliveira Conceição Junior, Andre Luis Dias. "Intelligent Fault Diagnosis of Centrifugal Pump Valves in Microbreweries." *International Electronic Conference on Sensors and Applications (ECSA)*, 2024. https://doi.org/10.3390/ecsa-11-20360 (corpus P080)

[92] M. K. Kirar. "IoT Based Remote Monitoring, Control, and Protection of Irrigation Water Pumping System." *Journal of operation and automation in power engineering*, 2023. https://doi.org/10.22098/joape.2023.9265.1647 (corpus P092)

[104] Cem Ekin Sunal, Vladimir Dyo, Vladan Velisavljevic. "Review of Machine Learning Based Fault Detection for Centrifugal Pump Induction Motors." *IEEE Access*, 2022. https://doi.org/10.1109/access.2022.3187718 (corpus P104)

[105] Lei Chen, Lijun Wei, Yu Wang, Junshuo Wang, Wenlong Li. "Monitoring and Predictive Maintenance of Centrifugal Pumps Based on Smart Sensors." *Sensors*, 2022. https://doi.org/10.3390/s22062106 (corpus P105)

[125] Rajiv Tiwari, D.J. Bordoloi, Aakash Dewangan. "Blockage and cavitation detection in centrifugal pumps from dynamic pressure signal using deep learning algorithm." *Measurement*, 2021. https://doi.org/10.1016/j.measurement.2020.108676 (corpus P125)

[140] Vincent Becker, Thilo Schwamm, Sven Urschel, Jose Alfonso Antonino-Daviu. "Two Current-Based Methods for the Detection of Bearing and Impeller Faults in Variable Speed Pumps." *Energies*, 2021. https://doi.org/10.3390/en14154514 (corpus P140)

[145] Pier Francesco Orrù, Andrea Zoccheddu, Lorenzo Sassu, Carmine Mattia, Riccardo Cozza, Simone Arena. "Machine Learning Approach Using MLP and SVM Algorithms for the Fault Prediction of a Centrifugal Pump in the Oil and Gas Industry." *Sustainability*, 2020. https://doi.org/10.3390/su12114776 (corpus P145)

[219] P. Giridhar Kini, Ramesh C. Bansal, R. S. Aithal. "Performance Analysis of Centrifugal Pumps Subjected to Voltage Variation and Unbalance." *IEEE Transactions on Industrial Electronics*, 2008. https://doi.org/10.1109/tie.2007.911947 (corpus P219)

[226] V. Kryvonosov, S. Prokopenko. "Mathematical model of an induction motor for functional diagnostics under supply network voltage unbalance." *Energy and automation*, 2026. https://doi.org/10.31548/energiya4(86).2026.079 (corpus P226)

[232] Ahmed Dawood, Mohamed A. Ismeil, Hany S. Hussein, B. M. Hasaneen, A. M. Abdel-Aziz. "An Efficient Protection Scheme Against Single-Phasing Fault for Three-Phase Induction Motor." *IEEE Access*, 2024. https://doi.org/10.1109/access.2024.3351106 (corpus P232)

[239] Jonathan Munoz Tabora, Maria Emilia De Lima Tostes, Edson Ortiz De Matos, Ubiratan Holanda Bezerra, Thiago Mota Soares, Bruno Santana De Albuquerque. "Assessing Voltage Unbalance Conditions in IE2, IE3 and IE4 Classes Induction Motors." *IEEE Access*, 2020. https://doi.org/10.1109/access.2020.3029794 (corpus P239)

[265] M. Sudha, P. Anbalagan. "A Novel Protecting Method for Induction Motor Against Faults Due to Voltage Unbalance and Single Phasing." *Annual Conference of the IEEE Industrial Electronics Society (IECON)*, 2007. https://doi.org/10.1109/iecon.2007.4460176 (corpus P265)

[278] Sara Sghiouri, Hamza Sabir, Mohamed Bezza, Soukayna Tantani. "Real-Time Fault Diagnosis of Induction Motors Based on Stator Current Analysis and Embedded Machine Learning on a Cost-Effective Testing Platform." *International Conference on Circuit, Systems and Communication (ICCSC)*, 2026. https://doi.org/10.1109/iccsc71566.2026.11650243 (corpus P278)

[279] Ashish Gurusiddha Kamble, Swapnil Gadgune. "Vibration–Current Signature Fusion with a Self-Learning Edge Monitor for AI-Enabled Fault Detection in Industrial Induction Motors." *International Journal of Electronics and Communication Engineering*, 2026. https://doi.org/10.14445/23488549/ijece-v13i12p112 (corpus P279)

[352] Kai-Po Chan, Owen Haney, Chang-Hsing Lee, Yue-Qi Wu, Wei-Chen Yeh, Yen-Jen Chen. "An Edge AI-Based Anomaly Detection System for Predictive Motor Maintenance." *International Joint Conference on Computer Science and Software Engineering*, 2026. https://doi.org/10.1109/jcsse68839.2026.11596737 (corpus P352)

[357] Yahui Huang, Wei Wang. "Lightweight Edge AI for Real‐Time Fault Diagnosis of Industrial Motors Using STM32 and TinyML." *Engineering Reports*, 2026. https://doi.org/10.1002/eng2.71221 (corpus P357)

[360] Mohamed Yanis Hiou, Hamza Akroum. "Real-Time Low-End Embedded AI-Based Motor Anomaly Detection for Industrial Applications." *International Conference on Electrical Sciences and Technologies in Maghreb*, 2026. https://doi.org/10.1109/cistem68888.2026.11807831 (corpus P360)

[363] Kang An, Jingfeng Lu, Quanjing Zhu, Xiaoxian Wang, Clarence W. De Silva, Min Xia, Siliang Lu. "Edge Solution for Real-Time Motor Fault Diagnosis Based on Efficient Convolutional Neural Network." *IEEE Transactions on Instrumentation and Measurement*, 2023. https://doi.org/10.1109/tim.2023.3276513 (corpus P363)

[366] Siliang Lu, Gang Qian, Qingbo He, Fang Liu, Yongbin Liu, Qunjing Wang. "In Situ Motor Fault Diagnosis Using Enhanced Convolutional Neural Network in an Embedded System." *IEEE Sensors Journal*, 2019. https://doi.org/10.1109/jsen.2019.2911299 (corpus P366)
