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

Experimental work on induction-motor-driven centrifugal pumps subjected to **voltage variation and unbalance** shows that both over- and under-voltage move the operating point, degrade efficiency, and alter current [P219]. A custom simulation model of an induction-motor centrifugal-pump system separates flow-rate, pressure, and performance transients [P213]; a reduced-order linearised model for an induction-motor centrifugal fan/pump system provides a compact dynamic representation suitable for closed-loop analysis [P212]. A MATLAB/Simulink pump-system model links reservoir, valve, pipeline, and mechanical pump for velocity and throttle control [P215]. Torque-estimation work on a horizontal pipe network computes the working point from the intersection of pump and system curves and targets later hardware-in-the-loop simulation [P216].

These modelling studies matter methodologically: a meaningful simulation testbed for this project should include **pump curve, system curve, motor slip/torque, and a voltage-dependent motor model**, not a single scalar "current vs fault" lookup table.

### 2.2 Why small farm pumps are a distinct problem

Small agricultural pumping systems are typically three-phase or single-phase induction-motor sets used for irrigation, with limited instrumentation and intermittent operation. A study of electrical fault detection for centrifugal water pumps in agriculture notes that supply imbalance, poor power quality, and mechanical failures all produce faults [P160]. Work on induction motors under supply-network voltage unbalance in agro-industrial complexes reports substantial annual failure rates and emphasises insulation damage pathways [P226]. Voltage-unbalance effects persist across modern high-efficiency classes (IE2, IE3, IE4) [P239]; voltage sags and interruptions cause transient overcurrents and re-acceleration currents that can exceed direct-start magnitudes [P270], and sag recovery depends on load type, sag magnitude, and protection settings [P227].

At the same time, low-cost farm controllers already exist. A widely cited architecture uses an ATmega328P with voltage and current sensing, relay protection against thermal overload, single phasing, under/over-voltage, voltage imbalance, and reverse rotation, plus SIM900 GSM and an Android application for remote monitoring [P092]. That system demonstrably covers supply-side protections but does **not** report dedicated dry-running, cavitation, blockage, or impeller diagnostics, and it does not estimate a voltage-compensated healthy current reference. Conversely, a low-cost ATmega328P controller with a flow sensor and real-time clock reports dry-run and overcurrent shut-off within one to two seconds [P048]; a tank-level-and-flow controller trips after 5 s of no flow, retries three times, then locks out until manual reset, with zero false positives in 20 normal-flow tests [P017]. These designs validate the need and the safety pattern (trip, retry, lockout, manual reset) while confirming a sensor-cost barrier: flow and level sensors add plumbing, installation, and fouling risk.

A 2025 flow-based dry-run protection system for agricultural pumps combines ML-assisted irrigation advice with flow-based protection [P022], but its abstract is unavailable in the indexed metadata, so its detection performance cannot be independently assessed here. Similarly, a 2025 edge-based intelligent fault-diagnosis paper for centrifugal pumps in microbreweries is directly relevant in title and venue [P036] but has no retrievable abstract; its claims should be checked in full text before being used as quantitative evidence.

### 2.3 Supply voltage is both a disturbance and a clue

Voltage is already measured for protection in several low-cost designs [P092, P265]. A design for protection against unbalance and single-phasing samples all three phase voltages with potential transformers and compares them against reference values using a PIC microcontroller [P265]. More recent machine-learning work estimates negative-sequence voltage factor from motor measurements to detect unbalance online [P234]. A 2007 protection scheme and a 2024 single-phasing protection scheme explicitly target the same supply-side fault family [P232].

However, **measuring voltage for protection is not the same as conditioning current diagnostics on voltage**. In the reviewed corpus, no pump-fault study was found that builds an explicit healthy current baseline as a function of supply voltage and uses a voltage-normalised residual as the primary fault feature for a low-cost farm pump. The closest work is Tsvetkov (2026), which learns a **load reference from active power** during start-up and flags deviations with a "less–normal–more" tolerance and a two-of-three voting logic [P012]. That approach is load-referenced but not voltage-compensated, requires up to 60 minutes of steady operation to set the final reference, and reports detection times of 14 ± 3 s for dry running and 85 ± 12 s for cavitation [P012]. For a one-second confirmation target, it is a reference point and a baseline, not a solved design.

---

## 3. Failure modes and their current signatures

### 3.1 What can go wrong in a small centrifugal pump

The review literature converges on a recurring fault taxonomy: cavitation, dry running, impeller damage or blockage, bearing wear, seal leakage, shaft misalignment or imbalance, and supply/motor electrical faults [P104, P060, P110, P105]. Industrial-scale reviews of AI-driven prognostics and health management for centrifugal pumps group these into mechanical, hydraulic, and electrical categories and note that data-driven methods dominate recent work [P060]. A separate review of fault detection in pumping systems similarly surveys vibration, MCSA, and AI methods [P110]. For a small farm pump, the commercially critical subset is narrower: dry running (burnout), cavitation (impeller erosion, noise, efficiency loss), partial blockage or impeller clogging (reduced delivery, possible overload), bearing/seal degradation, and supply voltage/phase faults.

### 3.2 Cavitation

Cavitation is the best-studied pump fault in the current-signature literature. Induction-motor stator current responds to cavitation-induced load fluctuations, but the useful signature is subtle. One 2015 study characterised the motor current signature of a centrifugal pump at cavitation and normal operating points, showing that root-mean-square and peak-to-peak current vary with load and that the cavitation signature depends on operating condition [P188, P189]. A 2018 stator-current-signature protection system was proposed specifically against cavitation [P178]. A 2024 IEEE Sensors Journal study combined dual-tree complex wavelet transform and variational mode decomposition on motor current, reporting 94.22% average recognition across flow conditions for multiple cavitation states in a vortex pump [P054]. A 2024 pumped-storage centrifugal-pump study used motor current signal analysis for cavitation detection [P059]. A 2020 Hilbert–Huang transform study extracted pump instability features from motor current under cavitation [P146], and a 2025 study used online current-signature analysis for cavitation assessment under both stable and fluctuating speed [P044].

Newer work proposes a simple PSD "foot" metric around the fundamental for cavitation detection [P047]. Cavitation detection is also possible with current and power signatures of a submersible pump at multiple operating points [P200], and sensorless cavitation detection with electrical signatures was demonstrated more than fifteen years ago [P204]. Han et al. (2024) tested off-design operation and cavitation with both accelerometers and Hall-effect current sensors, reporting that each modality was effective and that combining vibration and stator current gave the most reliable operation diagnosis [P061]. Importantly for a low-cost current-only product, current-based cavitation detection is feasible but usually uses window lengths and spectral methods that are more complex than a simple RMS threshold, and performance depends on flow rate and operating point [P054, P061]. For a tiny farm-pump classifier, cavitation should therefore be treated as a lower-confidence class, with abstention and trending rather than aggressive instant tripping.

### 3.3 Dry running and no-water conditions

Dry running removes the hydraulic load from the motor. In many induction-motor pumps this reduces current below the normal loaded value, but the magnitude of the drop depends on the pump curve, motor magnetising current, and supply voltage. A voltage sag can reduce current in a loaded pump too; conversely, a blocked discharge can increase current while a dry suction can decrease it. This overlap is why simple under-current thresholds are known to be fragile.

No current-only farm-pump dry-run study was found in the corpus that reports voltage-compensated detection. Tsvetkov's load-reference approach uses active power and reports dry-run detection at 14 ± 3 s and cavitation at 85 ± 12 s in 140 bench experiments, with 96.4% correct mode identification and on-farm validation over 720 h [P012]. Sensor-based low-cost controllers detect no-flow conditions in 1–2 s [P048] or after 5 s with a three-retry lockout [P017], but require flow or level sensors. Reports of "dry-run protection" in the broader IoT literatures should be checked for sensor dependence and detection latency.

### 3.4 Blockage, impeller clogging, and valve faults

Blockage is the most ambiguous fault family in current-only diagnostics. In a centrifugal pump, impeller clogging or a partially closed discharge valve can shift the operating point; depending on where the pump is operating on its curve, current can rise, fall, or stay nearly unchanged while flow and head change substantially. Becker et al. (2021) explicitly addressed this by making current-spectrum fault indicators a function of the hydraulic load point (LoPoFIA) and adding advanced transient current signature analysis (ATCSA) for bearing, impeller clogging, and cracked impeller faults; both methods reduced false alarms relative to fixed MCSA, and LoPoFIA helped separate bearing from impeller defects [P140]. That result is a strong warning against load-blind current thresholds.

Several recent studies use pressure, vibration, or multi-sensor data to detect blockage severity. A semi-supervised SVM+LSTM method uses statistical features of discharge pressure and pseudo-labels from unlabelled data [P037]. A 2024 study diagnosed three blockage levels with vibration, pressure, and current data using an artificial neural network [P074]. Dynamic-pressure blockage and cavitation detection with deep learning has also been reported [P125]. An InceptionV3 image-based blockage diagnosis [P034] and butterfly-optimisation feature selection for blockage detection [P093] are metadata-only in this corpus, so their quantitative performance is not evaluated here. In microbreweries, a soft-sensor approach using pump-drive current, torque, and power factor trained SVM and MLP models for valve positioning and blockage faults, reporting potential rather than a definitive field accuracy [P080]. The same group's 2021 work reported 88.7% accuracy for cavitation diagnosis using motor current available through PROFINET smart relays [P139].

For this project the practical consequence is that **blockage cannot be named reliably from current magnitude alone**. The classifier must be allowed to output "blockage/load anomaly" vs "unknown", and the rule layer should treat high current with voltage-compensated residual as a jam/overload trip, low current as dry-run/no-water suspicion, and rapid spectral changes as cavitation suspicion. It should not promise precise sub-fault naming beyond what features support (see `04_gap_analysis.md`).

### 3.5 Bearing, seal, and impeller mechanical faults

Bearing faults are extensively studied through vibration and motor current. Classical vibration analyses with SVM, CWT, and MLP [P192, P155, P130] are numerous, and deep models on vibration scalograms achieve high laboratory accuracy [P126, P081, P083, P057]. Current-based bearing diagnosis includes deep learning and information fusion [P309, P319], LSTM on motor current [P310], and stator-current feature methods [P295, P311]. For small farm pumps, however, bearing and seal degradation are slow-developing and are not the primary reason for an immediate relay trip; they are more suitable as low-urgency alerts or as part of a longer-term condition-monitoring layer. The immediate safety function is dry run, jam/overload, and supply fault.

### 3.6 Supply voltage, unbalance, sag, and single-phasing

Supply disturbances are both a cause of pump damage and a confounder for current diagnosis. Experimental and modelling work establishes four relevant effects:

1. **Voltage magnitude and unbalance move the pump operating point** and can reduce efficiency; both over-voltage and under-voltage matter [P219].
2. **Voltage unbalance causes negative-sequence current and heating**, with class-dependent effects across IE2–IE4 motors [P239]; mathematical models exist for functional diagnostics under unbalance [P226].
3. **Voltage sags cause transient overcurrents and re-acceleration**; post-sag currents can exceed direct-start levels and depend on load and sag duration [P270, P227].
4. **Unbalanced supply can mimic stator winding fault signatures in current**, requiring careful separation using Park vector modulus or similar features [P329]. Load-torque oscillations and eccentricity can also produce overlapping current spectral signatures and require time-frequency treatment to distinguish [P335].

Protection relays for unbalance and single-phasing already exist at low cost [P265, P092, P232], and unbalance detection can be learned from voltage/current features [P234]. Thermal overload protection can be implemented with reduced-order thermal models, which is relevant for a low-power microcontroller [P262]. The gap is not "no protection exists"; the gap is an integrated, voltage-aware, low-cost diagnosis layer that distinguishes supply-side disturbances from pump faults instead of collapsing both into one current threshold.

---

## 4. Sensing and signal-processing approaches

### 4.1 Comparative view of sensing modalities

| Modality | Evidence in corpus | Strengths | Weaknesses for small farm pumps |
|---|---|---|---|
| Vibration + ML | [P192, P155, P105, P126, P081, P003, P056, P128] | Mature; sensitive to mechanical faults; many benchmark methods | Extra sensor and mounting; cost; farm environment; less direct for dry-run/blockage |
| Pressure/flow/level | [P037, P125, P074, P048, P017, P022] | Direct hydraulic evidence; fast dry-run yes/no | Plumbing intrusion; sensor cost/fouling; calibration drift |
| Motor current / ESA / MCSA | [P151, P158, P161, P200, P188, P189, P140, P116, P047, P139] | Non-intrusive; cheap Hall/CT sensor; already present in controller; detects electrical and some hydraulic faults | Load and voltage confounding; subtle signatures; spectral methods need longer windows |
| Voltage measurement | [P092, P219, P234, P265, P239, P270] | Essential for supply protection; enables normalisation and supply-fault classification | Alone cannot identify hydraulic faults |
| Acoustic / sound | [P030] | Non-intrusive; TinyML feasibility shown | 75.99–78.4% validation accuracy on binary normal/abnormal; noise; privacy; MEMS microphone cost |
| Multi-sensor fusion | [P033, P061, P074, P002, P279] | Higher reliability; pressure-invariant residual learning demonstrated | Cost/complexity; not "low-cost single sensor" unless carefully justified |

The corpus strongly supports motor current plus voltage as the lowest-cost information-rich combination for this project. Motor-current analysis is described as non-intrusive and economical across reviews [P104, P293], and electrical-signature methods can identify cavitation, impeller defects, leakage, and bearing faults on test rigs [P151, P158, P200, P140]. Yet the same literature repeatedly notes that current methods struggle with incipient faults in noisy environments [P158] and are sensitive to load point [P140, P189].

### 4.2 Current-signature methods and their assumptions

Classical MCSA extracts fault-related sidebands or harmonic components from stator current [P345]. For pumps, the current spectrum is modulated by hydraulic load fluctuations; cavitation and impeller faults produce changes around the fundamental and in sidebands [P188, P189, P047, P054]. Two challenges recur. First, the fault signature strength depends on the operating point; LoPoFIA addresses this by conditioning amplitudes on the hydraulic load point, and ATCSA uses start-up transients to reduce measurement effort [P140]. Second, variable-speed drives change supply frequency and slip, so fixed-frequency bins are inappropriate; a review of current signatures in variable-speed conditions [P293] and transfer-learning work robust to speed, load, and motor capacity [P288] are relevant.

Signal-processing families represented in the corpus include FFT and CWT [P285], wavelet thresholding and VMD [P061], dual-tree complex wavelet plus VMD [P054], Hilbert–Huang transform [P146], Park vector modulus [P329, P158], and statistical/time-domain indicators [P139]. A 2022 paper proposes stator-current indicators reflecting harmonic distortion and noise proportion to assess hydraulic stability and cavitation development [P116]. These methods suggest that a small classifier can use a compact feature vector: voltage-compensated residual RMS, current THD or low-frequency noise ratio, spectral foot/sideband energy, and start-up or transient features.

### 4.3 Machine learning and deep learning for pump diagnosis

The corpus contains a large and consistent body of ML work applied to centrifugal-pump fault diagnosis:

- **Classical ML on handcrafted features:** SVM on CWT features of monoblock pumps [P192]; MLP-GABP vs SVM with CWT [P155]; SVM and ANN on statistical vibration features [P130]; SVM on electrical-signature features for five pump conditions [P151]; MLP and SVM on historical oil-and-gas pump data [P145]; SVM/MLP on current, torque, and power-factor soft-sensor data [P080]; ANN on vibration, pressure, and current for blockage severity [P074].
- **Deep learning on time–frequency images:** scalogram-based CNN [P126], spectrogram-based analysis [P081], wavelet-coherence CNN [P083], VGG16/ResNet50 hybrids [P057], transfer learning on real operational pumps [P056], multi-branch wavelet-coherence ensemble [P003], supervised contrastive learning [P108], dual-scalogram autoencoder+ANN [P058], and comparative CNN/KNN/SVM work [P139].
- **Representation learning and scarcity-aware methods:** contrastive generalisation for multistage pumps [P067], one-class signal world model for label-efficient diagnosis [P024], observer-based residual learning with auto-permutation feature importance under variable pressure (3, 3.5, 4 bar; >99% accuracy) [P033], and sensor-fusion industrial predictive maintenance [P002].

The performance numbers reported in controlled studies are high, typically above 90% and often above 99% on balanced benchmark sets. Two review papers caution that comparisons are difficult because studies use different rigs, fault severities, preprocessing, and split protocols, and that real-world deployment faces data collection, storage, and concept-drift challenges [P104, P060]. A practical realisation of this caution appears in a 2024 study that collected data from real operational pumps deployed in different places, rather than only laboratory test rigs [P056]. A 2025 dataset paper publishes motor-current and vibration monitoring data for multiple faults in an E-motor-driven centrifugal pump [P055], and an industrial system dataset for centrifugal pumps is also available [P039]. These are useful for benchmarking but do not provide a voltage-sweep protocol for small farm pumps.

For the Pump Guardian project, the implication is **not** to compete with deep-learning accuracy on laboratory vibration data. The realistic niche is a small, interpretable, voltage-aware model that runs on a microcontroller alongside deterministic protection rules, with calibrated abstention and honest evaluation under voltage/load variation.

### 4.4 Edge AI, TinyML, and embedded diagnosis

The edge-deployment evidence is recent and directly relevant:

- An STM32F407 implementation of a 68–32–16–4 MLP on FFT and time-domain vibration features quantised to INT8 achieved 96.39% ± 1.16% accuracy (macro-F1 0.964 ± 0.012) across 10 training/quantisation runs, with a 2.258 ms INT8 inference time and 271,280 B flash / 43,472 B RAM; a separate live-session benchmark achieved 98.0% of 400 windows, and host-side SVM/decision-tree baselines reached 99.64%/99.13% [P357]. This is one of the strongest quantitative anchors for feasibility, but it is a motor-vibration task, not a pump-current task under voltage fluctuation.
- TinyML acoustic fault detection for water pumps on a microcontroller sensor platform achieved 75.99% and 78.4% validation accuracy with CNN/MFCC and Mel preprocessing for normal vs abnormal, with 8-bit quantisation improving efficiency [P030]. This confirms feasibility of on-device audio but also shows that binary acoustic accuracy is far from sufficient for nuanced fault naming.
- An edge solution using an efficient CNN for real-time motor fault diagnosis on an edge node [P363], an embedded enhanced-CNN system on a Raspberry Pi [P366], and a two-tier framework combining off-line AI diagnosis with a label-free self-learning ESP32 edge monitor for protection [P279] represent the architectural trend: learned classification plus a lightweight online monitor.
- Additional work includes an STM32+MSP430 dual-core one-class anomaly detector for motor maintenance [P352], a low-end STM32+MPU6050 random-forest anomaly detector [P360], a real-time embedded ML framework for induction-motor supply-fault diagnosis using stator current [P278], an explainable TinyML review [P224], a federated TinyML framework [P361], and an edge-AI review for predictive maintenance [P354]. Some of these are recent and abstract-only; they are cited for architectural context only.

The key gap in edge literature is the **absence of voltage compensation as a first-class feature** and the **absence of a safety supervisor** that treats model outputs as advisory to the deterministic trip function. Most embedded studies report offline-trained classification accuracy and inference time; few report false alarms per day, detection latency under noise, calibration, or behaviour under supply sags/unbalance.

---

## 5. IoT, communication, and alerting for farm pumps

Farm-pump IoT papers in the corpus focus on monitoring, scheduling, and remote control rather than safety-critical fault diagnosis. Examples include a LoRa-based multisensor agriculture monitoring and submersible-pump control platform [P134], IoT-based overhead-tank monitoring and automated pump control [P014], Arduino-based multi-sensor smart irrigation with pump control [P015], a Telegram-based water-pump control system [P073], an IoT water-pump monitoring system [P097], water-level monitoring and pump control [P109], a rice-field pumping management system [P221], photovoltaic water-pumping IoT acquisition [P223], and solar water-pump IoT monitoring [P025]. A 2026 solar-pump monitoring platform with adaptive control is also represented [P220]. These systems establish that low-cost connectivity and farmer-facing alerts are practical, but their data flows typically stop at water level or energy monitoring and do not provide fault-class labels with safety interlocks.

The communication patterns seen in the corpus are GSM/SIM900 with an Android app [P092], Wi-Fi/cloud dashboards and MQTT-style telemetry, Modbus TCP and MQTT integration for pump-drive algorithms [P012], and PROFINET smart relays for current acquisition [P139]. Dedicated CAN-bus farm-pump papers were not found in this corpus. That absence is relevant to novelty: using a **CAN link between the motor-side supervisor and an ESP32 alert gateway** is an architectural choice motivated by deterministic, noise-tolerant wired communication inside a pump panel, not an evidence claim that CAN is standard for farm pumps. The proposal must therefore justify CAN on engineering grounds and compare it with RS-485/UART alternatives rather than claim literature consensus.

---

## 6. Datasets, benchmarks, and evaluation practice

### 6.1 What data exist

Most pump fault studies evaluate on in-house test rigs with controlled fault injection. Public or shared resources in this corpus include:

- A motor-current and vibration monitoring dataset for various faults in an E-motor-driven centrifugal pump [P055] (metadata only in our corpus; full data availability needs checking).
- Sensor-based monitoring data from an industrial system of centrifugal pumps [P039].
- Historical process/equipment sensor data from oil-and-gas centrifugal pumps used for ML fault prediction [P145].
- Multi-pressure datasets used for observer-based residual learning (3, 3.5, 4 bar) [P033].
- Laboratory test rigs for cavitation and off-design operation with simultaneous vibration and current [P061], variable-speed bearing/impeller faults [P140], electrical signature faults [P151], and blockage/bearing/impeller faults [P074].
- A 2026 physics-informed, pressure-invariant pressure/flow diagnosis dataset study [P001] (title only).

No dataset in the corpus provides a **voltage-swept healthy baseline plus labelled dry-run, blockage, cavitation, and supply-fault conditions for a small farm pump**. That absence is a genuine data/tool gap and motivates a simulation-first benchmark with transparent synthetic generation and later hardware validation.

### 6.2 Evaluation weaknesses observed

Several patterns recur across the corpus and motivate our evaluation design:

1. **Accuracy on balanced synthetic or laboratory sets.** High accuracy numbers (often 95–100%) are reported without prevalence weighting or per-class recall; under farm conditions, dry run or blockage may be rare events, so false alarms per day and precision at low prevalence matter more [P104, P060].
2. **Random window/frame splits.** Time-series windows from the same run can leak into train and test sets, inflating accuracy. The corpus rarely reports group-wise or run-wise splits. The project should split by run/machine/voltage profile and hold out entire operating conditions.
3. **Fault labels that are device-specific.** Models trained on one pump/rig do not transfer automatically; cross-condition generalisation is an active research problem [P067, P288, P033].
4. **Inconsistent baselines.** Review papers note that comparisons are difficult because preprocessing and fault sets differ [P104, P060]. Our simulation must implement strong classical baselines (fixed current limit, voltage-scaled threshold, rule-only, logistic regression/SVM, MLP/1D-CNN) on identical splits.
5. **Latency and safety not reported.** Tsvetkov reports 14 s dry-run and 85 s cavitation detection [P012]; many ML studies report offline accuracy only. Safety requires explicit detection latency distributions, confirmation time, and fail-safe behaviour.
6. **Voltage rarely varied as an experimental factor.** P219 studies the effect on performance, and P239/P270 study motor response, but pump fault-diagnosis ML studies rarely sweep voltage as a nuisance variable. This is the core experimental contribution the simulation can make.

---

## 7. Synthesis: what the field knows and what it does not

### 7.1 Established findings

1. **Voltage magnitude and unbalance change pump operating point and motor current**, degrading efficiency and creating misleading current signatures [P219, P239, P226, P270, P227].
2. **Motor current is a viable low-cost, non-intrusive sensing modality** for cavitation, impeller, bearing, and some blockage faults, but its signatures are load-dependent and subtle [P151, P158, P140, P188, P189, P047, P054, P116].
3. **Vibration-based ML and deep learning achieve high laboratory accuracy**, but depend on extra sensors and mostly do not address low-cost farm deployment under unstable voltage [P126, P081, P083, P056, P104, P060].
4. **Sensor-based dry-run protection is fast and reliable** when flow/level sensors are available (1–2 s or 5 s with retry/lockout) [P048, P017], and supply-side protection is mature in low-cost relays/MCUs [P092, P265, P232].
5. **Load-referenced protection is feasible**: Tsvetkov's active-power load reference with two-of-three voting achieved 96.4% correct mode identification in 140 bench experiments and detected events over 720 h on a farm, but with slow dry-run/cavitation detection (14 s / 85 s) and no voltage compensation [P012].
6. **TinyML/edge inference is feasible on microcontrollers** with millisecond-scale MLP inference and under 300 KB flash for a motor-vibration task [P357]; acoustic TinyML for pumps is feasible but currently binary and modest in accuracy [P030]; ESP32-based rule/self-learning monitors exist [P279].

### 7.2 Gaps that remain

| Gap | Evidence of absence | Why it matters |
|---|---|---|
| **G1. Voltage-compensated healthy-current baseline for pumps** | Tsvetkov uses active-power load reference, not voltage normalisation [P012]; Kirar measures voltage for protection, not diagnosis [P092]; voltage-effect papers [P219, P239] do not build fault classifiers | Fixed current thresholds false-alarm on voltage swings and miss faults during sags |
| **G2. Low-cost current+voltage fault naming with abstention** | Sensor-based dry-run controllers detect no-flow but do not name fault classes [P048, P017]; current ML studies are load-blind and mostly laboratory [P140, P104] | A farm controller needs to distinguish dry run, jam/blockage, supply fault, cavitation suspicion, and "unknown" |
| **G3. Partial blockage detection from current alone** | Blockage studies rely on pressure/vibration/multi-sensor or flow [P037, P125, P074, P022]; Becker et al. show load-point dependence and ambiguity [P140]; Buzoli et al. report valve/blockage soft-sensor potential without definitive separation [P080] | Blockage may not produce a distinct current magnitude; overclaiming is risky |
| **G4. Fair comparison of fixed-limit vs voltage-compensated diagnosis across voltages** | No study in corpus compares both on the same data across voltage sweeps; reviews note inconsistent baselines [P104, P060] | Needed to prove the proposed method actually improves over simple fixed thresholds |
| **G5. Edge-deployed voltage-aware supervision with safety state machine** | Embedded studies focus on ML inference [P357, P363, P366, P352, P360, P278]; none combine voltage compensation, rule priority, confirmation, trip/retry/lockout, and CAN alerting | Prevents AI from being the sole safety decision-maker |
| **G6. Open simulation benchmark with voltage sweeps and run-wise splits** | Existing datasets are test-rig or industrial, not voltage-swept farm-pump fault scenarios [P055, P039, P056]; no public simulator protocol found | Enables reproducible comparison before hardware |

### 7.3 Positioning against the closest studies

| Study | Sensing | Voltage handling | Fault classes | Edge/comm | Key limitation relative to proposal |
|---|---|---|---|---|---|
| Tsvetkov 2026 [P012] | Active power | None reported (load reference only) | Normal, clogging, dry run, cavitation | Bench + farm; Modbus TCP/MQTT | No voltage compensation; 14 s/85 s detection; 60-min reference formation |
| Kirar 2023 [P092] | Voltage + motor current | Direct voltage thresholds/protection | Thermal overload, single phasing, under/over-voltage, imbalance, reverse rotation | ATmega328P + GSM + Android | No dedicated dry-run/cavitation/blockage diagnosis; no voltage-normalised current model |
| Sai Ranjani 2025 [P048] | Current + flow + RTC | Not reported | Dry run, overcurrent | ATmega328P + relay | Requires flow sensor; no fault naming beyond dry-run/overload |
| Rathod 2026 [P017] | Tank level + flow | None | Dry run | MCU + relay/LCD | Requires level & flow sensors; retry/lockout logic is strong safety precedent |
| Han 2024 [P061] | Vibration + stator current | Not the focus | Off-design, cavitation | Lab analysis | Needs accelerometer and 3 Hall sensors; no farm/MCU |
| Buzoli 2024 [P080] | Current, torque, power factor | Not reported | Valve issues/blockages | Soft sensor via managed switch | Abstract reports potential, not clear separation of blockage vs valve |
| Dias 2025 [P036]; Dias 2021 [P139] | Motor current | Not reported | Cavitation/edge diagnosis | Edge/PROFINET | P036 abstract missing; P139 88.7% cavitation accuracy on rig |
| Flores 2026 [P030] | Acoustic | None | Normal vs abnormal | MCU TinyML | 75.99–78.4% binary accuracy; no fault naming/voltage |
| Huang & Wang 2026 [P357] | Vibration | None | 4 motor classes | STM32F407 INT8 MLP | Motor, not pump; no hydraulic faults or voltage compensation |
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
