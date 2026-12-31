# Literature Review: Voltage-Compensated Edge-AI Fault Diagnosis and Protection for Small Farm Pumps

> The subsequent measurement audits are documented in reports 10–12. This review summarizes the earlier literature search.

**Project:** Edge-AI Pump Guardian — simulation-first research track  
**Review date:** 30 December 2026  
**Corpus:** 366 peer-reviewed records, all with DOI syntax checked and DOIs resolved via doi.org (366/366)  
**Evidence base:** 4,495 deduplicated candidate records harvested from OpenAlex (60 successful queries) plus 25 manually enriched Crossref/Semantic Scholar supplement records. The full corpus, screening log, and citation map are in `research/corpus/`.

---

## 1. Reading guide and scope

This review synthesises evidence relevant to a low-cost, motor-current-based fault diagnosis and protection system for small farm irrigation pumps operating under unstable supply voltage. The target system must do five things: (a) learn what a healthy pump's current looks like as a function of supply voltage and operating context; (b) detect abnormal operation with a one-second recheck; (c) name the most likely fault or abstain; (d) trip the pump safely; and (e) carry the result over CAN to an ESP32 for farmer alerting.

The corpus was screened into six themes: pump fault monitoring (210), pump electrical/hydraulic modelling (9), pump IoT/farm systems (4), motor voltage/protection (49), motor current-signature diagnostics and ML (77), and edge/embedded diagnosis (17). Records are labelled `P001`–`P366`; citations below use those identifiers and resolve to numeric references in the rendered document.

Three cautions frame the review. First, the literature is dominated by **laboratory pump test rigs with vibration sensors**, not farm pumps under voltage fluctuation. Second, **abstract-level screening** cannot verify every method detail; claims below are limited to what the title/abstract evidence supports. Twenty-nine included records were manually added because automated screening missed them or because they are directly relevant benchmarks (including the user-cited references). Third, the corpus contains adjacent-conditioning and non-farm applications (for example, submersible oil pumps, vortex pumps, and microbrewery pumps). Their methods inform the design, but their accuracy figures should not be transferred to farm pumps without validation.

---

## 2. Farm-pump operating context

### 2.1 The pump is a coupled hydraulic–electrical load

A centrifugal pump operates at the intersection of its pump characteristic (head–flow) and the system resistance curve. Any change in static head, friction, valve position, or impeller condition moves that intersection and changes shaft power and motor current. Voltage variation adds a second shift: it changes motor torque–speed behaviour, so the same hydraulic system can draw different current and operate at a different efficiency point. This coupling is the central technical difficulty for any current-only fault detector.

Experimental work on induction-motor-driven centrifugal pumps subjected to **voltage variation and unbalance** shows that both over- and under-voltage move the operating point, degrade efficiency, and alter current [219]. A custom simulation model of an induction-motor centrifugal-pump system separates flow-rate, pressure, and performance transients [213]; a reduced-order linearised model for an induction-motor centrifugal fan/pump system provides a compact dynamic representation suitable for closed-loop analysis [212]. A MATLAB/Simulink pump-system model links reservoir, valve, pipeline, and mechanical pump for velocity and throttle control [215]. Torque-estimation work on a horizontal pipe network computes the working point from the intersection of pump and system curves and targets later hardware-in-the-loop simulation [216].

These modelling studies matter methodologically: a meaningful simulation testbed for this project should include **pump curve, system curve, motor slip/torque, and a voltage-dependent motor model**, not a single scalar "current vs fault" lookup table.

### 2.2 Why small farm pumps are a distinct problem

Small agricultural pumping systems are typically three-phase or single-phase induction-motor sets used for irrigation, with limited instrumentation and intermittent operation. A study of electrical fault detection for centrifugal water pumps in agriculture notes that supply imbalance, poor power quality, and mechanical failures all produce faults [160]. Work on induction motors under supply-network voltage unbalance in agro-industrial complexes reports substantial annual failure rates and emphasises insulation damage pathways [226]. Voltage-unbalance effects persist across modern high-efficiency classes (IE2, IE3, IE4) [239]; voltage sags and interruptions cause transient overcurrents and re-acceleration currents that can exceed direct-start magnitudes [270], and sag recovery depends on load type, sag magnitude, and protection settings [227].

At the same time, low-cost farm controllers already exist. A widely cited architecture uses an ATmega328P with voltage and current sensing, relay protection against thermal overload, single phasing, under/over-voltage, voltage imbalance, and reverse rotation, plus SIM900 GSM and an Android application for remote monitoring [92]. That system demonstrably covers supply-side protections but does **not** report dedicated dry-running, cavitation, blockage, or impeller diagnostics, and it does not estimate a voltage-compensated healthy current reference. Conversely, a low-cost ATmega328P controller with a flow sensor and real-time clock reports dry-run and overcurrent shut-off within one to two seconds [48]; a tank-level-and-flow controller trips after 5 s of no flow, retries three times, then locks out until manual reset, with zero false positives in 20 normal-flow tests [17]. These designs validate the need and the safety pattern (trip, retry, lockout, manual reset) while confirming a sensor-cost barrier: flow and level sensors add plumbing, installation, and fouling risk.

A 2025 flow-based dry-run protection system for agricultural pumps combines ML-assisted irrigation advice with flow-based protection [22], but its abstract is unavailable in the indexed metadata, so its detection performance cannot be independently assessed here. Similarly, a 2025 edge-based intelligent fault-diagnosis paper for centrifugal pumps in microbreweries is directly relevant in title and venue [36] but has no retrievable abstract; its claims should be checked in full text before being used as quantitative evidence.

### 2.3 Supply voltage is both a disturbance and a clue

Voltage is already measured for protection in several low-cost designs [92, 265]. A design for protection against unbalance and single-phasing samples all three phase voltages with potential transformers and compares them against reference values using a PIC microcontroller [265]. More recent machine-learning work estimates negative-sequence voltage factor from motor measurements to detect unbalance online [234]. A 2007 protection scheme and a 2024 single-phasing protection scheme explicitly target the same supply-side fault family [232].

However, **measuring voltage for protection is not the same as conditioning current diagnostics on voltage**. In the reviewed corpus, no pump-fault study was found that builds an explicit healthy current baseline as a function of supply voltage and uses a voltage-normalised residual as the primary fault feature for a low-cost farm pump. The closest work is Tsvetkov (2026), which learns a **load reference from active power** during start-up and flags deviations with a "less–normal–more" tolerance and a two-of-three voting logic [12]. That approach is load-referenced but not voltage-compensated, requires up to 60 minutes of steady operation to set the final reference, and reports detection times of 14 ± 3 s for dry running and 85 ± 12 s for cavitation [12]. For a one-second confirmation target, it is a reference point and a baseline, not a solved design.

---

## 3. Failure modes and their current signatures

### 3.1 What can go wrong in a small centrifugal pump

The review literature converges on a recurring fault taxonomy: cavitation, dry running, impeller damage or blockage, bearing wear, seal leakage, shaft misalignment or imbalance, and supply/motor electrical faults [60, 104, 105, 110]. Industrial-scale reviews of AI-driven prognostics and health management for centrifugal pumps group these into mechanical, hydraulic, and electrical categories and note that data-driven methods dominate recent work [60]. A separate review of fault detection in pumping systems similarly surveys vibration, MCSA, and AI methods [110]. For a small farm pump, the commercially critical subset is narrower: dry running (burnout), cavitation (impeller erosion, noise, efficiency loss), partial blockage or impeller clogging (reduced delivery, possible overload), bearing/seal degradation, and supply voltage/phase faults.

### 3.2 Cavitation

Cavitation is the best-studied pump fault in the current-signature literature. Induction-motor stator current responds to cavitation-induced load fluctuations, but the useful signature is subtle. One 2015 study characterised the motor current signature of a centrifugal pump at cavitation and normal operating points, showing that root-mean-square and peak-to-peak current vary with load and that the cavitation signature depends on operating condition [188, 189]. A 2018 stator-current-signature protection system was proposed specifically against cavitation [178]. A 2024 IEEE Sensors Journal study combined dual-tree complex wavelet transform and variational mode decomposition on motor current, reporting 94.22% average recognition across flow conditions for multiple cavitation states in a vortex pump [54]. A 2024 pumped-storage centrifugal-pump study used motor current signal analysis for cavitation detection [59]. A 2020 Hilbert–Huang transform study extracted pump instability features from motor current under cavitation [146], and a 2025 study used online current-signature analysis for cavitation assessment under both stable and fluctuating speed [44].

Newer work proposes a simple PSD "foot" metric around the fundamental for cavitation detection [47]. Cavitation detection is also possible with current and power signatures of a submersible pump at multiple operating points [200], and sensorless cavitation detection with electrical signatures was demonstrated more than fifteen years ago [204]. Han et al. (2024) tested off-design operation and cavitation with both accelerometers and Hall-effect current sensors, reporting that each modality was effective and that combining vibration and stator current gave the most reliable operation diagnosis [61]. Importantly for a low-cost current-only product, current-based cavitation detection is feasible but usually uses window lengths and spectral methods that are more complex than a simple RMS threshold, and performance depends on flow rate and operating point [54, 61]. For a tiny farm-pump classifier, cavitation should therefore be treated as a lower-confidence class, with abstention and trending rather than aggressive instant tripping.

### 3.3 Dry running and no-water conditions

Dry running removes the hydraulic load from the motor. In many induction-motor pumps this reduces current below the normal loaded value, but the magnitude of the drop depends on the pump curve, motor magnetising current, and supply voltage. A voltage sag can reduce current in a loaded pump too; conversely, a blocked discharge can increase current while a dry suction can decrease it. This overlap is why simple under-current thresholds are known to be fragile.

No current-only farm-pump dry-run study was found in the corpus that reports voltage-compensated detection. Tsvetkov's load-reference approach uses active power and reports dry-run detection at 14 ± 3 s and cavitation at 85 ± 12 s in 140 bench experiments, with 96.4% correct mode identification and on-farm validation over 720 h [12]. Sensor-based low-cost controllers detect no-flow conditions in 1–2 s [48] or after 5 s with a three-retry lockout [17], but require flow or level sensors. Reports of "dry-run protection" in the broader IoT literatures should be checked for sensor dependence and detection latency.

### 3.4 Blockage, impeller clogging, and valve faults

Blockage is the most ambiguous fault family in current-only diagnostics. In a centrifugal pump, impeller clogging or a partially closed discharge valve can shift the operating point; depending on where the pump is operating on its curve, current can rise, fall, or stay nearly unchanged while flow and head change substantially. Becker et al. (2021) explicitly addressed this by making current-spectrum fault indicators a function of the hydraulic load point (LoPoFIA) and adding advanced transient current signature analysis (ATCSA) for bearing, impeller clogging, and cracked impeller faults; both methods reduced false alarms relative to fixed MCSA, and LoPoFIA helped separate bearing from impeller defects [140]. That result is a strong warning against load-blind current thresholds.

Several recent studies use pressure, vibration, or multi-sensor data to detect blockage severity. A semi-supervised SVM+LSTM method uses statistical features of discharge pressure and pseudo-labels from unlabelled data [37]. A 2024 study diagnosed three blockage levels with vibration, pressure, and current data using an artificial neural network [74]. Dynamic-pressure blockage and cavitation detection with deep learning has also been reported [125]. An InceptionV3 image-based blockage diagnosis [34] and butterfly-optimisation feature selection for blockage detection [93] are metadata-only in this corpus, so their quantitative performance is not evaluated here. In microbreweries, a soft-sensor approach using pump-drive current, torque, and power factor trained SVM and MLP models for valve positioning and blockage faults, reporting potential rather than a definitive field accuracy [80]. The same group's 2021 work reported 88.7% accuracy for cavitation diagnosis using motor current available through PROFINET smart relays [139].

For this project the practical consequence is that **blockage cannot be named reliably from current magnitude alone**. The classifier must be allowed to output "blockage/load anomaly" vs "unknown", and the rule layer should treat high current with voltage-compensated residual as a jam/overload trip, low current as dry-run/no-water suspicion, and rapid spectral changes as cavitation suspicion. It should not promise precise sub-fault naming beyond what features support (see `04_gap_analysis.md`).

### 3.5 Bearing, seal, and impeller mechanical faults

Bearing faults are extensively studied through vibration and motor current. Classical vibration analyses with SVM, CWT, and MLP [130, 155, 192] are numerous, and deep models on vibration scalograms achieve high laboratory accuracy [57, 81, 83, 126]. Current-based bearing diagnosis includes deep learning and information fusion [309, 319], LSTM on motor current [310], and stator-current feature methods [295, 311]. For small farm pumps, however, bearing and seal degradation are slow-developing and are not the primary reason for an immediate relay trip; they are more suitable as low-urgency alerts or as part of a longer-term condition-monitoring layer. The immediate safety function is dry run, jam/overload, and supply fault.

### 3.6 Supply voltage, unbalance, sag, and single-phasing

Supply disturbances are both a cause of pump damage and a confounder for current diagnosis. Experimental and modelling work establishes four relevant effects:

1. **Voltage magnitude and unbalance move the pump operating point** and can reduce efficiency; both over-voltage and under-voltage matter [219].
2. **Voltage unbalance causes negative-sequence current and heating**, with class-dependent effects across IE2–IE4 motors [239]; mathematical models exist for functional diagnostics under unbalance [226].
3. **Voltage sags cause transient overcurrents and re-acceleration**; post-sag currents can exceed direct-start levels and depend on load and sag duration [227, 270].
4. **Unbalanced supply can mimic stator winding fault signatures in current**, requiring careful separation using Park vector modulus or similar features [329]. Load-torque oscillations and eccentricity can also produce overlapping current spectral signatures and require time-frequency treatment to distinguish [335].

Protection relays for unbalance and single-phasing already exist at low cost [92, 232, 265], and unbalance detection can be learned from voltage/current features [234]. Thermal overload protection can be implemented with reduced-order thermal models, which is relevant for a low-power microcontroller [262]. The gap is not "no protection exists"; the gap is an integrated, voltage-aware, low-cost diagnosis layer that distinguishes supply-side disturbances from pump faults instead of collapsing both into one current threshold.

---

## 4. Sensing and signal-processing approaches

### 4.1 Comparative view of sensing modalities

| Modality | Evidence in corpus | Strengths | Weaknesses for small farm pumps |
|---|---|---|---|
| Vibration + ML | [3, 56, 81, 105, 126, 128, 155, 192] | Mature; sensitive to mechanical faults; many benchmark methods | Extra sensor and mounting; cost; farm environment; less direct for dry-run/blockage |
| Pressure/flow/level | [17, 22, 37, 48, 74, 125] | Direct hydraulic evidence; fast dry-run yes/no | Plumbing intrusion; sensor cost/fouling; calibration drift |
| Motor current / ESA / MCSA | [47, 116, 139, 140, 151, 158, 161, 188, 189, 200] | Non-intrusive; cheap Hall/CT sensor; already present in controller; detects electrical and some hydraulic faults | Load and voltage confounding; subtle signatures; spectral methods need longer windows |
| Voltage measurement | [92, 219, 234, 239, 265, 270] | Essential for supply protection; enables normalisation and supply-fault classification | Alone cannot identify hydraulic faults |
| Acoustic / sound | [30] | Non-intrusive; TinyML feasibility shown | 75.99–78.4% validation accuracy on binary normal/abnormal; noise; privacy; MEMS microphone cost |
| Multi-sensor fusion | [2, 33, 61, 74, 279] | Higher reliability; pressure-invariant residual learning demonstrated | Cost/complexity; not "low-cost single sensor" unless carefully justified |

The corpus strongly supports motor current plus voltage as the lowest-cost information-rich combination for this project. Motor-current analysis is described as non-intrusive and economical across reviews [104, 293], and electrical-signature methods can identify cavitation, impeller defects, leakage, and bearing faults on test rigs [140, 151, 158, 200]. Yet the same literature repeatedly notes that current methods struggle with incipient faults in noisy environments [158] and are sensitive to load point [140, 189].

### 4.2 Current-signature methods and their assumptions

Classical MCSA extracts fault-related sidebands or harmonic components from stator current [345]. For pumps, the current spectrum is modulated by hydraulic load fluctuations; cavitation and impeller faults produce changes around the fundamental and in sidebands [47, 54, 188, 189]. Two challenges recur. First, the fault signature strength depends on the operating point; LoPoFIA addresses this by conditioning amplitudes on the hydraulic load point, and ATCSA uses start-up transients to reduce measurement effort [140]. Second, variable-speed drives change supply frequency and slip, so fixed-frequency bins are inappropriate; a review of current signatures in variable-speed conditions [293] and transfer-learning work robust to speed, load, and motor capacity [288] are relevant.

Signal-processing families represented in the corpus include FFT and CWT [285], wavelet thresholding and VMD [61], dual-tree complex wavelet plus VMD [54], Hilbert–Huang transform [146], Park vector modulus [158, 329], and statistical/time-domain indicators [139]. A 2022 paper proposes stator-current indicators reflecting harmonic distortion and noise proportion to assess hydraulic stability and cavitation development [116]. These methods suggest that a small classifier can use a compact feature vector: voltage-compensated residual RMS, current THD or low-frequency noise ratio, spectral foot/sideband energy, and start-up or transient features.

### 4.3 Machine learning and deep learning for pump diagnosis

The corpus contains a large and consistent body of ML work applied to centrifugal-pump fault diagnosis:

- **Classical ML on handcrafted features:** SVM on CWT features of monoblock pumps [192]; MLP-GABP vs SVM with CWT [155]; SVM and ANN on statistical vibration features [130]; SVM on electrical-signature features for five pump conditions [151]; MLP and SVM on historical oil-and-gas pump data [145]; SVM/MLP on current, torque, and power-factor soft-sensor data [80]; ANN on vibration, pressure, and current for blockage severity [74].
- **Deep learning on time–frequency images:** scalogram-based CNN [126], spectrogram-based analysis [81], wavelet-coherence CNN [83], VGG16/ResNet50 hybrids [57], transfer learning on real operational pumps [56], multi-branch wavelet-coherence ensemble [3], supervised contrastive learning [108], dual-scalogram autoencoder+ANN [58], and comparative CNN/KNN/SVM work [139].
- **Representation learning and scarcity-aware methods:** contrastive generalisation for multistage pumps [67], one-class signal world model for label-efficient diagnosis [24], observer-based residual learning with auto-permutation feature importance under variable pressure (3, 3.5, 4 bar; >99% accuracy) [33], and sensor-fusion industrial predictive maintenance [2].

The performance numbers reported in controlled studies are high, typically above 90% and often above 99% on balanced benchmark sets. Two review papers caution that comparisons are difficult because studies use different rigs, fault severities, preprocessing, and split protocols, and that real-world deployment faces data collection, storage, and concept-drift challenges [60, 104]. A practical realisation of this caution appears in a 2024 study that collected data from real operational pumps deployed in different places, rather than only laboratory test rigs [56]. A 2025 dataset paper publishes motor-current and vibration monitoring data for multiple faults in an E-motor-driven centrifugal pump [55], and an industrial system dataset for centrifugal pumps is also available [39]. These are useful for benchmarking but do not provide a voltage-sweep protocol for small farm pumps.

For the Pump Guardian project, the implication is **not** to compete with deep-learning accuracy on laboratory vibration data. The realistic niche is a small, interpretable, voltage-aware model that runs on a microcontroller alongside deterministic protection rules, with calibrated abstention and honest evaluation under voltage/load variation.

### 4.4 Edge AI, TinyML, and embedded diagnosis

The edge-deployment evidence is recent and directly relevant:

- An STM32F407 implementation of a 68–32–16–4 MLP on FFT and time-domain vibration features quantised to INT8 achieved 96.39% ± 1.16% accuracy (macro-F1 0.964 ± 0.012) across 10 training/quantisation runs, with a 2.258 ms INT8 inference time and 271,280 B flash / 43,472 B RAM; a separate live-session benchmark achieved 98.0% of 400 windows, and host-side SVM/decision-tree baselines reached 99.64%/99.13% [357]. This is one of the strongest quantitative anchors for feasibility, but it is a motor-vibration task, not a pump-current task under voltage fluctuation.
- TinyML acoustic fault detection for water pumps on a microcontroller sensor platform achieved 75.99% and 78.4% validation accuracy with CNN/MFCC and Mel preprocessing for normal vs abnormal, with 8-bit quantisation improving efficiency [30]. This confirms feasibility of on-device audio but also shows that binary acoustic accuracy is far from sufficient for nuanced fault naming.
- An edge solution using an efficient CNN for real-time motor fault diagnosis on an edge node [363], an embedded enhanced-CNN system on a Raspberry Pi [366], and a two-tier framework combining off-line AI diagnosis with a label-free self-learning ESP32 edge monitor for protection [279] represent the architectural trend: learned classification plus a lightweight online monitor.
- Additional work includes an STM32+MSP430 dual-core one-class anomaly detector for motor maintenance [352], a low-end STM32+MPU6050 random-forest anomaly detector [360], a real-time embedded ML framework for induction-motor supply-fault diagnosis using stator current [278], an explainable TinyML review [224], a federated TinyML framework [361], and an edge-AI review for predictive maintenance [354]. Some of these are recent and abstract-only; they are cited for architectural context only.

The key gap in edge literature is the **absence of voltage compensation as a first-class feature** and the **absence of a safety supervisor** that treats model outputs as advisory to the deterministic trip function. Most embedded studies report offline-trained classification accuracy and inference time; few report false alarms per day, detection latency under noise, calibration, or behaviour under supply sags/unbalance.

---

## 5. IoT, communication, and alerting for farm pumps

Farm-pump IoT papers in the corpus focus on monitoring, scheduling, and remote control rather than safety-critical fault diagnosis. Examples include a LoRa-based multisensor agriculture monitoring and submersible-pump control platform [134], IoT-based overhead-tank monitoring and automated pump control [14], Arduino-based multi-sensor smart irrigation with pump control [15], a Telegram-based water-pump control system [73], an IoT water-pump monitoring system [97], water-level monitoring and pump control [109], a rice-field pumping management system [221], photovoltaic water-pumping IoT acquisition [223], and solar water-pump IoT monitoring [25]. A 2026 solar-pump monitoring platform with adaptive control is also represented [220]. These systems establish that low-cost connectivity and farmer-facing alerts are practical, but their data flows typically stop at water level or energy monitoring and do not provide fault-class labels with safety interlocks.

The communication patterns seen in the corpus are GSM/SIM900 with an Android app [92], Wi-Fi/cloud dashboards and MQTT-style telemetry, Modbus TCP and MQTT integration for pump-drive algorithms [12], and PROFINET smart relays for current acquisition [139]. Dedicated CAN-bus farm-pump papers were not found in this corpus. That absence is relevant to novelty: using a **CAN link between the motor-side supervisor and an ESP32 alert gateway** is an architectural choice motivated by deterministic, noise-tolerant wired communication inside a pump panel, not an evidence claim that CAN is standard for farm pumps. The proposal must therefore justify CAN on engineering grounds and compare it with RS-485/UART alternatives rather than claim literature consensus.

---

## 6. Datasets, benchmarks, and evaluation practice

### 6.1 What data exist

Most pump fault studies evaluate on in-house test rigs with controlled fault injection. Public or shared resources in this corpus include:

- A motor-current and vibration monitoring dataset for various faults in an E-motor-driven centrifugal pump [55] (metadata only in our corpus; full data availability needs checking).
- Sensor-based monitoring data from an industrial system of centrifugal pumps [39].
- Historical process/equipment sensor data from oil-and-gas centrifugal pumps used for ML fault prediction [145].
- Multi-pressure datasets used for observer-based residual learning (3, 3.5, 4 bar) [33].
- Laboratory test rigs for cavitation and off-design operation with simultaneous vibration and current [61], variable-speed bearing/impeller faults [140], electrical signature faults [151], and blockage/bearing/impeller faults [74].
- A 2026 physics-informed, pressure-invariant pressure/flow diagnosis dataset study [1] (title only).

No dataset in the corpus provides a **voltage-swept healthy baseline plus labelled dry-run, blockage, cavitation, and supply-fault conditions for a small farm pump**. That absence is a genuine data/tool gap and motivates a simulation-first benchmark with transparent synthetic generation and later hardware validation.

### 6.2 Evaluation weaknesses observed

Several patterns recur across the corpus and motivate our evaluation design:

1. **Accuracy on balanced synthetic or laboratory sets.** High accuracy numbers (often 95–100%) are reported without prevalence weighting or per-class recall; under farm conditions, dry run or blockage may be rare events, so false alarms per day and precision at low prevalence matter more [60, 104].
2. **Random window/frame splits.** Time-series windows from the same run can leak into train and test sets, inflating accuracy. The corpus rarely reports group-wise or run-wise splits. The project should split by run/machine/voltage profile and hold out entire operating conditions.
3. **Fault labels that are device-specific.** Models trained on one pump/rig do not transfer automatically; cross-condition generalisation is an active research problem [33, 67, 288].
4. **Inconsistent baselines.** Review papers note that comparisons are difficult because preprocessing and fault sets differ [60, 104]. Our simulation must implement strong classical baselines (fixed current limit, voltage-scaled threshold, rule-only, logistic regression/SVM, MLP/1D-CNN) on identical splits.
5. **Latency and safety not reported.** Tsvetkov reports 14 s dry-run and 85 s cavitation detection [12]; many ML studies report offline accuracy only. Safety requires explicit detection latency distributions, confirmation time, and fail-safe behaviour.
6. **Voltage rarely varied as an experimental factor.** P219 studies the effect on performance, and P239/P270 study motor response, but pump fault-diagnosis ML studies rarely sweep voltage as a nuisance variable. This is the core experimental contribution the simulation can make.

---

## 7. Synthesis: what the field knows and what it does not

### 7.1 Established findings

1. **Voltage magnitude and unbalance change pump operating point and motor current**, degrading efficiency and creating misleading current signatures [219, 226, 227, 239, 270].
2. **Motor current is a viable low-cost, non-intrusive sensing modality** for cavitation, impeller, bearing, and some blockage faults, but its signatures are load-dependent and subtle [47, 54, 116, 140, 151, 158, 188, 189].
3. **Vibration-based ML and deep learning achieve high laboratory accuracy**, but depend on extra sensors and mostly do not address low-cost farm deployment under unstable voltage [56, 60, 81, 83, 104, 126].
4. **Sensor-based dry-run protection is fast and reliable** when flow/level sensors are available (1–2 s or 5 s with retry/lockout) [17, 48], and supply-side protection is mature in low-cost relays/MCUs [92, 232, 265].
5. **Load-referenced protection is feasible**: Tsvetkov's active-power load reference with two-of-three voting achieved 96.4% correct mode identification in 140 bench experiments and detected events over 720 h on a farm, but with slow dry-run/cavitation detection (14 s / 85 s) and no voltage compensation [12].
6. **TinyML/edge inference is feasible on microcontrollers** with millisecond-scale MLP inference and under 300 KB flash for a motor-vibration task [357]; acoustic TinyML for pumps is feasible but currently binary and modest in accuracy [30]; ESP32-based rule/self-learning monitors exist [279].

### 7.2 Gaps that remain

| Gap | Evidence of absence | Why it matters |
|---|---|---|
| **G1. Voltage-compensated healthy-current baseline for pumps** | Tsvetkov uses active-power load reference, not voltage normalisation [12]; Kirar measures voltage for protection, not diagnosis [92]; voltage-effect papers [219, 239] do not build fault classifiers | Fixed current thresholds false-alarm on voltage swings and miss faults during sags |
| **G2. Low-cost current+voltage fault naming with abstention** | Sensor-based dry-run controllers detect no-flow but do not name fault classes [17, 48]; current ML studies are load-blind and mostly laboratory [104, 140] | A farm controller needs to distinguish dry run, jam/blockage, supply fault, cavitation suspicion, and "unknown" |
| **G3. Partial blockage detection from current alone** | Blockage studies rely on pressure/vibration/multi-sensor or flow [22, 37, 74, 125]; Becker et al. show load-point dependence and ambiguity [140]; Buzoli et al. report valve/blockage soft-sensor potential without definitive separation [80] | Blockage may not produce a distinct current magnitude; overclaiming is risky |
| **G4. Fair comparison of fixed-limit vs voltage-compensated diagnosis across voltages** | No study in corpus compares both on the same data across voltage sweeps; reviews note inconsistent baselines [60, 104] | Needed to prove the proposed method actually improves over simple fixed thresholds |
| **G5. Edge-deployed voltage-aware supervision with safety state machine** | Embedded studies focus on ML inference [278, 352, 357, 360, 363, 366]; none combine voltage compensation, rule priority, confirmation, trip/retry/lockout, and CAN alerting | Prevents AI from being the sole safety decision-maker |
| **G6. Open simulation benchmark with voltage sweeps and run-wise splits** | Existing datasets are test-rig or industrial, not voltage-swept farm-pump fault scenarios [39, 55, 56]; no public simulator protocol found | Enables reproducible comparison before hardware |

### 7.3 Positioning against the closest studies

| Study | Sensing | Voltage handling | Fault classes | Edge/comm | Key limitation relative to proposal |
|---|---|---|---|---|---|
| Tsvetkov 2026 [12] | Active power | None reported (load reference only) | Normal, clogging, dry run, cavitation | Bench + farm; Modbus TCP/MQTT | No voltage compensation; 14 s/85 s detection; 60-min reference formation |
| Kirar 2023 [92] | Voltage + motor current | Direct voltage thresholds/protection | Thermal overload, single phasing, under/over-voltage, imbalance, reverse rotation | ATmega328P + GSM + Android | No dedicated dry-run/cavitation/blockage diagnosis; no voltage-normalised current model |
| Sai Ranjani 2025 [48] | Current + flow + RTC | Not reported | Dry run, overcurrent | ATmega328P + relay | Requires flow sensor; no fault naming beyond dry-run/overload |
| Rathod 2026 [17] | Tank level + flow | None | Dry run | MCU + relay/LCD | Requires level & flow sensors; retry/lockout logic is strong safety precedent |
| Han 2024 [61] | Vibration + stator current | Not the focus | Off-design, cavitation | Lab analysis | Needs accelerometer and 3 Hall sensors; no farm/MCU |
| Buzoli 2024 [80] | Current, torque, power factor | Not reported | Valve issues/blockages | Soft sensor via managed switch | Abstract reports potential, not clear separation of blockage vs valve |
| Dias 2025 [36]; Dias 2021 [139] | Motor current | Not reported | Cavitation/edge diagnosis | Edge/PROFINET | P036 abstract missing; P139 88.7% cavitation accuracy on rig |
| Flores 2026 [30] | Acoustic | None | Normal vs abnormal | MCU TinyML | 75.99–78.4% binary accuracy; no fault naming/voltage |
| Huang & Wang 2026 [357] | Vibration | None | 4 motor classes | STM32F407 INT8 MLP | Motor, not pump; no hydraulic faults or voltage compensation |
| **This project** | Voltage + motor current (target) | Healthy current baseline vs voltage, compensated residual | Dry run, jam/blockage, supply fault, cavitation suspicion, unknown | Supervisor MCU + CAN + ESP32 | Simulation-only; no hardware or water tests yet |

---

## 8. Limitations of this review

1. **Abstract-level evidence.** Screening and synthesis used titles, abstracts, and available metadata. Full texts were not retrieved; reported accuracies and test conditions are as stated by authors in abstracts. Some high-value papers (including directly user-cited references) lack abstracts in OpenAlex/Crossref/Semantic Scholar and are discussed only at title/metadata level or flagged as unverified.
2. **Search coverage.** OpenAlex harvesting was partly budget-limited (60 successful queries, one failed, 31 not run due to API quota). Dedicated searches for blockage and pump voltage protection returned no records, and the dry-run search returned four, so absence claims on these topics are weakly supported. Crossref/Semantic Scholar manual enrichment filled key gaps but was not a full systematic search. The corpus is therefore a structured purposive sample, not a PRISMA-complete census.
3. **Venue filtering and noise.** Automatic whitelisting excluded non-indexed venues and some relevant journals; manual overrides added key papers. Some adjacent application papers remain in the corpus; they are not treated as farm-pump evidence.
4. **Unverified user-cited reference.** "Nguyen et al. 2026" (STM32 pump monitor that allegedly missed partial blockage) could not be identified in OpenAlex/Crossref searches. It is excluded from factual claims and logged as unresolved in `08_citation_verification_notes.md`.
5. **No meta-analysis.** Heterogeneous rigs, fault definitions, and metrics make pooling inappropriate; the review is narrative and evidence-mapped.

---

## 9. Conclusion

The literature supports the project's core intuition — motor current plus voltage is the right low-cost sensing pair for small farm pumps — while sharpening the problem. Existing work is strong on (i) vibration-based ML diagnosis, (ii) current-signature cavitation/impeller analysis, (iii) supply-voltage protection relays, and (iv) IoT monitoring. It is weak at the intersection: a low-cost, voltage-compensated, load-aware, edge-deployed diagnosis and protection system that names plausible faults, abstains when evidence is insufficient, and keeps deterministic safety authority.

The gap is therefore best framed as a **simulation-first missing benchmark and method**, not as a claim that no prior work exists. The next document (`04_gap_analysis.md`) converts this synthesis into falsifiable gap statements and success criteria; `05_solution_proposal.md` and `06_simulation_plan.md` define the system and the experiments that can support or refute it.

---

## References (cited in this document)

[1] Wenxuan Zhou, Ennan Gao, Yang Ming, Feiyun Xu, Wanjun Wang. "Pressure-invariant fault diagnosis of centrifugal pumps from outlet flow measurements: A physics-informed spectrum with adversarial alignment." *Flow Measurement and Instrumentation*, 2027. https://doi.org/10.1016/j.flowmeasinst.2026.103751 (corpus P001)

[2] M Kathiravan. "An Industrial-Scale Predictive Maintenance Framework for Centrifugal Pumps Using Hybrid Ensemble Learning." *International Conference on Computing, Electronics & Communications Engineering (iCCECE)*, 2026. https://doi.org/10.1109/iccece69715.2026.11492789 (corpus P002)

[3] Faisal Saleem, Muhammad Umar, Jong-Myon Kim. "Wavelet coherence-aware multi-branch deep ensemble for fault identification in centrifugal pumps." *Scientific Reports*, 2026. https://doi.org/10.1038/s41598-026-62260-5 (corpus P003)

[12] A. N. Tsvetkov. "Adaptive control algorithms for electric drives of irrigation pumping units in the context of agricultural digitalization: bench studies and on-farm verification." *Agrarian science*, 2026. https://doi.org/10.32634/0869-8155-2026-409-08-175-180 (corpus P012)

[14] Vedant Gosavi, Asmita Jadhav, Girish Koli, Varsha Degaonkar, Sandeep R Nalage. "AquaMonitor: IoT-Based Overhead Water Tank Monitoring and Automated Pump Control System." *International Conference on Information, Implementation, and Innovation in Technology (I2ITCON)*, 2026. https://doi.org/10.1109/i2itcon69735.2026.11747872 (corpus P014)

[15] Praneethrag Kodamanchili Joshi, Chandoosh Grandhi Veera Naga Venkata, Sudheer Kumar, Ankur Pandey. "Arduino-Based Low-Cost Smart Irrigation System with Multi-Sensor Monitoring and Intelligent Pump Control." *International Conference on Emerging VLSI and Semiconductor Technology for AI and Computing Applications (EVST)*, 2026. https://doi.org/10.1109/evst69093.2026.11660502 (corpus P015)

[17] Dhiraj Rathod, Sumit Rajput, Mohit Pawar, Pravin Pawar, Rajesh Pashikanti. "Design and Implementation of a Smart Water Pump Control System with Dry-Run Protection." *IEEE Technology & Engineering Management Conference - Asia Pacific (TEMSCON-ASPAC)*, 2026. https://doi.org/10.1109/temscon-aspac69489.2026.11832938 (corpus P017)

[22] Harshavardhan N, Karthik Radha, Ranjeeth R K, Ajil Raj M G, Jaya Suriya K. "Ml-Assisted Irrigation Advisory System and Flow- Based Dry Run Protection in Agricultural Pumps." *2026 International Conference on Computing, Intelligence, and Applications (CIACON)*, 2026. https://doi.org/10.1109/ciacon70148.2026.11688485 (corpus P022)

[24] Diego Cabrera, René-Vinicio Sánchez, Mariela Cerrada, Edwuin Carrasquero. "One-Class Signal World Model for Label-Efficient Fault Diagnosis in a Multistage Centrifugal Pump." *Technologies*, 2026. https://doi.org/10.3390/technologies14120844 (corpus P024)

[25] Muzaidi Othman, M.F.I Hakimie M. Ruzaimi, Ahmad Shukri Fazil Rahman, Chin-Leong Wooi, Nur Najihah Abu Bakar, Nor Baizura Ahamad. "Real-Time IoT Monitoring of a Solar-Powered Water Pump System for Agricultural Irrigation." *International Conference on Electrical, Robotics and Intelligent Systems (ELECRIS)*, 2026. https://doi.org/10.1109/elecris70177.2026.11721857 (corpus P025)

[30] Thommas K. S. Flores, Thiago C. Jesus, João Carlos N. Bittencourt, Ivanovitch Silva, Daniel G. Costa. "TinyML Fault Detection in Water Pump Systems: Leveraging Acoustic Analysis on the Edge." *IEEE International Workshop on Metrology for Industry 4.0 & IoT (MetroInd4.0&IoT)*, 2026. https://doi.org/10.1109/metroind4.0iot69397.2026.11653144 (corpus P030)

[33] Saif Ullah, Muhammad Farooq Siddique, Jong-Myon Kim. "Multi-sensor observer-based residual learning with Auto-Permutation Feature Importance for fault diagnosis of multistage centrifugal pumps under variable pressures." *Scientific Reports*, 2025. https://doi.org/10.1038/s41598-025-32726-z (corpus P033)

[34] Deepak Kumar, Nagendra Singh Ranawat, Pavan Kumar Kankar, Ankur Miglani. "InceptionV3 based blockage fault diagnosis of centrifugal pump." *Advanced Engineering Informatics*, 2025. https://doi.org/10.1016/j.aei.2025.103181 (corpus P034)

[36] Andre Luis Dias, Marcio Rafael Buzoli, Vinicius Rodrigues da Silva, Jean Carlos Rodrigues da Silva, Afonso Celso Turcato, Guilherme Serpa Sestito. "Edge-based intelligent fault diagnosis for centrifugal pumps in microbreweries." *Flow Measurement and Instrumentation*, 2025. https://doi.org/10.1016/j.flowmeasinst.2024.102730 (corpus P036)

[37] Nagendra Singh Ranawat, Ankur Miglani, Pavan Kumar Kankar. "Blockage detection in centrifugal pump using semi-supervised machine learning based on SVM and LSTM." *Measurement Science and Technology*, 2025. https://doi.org/10.1088/1361-6501/adbb08 (corpus P037)

[39] Angelo Martone, Alessia D’Ambrosio, Michele Ferrucci, Assuntina Cembalo, Gianpaolo Romano, Gaetano Zazzaro. "Sensor-Based Monitoring Data from an Industrial System of Centrifugal Pumps." *Data*, 2025. https://doi.org/10.3390/data10060091 (corpus P039)

[44] David Cruz-Rangel, Naroa Perurena-Landache, Naiara De-la-Fuente-Azpeitia, Carlos Ocampo-Martinez, Javier Diaz-Rozo. "Online Current Signature Analysis Approach for Cavitation Assessment in Hydraulic Pumps." *IFAC-PapersOnLine*, 2025. https://doi.org/10.1016/j.ifacol.2025.08.111 (corpus P044)

[47] Yasuhiro Kamino, Makoto Kanemaru, Ryotaro Shinozuka, Tomoyuki Iwawaki, Ken Hirakida, Koji Irikiin, Toshihiko Miyauchi. "Cavitation Detection Method for Pumps Based on Motor Current Signature Analysis." *Electrical Engineering in Japan*, 2025. https://doi.org/10.1002/eej.23508 (corpus P047)

[48] K Sai Ranjani, Sarvesan Lathika, T. Jaya, Srigitha. S. Nath. "Design and Execution of an ATmega328P-Based Agricultural Motor Controller with Dry-Run and Overcurrent Protection." *2025 10th International Conference on Smart Structures and Systems (ICSSS)*, 2025. https://doi.org/10.1109/icsss66939.2025.11346287 (corpus P048)

[54] Weitao Zeng, Peijian Zhou, Yanzhao Wu, Denghao Wu, Maosen Xu. "Multicavitation States Diagnosis of the Vortex Pump Using a Combined DT-CWT-VMD and BO-LW-KNN Based on Motor Current Signals." *IEEE Sensors Journal*, 2024. https://doi.org/10.1109/jsen.2024.3446170 (corpus P054)

[55] S. Bruinsma, R.D. Geertsma, R. Loendersloot, T. Tinga. "Motor current and vibration monitoring dataset for various faults in an E-motor-driven centrifugal pump." *Data in Brief*, 2024. https://doi.org/10.1016/j.dib.2023.109987 (corpus P055)

[56] Cem Ekin Sunal, Vladan Velisavljevic, Vladimir Dyo, Barry Newton, Jake Newton. "Centrifugal Pump Fault Detection with Convolutional Neural Network Transfer Learning." *Sensors*, 2024. https://doi.org/10.3390/s24082442 (corpus P056)

[57] Wasim Zaman, Muhammad Farooq Siddique, Saif Ullah, Faisal Saleem, Jong-Myon Kim. "Hybrid Deep Learning Model for Fault Diagnosis in Centrifugal Pumps: A Comparative Study of VGG16, ResNet50, and Wavelet Coherence Analysis." *Machines*, 2024. https://doi.org/10.3390/machines12120905 (corpus P057)

[58] Wasim Zaman, Zahoor Ahmad, Jong-Myon Kim. "Fault Diagnosis in Centrifugal Pumps: A Dual-Scalogram Approach with Convolution Autoencoder and Artificial Neural Network." *Sensors*, 2024. https://doi.org/10.3390/s24030851 (corpus P058)

[59] Hui Sun, Qingqi Lan, Qiaorui Si, Ning Chen, Shouqi Yuan. "Cavitation detection via motor current signal analysis for a centrifugal pump in the pumped storage pump station." *Journal of Energy Storage*, 2024. https://doi.org/10.1016/j.est.2024.110417 (corpus P059)

[60] Salman Khalid, Soo-Ho Jo, Syed Yaseen Shah, Joon Ha Jung, Heung Soo Kim. "Artificial Intelligence-Driven Prognostics and Health Management for Centrifugal Pumps: A Comprehensive Review." *Actuators*, 2024. https://doi.org/10.3390/act13120514 (corpus P060)

[61] Yuejiang Han, Jiamin Zou, Alexandre Presas, Yin Luo, Jianping Yuan. "Off-Design Operation and Cavitation Detection in Centrifugal Pumps Using Vibration and Motor Stator Current Analyses." *Sensors*, 2024. https://doi.org/10.3390/s24113410 (corpus P061)

[67] Jiapeng Wu, Diego Cabrera, Mariela Cerrada, René-Vinicio Sánchez, Fernando Sancho, Edgar Estupinan. "Fault Diagnosis Generalization Improvement Through Contrastive Learning for a Multistage Centrifugal Pump." *IEEE Transactions on Reliability*, 2024. https://doi.org/10.1109/tr.2024.3381014 (corpus P067)

[73] Laily Muntasiroh, Achmad Solichan, Muhammad Ikhwanuddin. "Design and Build a Water Pump Control System Using a Monitoring System Based on Telegram Communication." *Jambura Journal of Electrical and Electronics Engineering*, 2024. https://doi.org/10.37905/jjeee.v6i2.24604 (corpus P073)

[74] Shivam Gautam, Rajiv Tiwari, D J Bordoloi. "Diagnosis of different degree of blockage levels in the Centrifugal Pump Employing Vibration, Pressure and Current Data through Artificial Neural Network." *Journal of Dynamics, Monitoring and Diagnostics*, 2024. https://doi.org/10.37965/jdmd.2024.573 (corpus P074)

[80] Marcio Rafael Buzoli, Matheus Luis Despirito, Fabio Romano Lofrano Dotto, Pedro de Oliveira Conceição Junior, Andre Luis Dias. "Intelligent Fault Diagnosis of Centrifugal Pump Valves in Microbreweries." *International Electronic Conference on Sensors and Applications (ECSA)*, 2024. https://doi.org/10.3390/ecsa-11-20360 (corpus P080)

[81] Prasshanth Chennai Viswanathan, Sridharan Naveen Venkatesh, Seshathiri Dhanasekaran, Tapan Kumar Mahanta, Vaithiyanathan Sugumaran, Natrayan Lakshmaiya, Prabhu Paramasivam, Sakthivel Nanjagoundenpalayam Ramasamy. "Deep Learning for Enhanced Fault Diagnosis of Monoblock Centrifugal Pumps: Spectrogram-Based Analysis." *Machines*, 2023. https://doi.org/10.3390/machines11090874 (corpus P081)

[83] Niamat Ullah, Zahoor Ahmad, Muhammad Farooq Siddique, Kichang Im, Dong-Koo Shon, Tae-Hyun Yoon, Dae-Seung Yoo, Jong-Myon Kim. "An Intelligent Framework for Fault Diagnosis of Centrifugal Pump Leveraging Wavelet Coherence Analysis and Deep Learning." *Sensors*, 2023. https://doi.org/10.3390/s23218850 (corpus P083)

[92] M. K. Kirar. "IoT Based Remote Monitoring, Control, and Protection of Irrigation Water Pumping System." *Journal of operation and automation in power engineering*, 2023. https://doi.org/10.22098/joape.2023.9265.1647 (corpus P092)

[93] Nagendra Singh Ranawat, Ankur Miglani, Pavan Kumar Kankar. "Blockage Detection in Centrifugal Pump Using Butterfly Optimization-Based Feature Selection." *MAPAN*, 2023. https://doi.org/10.1007/s12647-022-00616-8 (corpus P093)

[97] Shivam Amoli, Minakshi Memoria, Kapil Joshi, Abhishek Kumar Pathak, Harishchander Anandaram, Aditya Verma. "Internet of Things Enabled System for Water Pump Monitoring." *International Conference on Smart Electronics and Communication (ICOSEC)*, 2023. https://doi.org/10.1109/icosec58147.2023.10276339 (corpus P097)

[104] Cem Ekin Sunal, Vladimir Dyo, Vladan Velisavljevic. "Review of Machine Learning Based Fault Detection for Centrifugal Pump Induction Motors." *IEEE Access*, 2022. https://doi.org/10.1109/access.2022.3187718 (corpus P104)

[105] Lei Chen, Lijun Wei, Yu Wang, Junshuo Wang, Wenlong Li. "Monitoring and Predictive Maintenance of Centrifugal Pumps Based on Smart Sensors." *Sensors*, 2022. https://doi.org/10.3390/s22062106 (corpus P105)

[108] Sajjad Ahmad, Zahoor Ahmad, Jong-Myon Kim. "A Centrifugal Pump Fault Diagnosis Framework Based on Supervised Contrastive Learning." *Sensors*, 2022. https://doi.org/10.3390/s22176448 (corpus P108)

[109] Siddhartha Choubey, P. William, A. B. Pawar, M. A. Jawale, Khushi Gupta, Vivek Parganiha. "Intelligent Water Level Monitoring and Water Pump Controlling System using IOT." *International Conference on Electronics and Sustainable Communication Systems (ICESC)*, 2022. https://doi.org/10.1109/icesc54411.2022.9885358 (corpus P109)

[110] Nabanita Dutta, Palanisamy Kaliannan, Shanmugam Paramasivam. "A comprehensive review on fault detection and analysis in the pumping system." *International Journal of Ambient Energy*, 2022. https://doi.org/10.1080/01430750.2022.2056917 (corpus P110)

[116] Yuejiang Han, Jianping Yuan, Yin Luo, Jiamin Zou. "Operation diagnosis for centrifugal pumps using stator current-based indicators." *Proceedings of the Institution of Mechanical Engineers, Part C: Journal of Mechanical Engineering Science*, 2022. https://doi.org/10.1177/09544062221126637 (corpus P116)

[125] Rajiv Tiwari, D.J. Bordoloi, Aakash Dewangan. "Blockage and cavitation detection in centrifugal pumps from dynamic pressure signal using deep learning algorithm." *Measurement*, 2021. https://doi.org/10.1016/j.measurement.2020.108676 (corpus P125)

[126] Md Junayed Hasan, Akhand Rai, Zahoor Ahmad, Jong-Myon Kim. "A Fault Diagnosis Framework for Centrifugal Pumps by Scalogram-Based Imaging and Deep Learning." *IEEE Access*, 2021. https://doi.org/10.1109/access.2021.3072854 (corpus P126)

[128] Zahoor Ahmad, Tuan-Khai Nguyen, Sajjad Ahmad, Cong Dai Nguyen, Jong-Myon Kim. "Multistage Centrifugal Pump Fault Diagnosis Using Informative Ratio Principal Component Analysis." *Sensors*, 2021. https://doi.org/10.3390/s22010179 (corpus P128)

[130] Nagendra Singh Ranawat, Pavan Kumar Kankar, Ankur Miglani. "Fault Diagnosis in Centrifugal Pump using Support Vector Machine and Artificial Neural Network." *Journal of Engineering Research*, 2021. https://doi.org/10.36909/jer.emsme.13881 (corpus P130)

[134] Yaw-Wen Kuo, Wei-Ling Wen, Xue-Fen Hu, Ying-Ting Shen, Shen-Yun Miao. "A LoRa-Based Multisensor IoT Platform for Agriculture Monitoring and Submersible Pump Control in a Water Bamboo Field." *Processes*, 2021. https://doi.org/10.3390/pr9050813 (corpus P134)

[139] Andre Luis Dias, Jonathan Tobias da Silva, Afonso Celso Turcato, Guilherme Serpa Sestito. "An intelligent fault diagnosis for centrifugal pumps based on electric current information available in industrial communication networks." *IEEE International Conference on Industry Applications*, 2021. https://doi.org/10.1109/induscon51756.2021.9529678 (corpus P139)

[140] Vincent Becker, Thilo Schwamm, Sven Urschel, Jose Alfonso Antonino-Daviu. "Two Current-Based Methods for the Detection of Bearing and Impeller Faults in Variable Speed Pumps." *Energies*, 2021. https://doi.org/10.3390/en14154514 (corpus P140)

[145] Pier Francesco Orrù, Andrea Zoccheddu, Lorenzo Sassu, Carmine Mattia, Riccardo Cozza, Simone Arena. "Machine Learning Approach Using MLP and SVM Algorithms for the Fault Prediction of a Centrifugal Pump in the Oil and Gas Industry." *Sustainability*, 2020. https://doi.org/10.3390/su12114776 (corpus P145)

[146] Hui Sun, Qiaorui Si, Ning Chen, Shouqi Yuan. "HHT-based feature extraction of pump operation instability under cavitation conditions through motor current signal analysis." *Mechanical Systems and Signal Processing*, 2020. https://doi.org/10.1016/j.ymssp.2019.106613 (corpus P146)

[151] Zahra Araste, Ali Sadighi, Mohammad Jami Moghaddam. "Support Vector Machine-Based Fault Diagnosis of a Centrifugal Pump Using Electrical Signature Analysis." *Iranian Conference on Signal Processing and Intelligent Systems (ICSPIS)*, 2020. https://doi.org/10.1109/icspis51611.2020.9349554 (corpus P151)

[155] Maamar Ali Saud ALTobi, Geraint Bevan, Peter Wallace, David Harrison, K.P. Ramachandran. "Fault diagnosis of a centrifugal pump using MLP-GABP and SVM with CWT." *Engineering Science and Technology, an International Journal*, 2019. https://doi.org/10.1016/j.jestch.2019.01.005 (corpus P155)

[158] Muhammad Irfan, Alwadie A, Adam Glowacz. "Design of a Novel Electric Diagnostic Technique for Fault Analysis of Centrifugal Pumps." *Applied Sciences*, 2019. https://doi.org/10.3390/app9235093 (corpus P158)

[160] Ranganatha Chakravarthy H.S., Sai Charan Bharadwaj, Umashankar S., Sanjeevikumar Padmanaban, Nabanita Dutta, Jens Bo Holm-Nielsen. "Electrical Fault Detection Using Machine Learning Algorithm For Centrifugal Water Pumps." *IEEE International Conference on Environment and Electrical Engineering and IEEE Industrial and Commercial Power Systems Europe (EEEIC / I&CPS Europe)*, 2019. https://doi.org/10.1109/eeeic.2019.8783841 (corpus P160)

[161] Samir Alabied, Alsadak Daraz, Khalid Rabeyee, Ibrahim Alqatawneh, Fengshou Gu, Andrew D. Ball. "Motor Current Signal Analysis Based on Machine Learning for Centrifugal Pump Fault Diagnosis." *2019 25th International Conference on Automation and Computing (ICAC)*, 2019. https://doi.org/10.23919/iconac.2019.8895057 (corpus P161)

[178] M V Kipervasser, A V Gerasimuk, V P Simakov. "Development of the pump protection system against cavitation on the basis of the stator current signature analysis of drive electric motor." *IOP Conference Series: Materials Science and Engineering*, 2018. https://doi.org/10.1088/1757-899x/354/1/012018 (corpus P178)

[188] Yin Luo, Xiong Zhixiang, Hui Sun, Shouqi Yuan, Jianping Yuan. "Research on the induction motor current signature for centrifugal pump at cavitation condition." *Advances in Mechanical Engineering*, 2015. https://doi.org/10.1177/1687814015617134 (corpus P188)

[189] Yin Luo, Shouqi Yuan, Jianping Yuan, Hui Sun. "Induction motor current signature for centrifugal pump load." *Proceedings of the Institution of Mechanical Engineers, Part C: Journal of Mechanical Engineering Science*, 2015. https://doi.org/10.1177/0954406215585596 (corpus P189)

[192] V. Muralidharan, V. Sugumaran, V. Indira. "Fault diagnosis of monoblock centrifugal pump using SVM." *Engineering Science and Technology, an International Journal*, 2014. https://doi.org/10.1016/j.jestch.2014.04.005 (corpus P192)

[200] Augusto Hernandez-Solis, Fredrik Carlsson. "Diagnosis of Submersible Centrifugal Pumps: A Motor Current and Power Signature Approaches." *EPE Journal*, 2010. https://doi.org/10.1080/09398368.2010.11463749 (corpus P200)

[204] Parasuram P. Harihara, Alexander G. Parlos. "Sensorless Detection of Cavitation in Centrifugal Pumps." *ASME International Mechanical Engineering Congress and Exposition (IMECE)*, 2006. https://doi.org/10.1115/imece2006-14655 (corpus P204)

[212] Cebrail Turkeri, Oleh Kiselychnyk, Serdar Ekinci, Davut Izci, Mohit Bajaj, Oleksandr Rubanenko. "Reduced-order linearized dynamic model for induction motor-driven centrifugal fan-pump system." *Scientific Reports*, 2025. https://doi.org/10.1038/s41598-025-27662-x (corpus P212)

[213] Ali Bouagga, Mohammed Mazen Alhato, Soufiene Bouallègue. "Modeling, Sizing and Simulation of a Water Pumping System Based on an Induction Motor and a Centrifugal Pump." *IEEE International Conference on Signal, Control and Communication (SCC)*, 2025. https://doi.org/10.1109/scc66964.2025.11424785 (corpus P213)

[215] Levon Gevorkov, José Luis Domínguez-García. "Modeling the Power Characteristics for Centrifugal Pump System: A Simulation Approach." *IEEE Conference on Industrial Electronics and Applications (ICIEA)*, 2024. https://doi.org/10.1109/iciea61579.2024.10664935 (corpus P215)

[216] Levon Gevorkov, Vaclav Smidl, Martin Sirovy, Anton Rassolkin, Ants Kallaste, Toomas Vaimann. "Model for Torque Estimation of Pump System with Horizontal Pipe Network." *International Workshop on Electric Drives: Improvement in Efficiency of Electric Drives (IWED)*, 2019. https://doi.org/10.1109/iwed.2019.8664304 (corpus P216)

[219] P. Giridhar Kini, Ramesh C. Bansal, R. S. Aithal. "Performance Analysis of Centrifugal Pumps Subjected to Voltage Variation and Unbalance." *IEEE Transactions on Industrial Electronics*, 2008. https://doi.org/10.1109/tie.2007.911947 (corpus P219)

[220] R. Brindha, V.S.Saranya, B N V Narasimha Raju, A. Muthukrishnan, Repudi Pitchiah, V.Kalaivani. "Optimised IoT-Enabled Solar Water Pumping System with Real-Time Adaptive Control toward Next-Generation Smart Irrigation." *International Conference on Intelligent Cyber Physical Systems and Internet of Things (ICoICI)*, 2026. https://doi.org/10.1109/icoici69824.2026.11724213 (corpus P220)

[221] Chirapong Yanuchit, Kattakamon Pislae-Ngam, Boonyarit Kumkhet, Nisit Pukrongta, Pubet Sangmahamad, Virote Pirajnanchai. "Development of an IoT-Based Water Pumping Management System for Rice Fields." *International Electrical Engineering Congress (iEECON)*, 2025. https://doi.org/10.1109/ieecon64081.2025.10987875 (corpus P221)

[223] I. Dupont, R. Pereira, S. Juca, P. Carvalho. "Internet of Things Data Acquisition System Applied to Photovoltaic Water Pumping." *IEEE Latin America Transactions*, 2018. https://doi.org/10.1109/tla.2018.8795134 (corpus P223)

[224] Ahmed Subhi Abdalkafor, Mohammed E. Seno, Alaa Abdalqahar Jihad. "Developing Explainable TinyML Models for Early Fault Detection in Industrial Machinery." *Computers*, 2026. https://doi.org/10.3390/computers15120879 (corpus P224)

[226] V. Kryvonosov, S. Prokopenko. "Mathematical model of an induction motor for functional diagnostics under supply network voltage unbalance." *Energy and automation*, 2026. https://doi.org/10.31548/energiya4(86).2026.079 (corpus P226)

[227] Marina Konuhova. "Modeling of Induction Motor Response to Voltage Sags with Re-Acceleration Analysis." *Energies*, 2025. https://doi.org/10.3390/en18215682 (corpus P227)

[232] Ahmed Dawood, Mohamed A. Ismeil, Hany S. Hussein, B. M. Hasaneen, A. M. Abdel-Aziz. "An Efficient Protection Scheme Against Single-Phasing Fault for Three-Phase Induction Motor." *IEEE Access*, 2024. https://doi.org/10.1109/access.2024.3351106 (corpus P232)

[234] Khaled Laadjal, Acácio M. R. Amaral, Mohamed Sahraoui, Antonio J. Marques Cardoso. "Machine Learning Based Method for Impedance Estimation and Unbalance Supply Voltage Detection in Induction Motors." *Sensors*, 2023. https://doi.org/10.3390/s23187989 (corpus P234)

[239] Jonathan Munoz Tabora, Maria Emilia De Lima Tostes, Edson Ortiz De Matos, Ubiratan Holanda Bezerra, Thiago Mota Soares, Bruno Santana De Albuquerque. "Assessing Voltage Unbalance Conditions in IE2, IE3 and IE4 Classes Induction Motors." *IEEE Access*, 2020. https://doi.org/10.1109/access.2020.3029794 (corpus P239)

[262] Zhi Gao, Roy S. Colby, Thomas G. Habetler, Ronald G. Harley. "A Model Reduction Perspective on Thermal Models for Induction Machine Overload Relays." *IEEE Transactions on Industrial Electronics*, 2008. https://doi.org/10.1109/tie.2008.926772 (corpus P262)

[265] M. Sudha, P. Anbalagan. "A Novel Protecting Method for Induction Motor Against Faults Due to Voltage Unbalance and Single Phasing." *Annual Conference of the IEEE Industrial Electronics Society (IECON)*, 2007. https://doi.org/10.1109/iecon.2007.4460176 (corpus P265)

[270] J.C. Gomez, M.M. Morcos, C.A. Reineri, G.N. Campetelli. "Behavior of induction motor due to voltage sags and short interruptions." *IEEE Transactions on Power Delivery*, 2002. https://doi.org/10.1109/61.997914 (corpus P270)

[278] Sara Sghiouri, Hamza Sabir, Mohamed Bezza, Soukayna Tantani. "Real-Time Fault Diagnosis of Induction Motors Based on Stator Current Analysis and Embedded Machine Learning on a Cost-Effective Testing Platform." *International Conference on Circuit, Systems and Communication (ICCSC)*, 2026. https://doi.org/10.1109/iccsc71566.2026.11650243 (corpus P278)

[279] Ashish Gurusiddha Kamble, Swapnil Gadgune. "Vibration–Current Signature Fusion with a Self-Learning Edge Monitor for AI-Enabled Fault Detection in Industrial Induction Motors." *International Journal of Electronics and Communication Engineering*, 2026. https://doi.org/10.14445/23488549/ijece-v13i12p112 (corpus P279)

[285] Sanad Jaafar, Ali Ashoor, Zakareya Hasan. "Motor Current Signature Analysis for Fault Detection in Induction Motors Using Fft and Cwt." *Advances in Science and Engineering Technology International Conferences (ASET)*, 2025. https://doi.org/10.1109/aset66891.2025.11427979 (corpus P285)

[288] Wonho Jung, Junho Kim, Chanseung Yang, Jaewan Kim, Yong-Hwa Park. "Transfer Learning Based Motor Fault Diagnosis Using Motor Current Signals Robust to Speed, Load, and Capacity Variations." *Annual Conference of the IEEE Industrial Electronics Society (IECON)*, 2025. https://doi.org/10.1109/iecon58223.2025.11221525 (corpus P288)

[293] Gang Niu, Xun Dong, Yuejian Chen. "Motor Fault Diagnostics Based on Current Signatures: A Review." *IEEE Transactions on Instrumentation and Measurement*, 2023. https://doi.org/10.1109/tim.2023.3285999 (corpus P293)

[295] Yuriy Zhukovskiy, Aleksandra Buldysko, Ilia Revin. "Induction Motor Bearing Fault Diagnosis Based on Singular Value Decomposition of the Stator Current." *Energies*, 2023. https://doi.org/10.3390/en16083303 (corpus P295)

[309] Duy Tang Hoang, Hee Jun Kang. "A Motor Current Signal-Based Bearing Fault Diagnosis Using Deep Learning and Information Fusion." *IEEE Transactions on Instrumentation and Measurement*, 2019. https://doi.org/10.1109/tim.2019.2933119 (corpus P309)

[310] Russell Sabir, Daniele Rosato, Sven Hartmann, Clemens Guehmann. "LSTM Based Bearing Fault Diagnosis of Electrical Machines using Motor Current Signal." *International Conference on Machine Learning and Applications*, 2019. https://doi.org/10.1109/icmla.2019.00113 (corpus P310)

[311] Oscar Duque-Perez, Carlos Del Pozo-Gallego, Daniel Morinigo-Sotelo, Wagner Fontes Godoy. "Condition Monitoring of Bearing Faults Using the Stator Current and Shrinkage Methods." *Energies*, 2019. https://doi.org/10.3390/en12173392 (corpus P311)

[319] Sukhjeet Singh, Navin Kumar. "Detection of Bearing Faults in Mechanical Systems Using Stator Current Monitoring." *IEEE Transactions on Industrial Informatics*, 2016. https://doi.org/10.1109/tii.2016.2641470 (corpus P319)

[329] Santanu Das, P. Purkait, S. Chakravorti. "Separating induction Motor Current Signature for stator winding faults from that due to supply voltage unbalances." *International Conference on Power and Energy in NERIST (ICPEN)*, 2012. https://doi.org/10.1109/icpen.2012.6492315 (corpus P329)

[335] Martin Blodt, JÉrÉmi Regnier, Jean Faucher. "Distinguishing Load Torque Oscillations and Eccentricity Faults in Induction Motors Using Stator Current Wigner Distributions." *IEEE Transactions on Industry Applications*, 2009. https://doi.org/10.1109/tia.2009.2031888 (corpus P335)

[345] William T. Thomson, Mark Fenger. "Current Signature Analysis to Detect Induction Motor Faults." *IEEE Industry Applications Magazine*, 2001. https://doi.org/10.1109/2943.930988 (corpus P345)

[352] Kai-Po Chan, Owen Haney, Chang-Hsing Lee, Yue-Qi Wu, Wei-Chen Yeh, Yen-Jen Chen. "An Edge AI-Based Anomaly Detection System for Predictive Motor Maintenance." *International Joint Conference on Computer Science and Software Engineering*, 2026. https://doi.org/10.1109/jcsse68839.2026.11596737 (corpus P352)

[354] Shamal G Dighe, A. S. Ajith. "Edge AI for Predictive Maintenance and Real-Time Fault Diagnosis in Industrial Motors: A Review." *International Conference on Smart Electronics and Communication (ICOSEC)*, 2026. https://doi.org/10.1109/icosec70158.2026.11735933 (corpus P354)

[357] Yahui Huang, Wei Wang. "Lightweight Edge AI for Real‐Time Fault Diagnosis of Industrial Motors Using STM32 and TinyML." *Engineering Reports*, 2026. https://doi.org/10.1002/eng2.71221 (corpus P357)

[360] Mohamed Yanis Hiou, Hamza Akroum. "Real-Time Low-End Embedded AI-Based Motor Anomaly Detection for Industrial Applications." *International Conference on Electrical Sciences and Technologies in Maghreb*, 2026. https://doi.org/10.1109/cistem68888.2026.11807831 (corpus P360)

[361] Gudimella Sai Ram, Hymavathi Kunduru, Polishetti Raghu, Padigala Ruth, Klsdt Keerthi Vardhan. "TinyCommFL: Efficient Federated TinyML for Real-Time Fault Detection on IIoT Microcontroller Nodes." *2026 5th International Conference on Innovative Mechanisms for Industry Applications (ICIMIA)*, 2026. https://doi.org/10.1109/icimia69818.2026.11744912 (corpus P361)

[363] Kang An, Jingfeng Lu, Quanjing Zhu, Xiaoxian Wang, Clarence W. De Silva, Min Xia, Siliang Lu. "Edge Solution for Real-Time Motor Fault Diagnosis Based on Efficient Convolutional Neural Network." *IEEE Transactions on Instrumentation and Measurement*, 2023. https://doi.org/10.1109/tim.2023.3276513 (corpus P363)

[366] Siliang Lu, Gang Qian, Qingbo He, Fang Liu, Yongbin Liu, Qunjing Wang. "In Situ Motor Fault Diagnosis Using Enhanced Convolutional Neural Network in an Embedded System." *IEEE Sensors Journal*, 2019. https://doi.org/10.1109/jsen.2019.2911299 (corpus P366)
