# Research Protocol: Voltage-Compensated Edge-AI Fault Diagnosis and Protection for Small Farm Pumps

**Project:** Edge-AI Pump Guardian — simulation-first research track  
**Review type:** Structured scoping review with reproducible metadata pipeline (rapid/adaptive systematic-style review; not a full-text Cochrane/PRISMA systematic review)  
**Search date:** 30 December 2026  
**Corpus:** 366 peer-reviewed papers, all with DOIs resolved via doi.org (366/366)

---

## 1. Purpose and scope

This review investigates how low-cost motor-current and voltage sensing can be used for fault diagnosis and protection of small farm irrigation pumps operating under unstable supply voltage. The end goal is to identify a defensible research gap and propose an integrated simulation-first solution: a voltage-compensated healthy-current baseline, a tiny fault classifier with calibrated abstention, a deterministic safety supervisor, and a CAN-to-ESP32 alerting path — all evaluated in a reproducible simulation benchmark with controlled voltage sweeps and load variation.

The unit of analysis is a peer-reviewed journal article or conference paper published 2000–2026 whose title/abstract addresses at least one of:

1. Centrifugal pump fault diagnosis (cavitation, dry run, blockage, impeller, bearing, seal) using motor current, vibration, pressure, or multi-sensor data;
2. Motor current signature analysis (MCSA) and electrical signature analysis (ESA) for induction-motor-driven pumps, including spectral, wavelet, and deep-learning methods;
3. Voltage variation, unbalance, sag/swell, single-phasing effects on induction-motor pump operation and protection;
4. Low-cost microcontroller-based pump protection (thermal overload, single phasing, under/over-voltage, voltage imbalance, dry run via flow/level sensors);
5. Edge AI / TinyML / embedded fault diagnosis for motors/pumps on MCU-class targets (STM32, ESP32, MSP430, Raspberry Pi, etc.);
6. IoT / farm pump monitoring, GSM/LoRa/Wi-Fi alerting, solar/photovoltaic pumping systems;
7. Pump–motor hydraulic–electrical modelling, simulation, digital twins, and synthetic dataset generation for pump faults.

The review deliberately spans two literatures that rarely cite each other: (a) pump condition monitoring (vibration-heavy, lab-rig dominated) and (b) motor electrical protection / voltage-effect studies (protection-relay focused). A central finding is the integration gap between them for low-cost farm pumps under voltage fluctuation.

---

## 2. Research questions

| ID | Research question | Primary evidence sections |
|----|-------------------|---------------------------|
| RQ1 | How does supply voltage variation/unbalance/sag affect induction-motor-driven centrifugal pump current, and what healthy-current baselines exist? | Review §2.1, §2.3; `04_gap_analysis.md` G1, PG1–PG3 |
| RQ2 | What fault classes can be reliably named from motor current (with or without voltage) on low-cost hardware, and where does ambiguity remain? | Review §3; `04_gap_analysis.md` G2, G3, PG4–PG7 |
| RQ3 | What low-cost pump protection architectures exist (sensors, MCUs, rules, retry/lockout), and do any combine voltage-compensated diagnosis with learned naming? | Review §2.2, §5; `04_gap_analysis.md` G5, PG11–PG12 |
| RQ4 | What evaluation practices, datasets, and benchmarks exist for pump fault diagnosis, and what are their leakage/validity threats? | Review §6; `04_gap_analysis.md` G4, G6, PG8–PG10 |
| RQ5 | What simulation-first benchmark and method can close the identified gaps with falsifiable hypotheses? | `05_solution_proposal.md`, `06_simulation_plan.md` |

---

## 3. Search strategy

### 3.1 Sources and queries

OpenAlex was queried through its REST API on 30 December 2026 by `scripts/harvest_openalex.py`. Sixty-one targeted queries were attempted: 60 succeeded and one (`pump_affinity_laws`) failed with HTTP 429 (title-and-abstract search, 2000-01-01 to 2026-12-31, document types `article`, `conference-paper` and `review`, retracted works excluded, sorted by relevance). The remaining 31 queries defined in the script were not run because the API daily quota was exhausted. The 60 successful queries returned 5,202 records, or 4,495 unique candidates.

The table below is taken from the harvest log. "Total matches" is the number OpenAlex reported. Retrieval was capped at 200 records per query, so 18 queries were truncated. 17 queries returned ten or fewer records, including 2 that returned none (`pump_blockage` and `pump_voltage_protection`). Statements that no study was found on those topics are therefore weakly supported.

*Correction, 30 December 2026: an earlier version of this table listed query names, wording and result counts that did not match the harvest log.*

| Query slug | Query | Requested | Returned | Total matches | Status |
|---|---|---:|---:|---:|---|
| pump_fault_ml | pump fault detection machine learning | 200 | 200 | 229 | retrieved |
| pump_fault_ai | pump fault diagnosis artificial intelligence | 200 | 87 | 87 | retrieved |
| pump_fault_diagnosis | centrifugal pump fault diagnosis | 200 | 200 | 417 | retrieved |
| pump_current_signature | water pump fault diagnosis motor current signature | 200 | 4 | 4 | retrieved |
| submersible_pump_fault | submersible pump fault detection diagnosis | 200 | 22 | 22 | retrieved |
| pump_dry_run | pump dry running detection protection | 200 | 4 | 4 | retrieved |
| pump_cavitation | pump cavitation detection diagnosis | 200 | 36 | 36 | retrieved |
| pump_blockage | pump blockage detection blocked impeller clogging | 200 | 0 | 0 | retrieved |
| pump_impeller_fault | pump impeller fault diagnosis | 200 | 98 | 98 | retrieved |
| pump_bearing_fault | pump bearing fault diagnosis | 200 | 200 | 327 | retrieved |
| pump_seal_leak | pump seal leakage fault detection | 200 | 7 | 7 | retrieved |
| pump_predictive_maintenance | pump predictive maintenance condition monitoring | 200 | 200 | 324 | retrieved |
| centrifugal_pump_condition | centrifugal pump condition monitoring vibration current | 200 | 27 | 27 | retrieved |
| positive_displacement_pump | positive displacement pump fault diagnosis | 200 | 5 | 5 | retrieved |
| pump_health_monitoring | pump health monitoring edge artificial intelligence | 200 | 10 | 10 | retrieved |
| smart_irrigation_pump | smart irrigation pump monitoring system | 200 | 200 | 776 | retrieved |
| agriculture_pump_monitoring | agricultural water pump monitoring system | 200 | 200 | 1601 | retrieved |
| solar_pump_fault | solar water pump fault detection diagnosis | 200 | 4 | 4 | retrieved |
| solar_pumping_monitoring | photovoltaic water pumping system monitoring fault | 200 | 10 | 10 | retrieved |
| low_cost_pump_protection | low cost pump protection controller dry run | 200 | 3 | 3 | retrieved |
| pump_voltage_protection | pump protection overvoltage undervoltage dry running | 200 | 0 | 0 | retrieved |
| motor_protection_relay | motor protection relay voltage fluctuation | 200 | 13 | 13 | retrieved |
| irrigation_energy_iot | smart irrigation energy monitoring pump IoT | 200 | 157 | 157 | retrieved |
| rural_voltage_quality | rural agricultural supply voltage quality irrigation pump | 200 | 1 | 1 | retrieved |
| mcsa_review | motor current signature analysis fault diagnosis review | 200 | 43 | 43 | retrieved |
| mcsa_induction | stator current signature analysis induction motor fault diagnosis | 200 | 200 | 344 | retrieved |
| supply_voltage_motor | supply voltage variation induction motor current performance | 200 | 75 | 75 | retrieved |
| voltage_unbalance_motor | voltage unbalance induction motor performance fault | 200 | 100 | 100 | retrieved |
| voltage_sag_motor | voltage sag induction motor behavior | 200 | 52 | 52 | retrieved |
| voltage_fluctuation_pump | voltage fluctuation pump performance | 200 | 193 | 193 | retrieved |
| electrical_signature_analysis | electrical signature analysis motor fault diagnosis | 200 | 200 | 220 | retrieved |
| sensorless_load_monitoring | sensorless load monitoring induction motor current | 200 | 20 | 20 | retrieved |
| nonintrusive_load_monitoring | non-intrusive load monitoring motor fault detection | 200 | 19 | 19 | retrieved |
| motor_current_voltage_ml | motor current voltage machine learning fault classification | 200 | 72 | 72 | retrieved |
| induction_motor_voltage_current | induction motor voltage current characteristic modeling | 200 | 200 | 485 | retrieved |
| inverter_fed_motor_fault | inverter fed induction motor fault diagnosis | 200 | 200 | 231 | retrieved |
| deep_learning_rotating_fault | deep learning fault diagnosis rotating machinery review | 200 | 71 | 71 | retrieved |
| cnn_motor_fault | convolutional neural network motor fault diagnosis | 200 | 200 | 811 | retrieved |
| lstm_motor_fault | LSTM motor fault diagnosis | 200 | 200 | 205 | retrieved |
| transfer_learning_motor | transfer learning motor fault diagnosis | 200 | 200 | 225 | retrieved |
| explainable_fault_diagnosis | explainable artificial intelligence fault diagnosis motor | 200 | 23 | 23 | retrieved |
| tinyml_motor | TinyML motor fault diagnosis edge | 200 | 6 | 6 | retrieved |
| edge_ai_motor | edge AI motor condition monitoring embedded | 200 | 10 | 10 | retrieved |
| microcontroller_fault_detection | microcontroller embedded machine learning fault detection motor | 200 | 14 | 14 | retrieved |
| stm32_motor_monitoring | STM32 motor fault detection monitoring | 200 | 5 | 5 | retrieved |
| esp32_pump_monitoring | ESP32 pump monitoring IoT | 200 | 200 | 735 | retrieved |
| iot_pump_monitoring | IoT water pump monitoring system | 200 | 200 | 1967 | retrieved |
| anomaly_detection_time_series | anomaly detection time series industrial sensors machine learning | 200 | 142 | 142 | retrieved |
| unsupervised_pump | unsupervised anomaly detection pump motor | 200 | 10 | 10 | retrieved |
| digital_twin_pump | digital twin pump monitoring | 200 | 200 | 312 | retrieved |
| physics_informed_motor | physics informed machine learning motor fault diagnosis | 200 | 14 | 14 | retrieved |
| pump_simulation | centrifugal pump simulation model MATLAB Simulink | 200 | 97 | 97 | retrieved |
| pump_hydraulic_model | pump hydraulic model performance curve simulation | 200 | 200 | 235 | retrieved |
| pump_affinity_laws | affinity laws pump speed flow head | 200 | — | — | failed (HTTP 429) |
| pump_test_rig | pump test rig experimental fault diagnosis | 200 | 14 | 14 | retrieved |
| motor_pump_model | induction motor pump system model simulation | 200 | 200 | 262 | retrieved |
| pump_degradation | pump performance degradation wear monitoring | 200 | 47 | 47 | retrieved |
| can_sensor_node | CAN bus sensor node industrial monitoring | 200 | 24 | 24 | retrieved |
| esp32_can_bus | ESP32 CAN bus monitoring system | 200 | 50 | 50 | retrieved |
| lora_irrigation | LoRa wireless irrigation pump monitoring | 200 | 10 | 10 | retrieved |
| gsm_pump_alert | GSM IoT pump fault alert system | 200 | 3 | 3 | retrieved |

Raw responses are preserved in `research/corpus/raw/openalex_*.json`; the harvest log is `research/corpus/raw/openalex_harvest_log.json` (61 entries: 60 successful queries with returned and total_available counts, and one failure).

### 3.2 Deduplication and metadata extraction

`scripts/prepare_candidates.py` merged the 60 result sets, reconstructed abstracts from OpenAlex's inverted index, deduplicated by OpenAlex work ID / DOI / title, and extracted authors, year, venue, publisher, document type, citation count, open-access status, and DOI. This produced **4,495 unique candidate records** (`research/corpus/candidates_all.csv`), each assigned a stable candidate ID (`C001`–`C4495`). Citation counts and open-access flags are a snapshot from OpenAlex at harvest time.

### 3.3 Reliability filter

A paper passed the **source-reliability filter** only if its publisher/venue matched a whitelist of established peer-reviewed outlets: IEEE, Elsevier, MDPI, Springer, ACM, Nature Portfolio, Wiley, Taylor & Francis, SAGE, IET, IOP, Frontiers, Hindawi, SAE, Oxford University Press, Cambridge University Press, World Scientific, AAAI, Now Publishers, Emerald, or a venue name containing a recognised peer-reviewed signal (e.g., *IEEE*, *Sensors*, *Applied Sciences*, *Electronics*, *Energies*, *Symmetry*, *Mathematics*, *Future Internet*, *Scientific Reports*, *Nature*, *OPC UA*). Non-whitelisted sources — including CERN/Zenodo preprints, institutional repositories, and predatory or unverifiable outlets — were excluded regardless of citation count. This is a necessary but not sufficient reliability check: whitelisted venues vary in review rigour, and venue whitelisting is not a quality score.

Candidates were also required to have (a) a valid DOI and (b) a non-empty abstract retrievable from OpenAlex. Items failing these checks were excluded or flagged for manual enrichment. The funnel is reported in §5.

### 3.4 Manual reference enrichment

The manual screening stream contains 25 rows (M001–M025) from the supplemental metadata pipeline. The screening log marks M023, DOI 10.1002/eng2.71221, as an existing selected record. The final manual_cited flag also covers records already in the OpenAlex stream. See the screening log for row-level decisions.

### 3.5 DOI verification

Every included DOI was verified twice: (i) DOI syntax check (regex `10\.\d{4,9}/[-._;()/:A-Z0-9]+` case-insensitive) and (ii) an HTTP HEAD request to `https://doi.org/<doi>` (redirects not followed, 6 workers) by `scripts/verify_dois.py`. Result: **366/366 valid and 366/366 resolving** (`research/corpus/doi_verification.csv`, `doi_verification_summary.json`). No unresolved DOIs remain.

---

## 4. Screening and eligibility

### 4.1 Inclusion criteria

These were the intended screening criteria. Manual exceptions include 18 records without abstracts and the 2027 issue-year record P001.

- Published 2000–2026 and indexed as a journal article or conference paper;
- Published in a whitelisted peer-reviewed venue;
- Valid, resolving DOI;
- Accessible title and abstract sufficient for topical screening;
- Topically relevant to at least one of the seven scope areas in §1;
- Selected into the 366-paper quota with a clear thematic assignment (one of six themes).

### 4.2 Exclusion criteria

- Non-peer-reviewed preprints or non-whitelisted venues (n=1,770);
- No DOI (n=34);
- No retrievable abstract (n=506);
- Off-topic, redundant, or lower-priority after title/abstract screening (n=769): e.g., power-system unit commitment/security, driver-behaviour detection, smart-home/healthcare/fraud/aquaculture applications, duplicates across IEEE/IET versions, and low-relevance items with no new method or evidence;
- Application domain clearly not pump/motor/edge (n=1,074).

Exclusion reason was recorded for every excluded candidate in `research/corpus/screening_log.csv`. Selection of 366 from the combined screening log was **purposive and thematic**, not random: priority was given to (i) seminal/high-cited pump fault and MCSA works, (ii) 2024–2026 work that represents the state of the art, (iii) coverage of every sub-theme and deployment layer, and (iv) diversity of validation settings. This creates a known selection bias toward high-citation classics and very recent papers; it is not an unbiased prevalence estimate of the literature.

### 4.3 Thematic grouping

The 366 included papers were assigned to one primary theme:

| Theme | Papers | Description |
|-------|--------|-------------|
| pump_fault_monitoring | 210 | Cavitation, dry run, blockage, impeller, bearing, seal, multi-fault diagnosis using current, vibration, pressure, acoustic, multi-sensor |
| motor_mcsa_ml | 77 | Motor current signature analysis, electrical signature analysis, spectral/wavelet/deep learning methods for motor/pump faults |
| motor_voltage_protection | 49 | Voltage variation/unbalance/sag/single-phasing effects on induction motors, protection relays, thermal models, voltage-based fault detection |
| edge_embedded | 17 | TinyML, embedded AI, MCU/STM32/ESP32/Raspberry Pi fault diagnosis for motors/pumps |
| pump_electrical_modeling | 9 | Pump–motor hydraulic–electrical models, simulation, reduced-order models, torque estimation, digital twins |
| pump_iot_farm | 4 | Farm pump IoT, GSM/LoRa/Wi-Fi monitoring, solar pumping, irrigation scheduling |

---

## 5. Screening funnel summary

| Stage | Count | Notes |
|-------|-------|-------|
| OpenAlex candidates (60 successful queries) | 4,495 | Deduplicated across queries |
| + Manual supplement rows | 25 | Crossref/S2 enrichment, user-cited refs |
| Screening rows before merging | 4,520 | `screening_log.csv` |
| Rows remaining after the venue, missing DOI and missing abstract exclusions | 2,210 | Arithmetic subtotal including manual exceptions |
| **Final included corpus** | **366** | Purposive selection by theme; 29 manual_cited |
| Excluded (screened) | 4,153 | All reasons logged |
| Merged (duplicate DOI) | 1 | M023, duplicate STM32/TinyML motor study |
| With abstract | 348 | 18 without abstract (retained for metadata/title relevance) |

---

## 6. Limitations of this review

1. **Abstract-level evidence.** Screening and synthesis used titles, abstracts, and available metadata. Full texts were not retrieved; reported accuracies and test conditions are as stated by authors in abstracts. Some high-value papers (including directly user-cited references) lack abstracts in OpenAlex/Crossref/Semantic Scholar and are discussed only at title/metadata level or flagged as unverified.

2. **Search coverage.** OpenAlex harvesting was partly budget-limited (60 successful queries, one failed, 31 not run due to API quota). Dedicated searches for blockage and pump voltage protection returned no records, and the dry-run search returned four. Crossref/Semantic Scholar manual enrichment filled key gaps but was not a full systematic search. The corpus is therefore a structured purposive sample, not a PRISMA-complete census.

3. **Venue filtering and noise.** Automatic whitelisting excluded non-indexed venues and some relevant journals; manual overrides added key papers. Some adjacent application papers remain in the corpus (e.g., vortex pumps, microbrewery pumps, submersible oil pumps); they are not treated as farm-pump evidence.

4. **Unverified user-cited reference.** "Nguyen et al. 2026" (STM32 pump monitor that allegedly missed partial blockage) could not be identified in OpenAlex/Crossref searches. It is excluded from factual claims and logged as unresolved in `08_citation_verification_notes.md`.

5. **No meta-analysis.** Heterogeneous rigs, fault definitions, and metrics make pooling inappropriate; the review is narrative and evidence-mapped.

6. **Citation count snapshot.** Citation counts are from OpenAlex at harvest time (30 Dec 2026) and will drift; they are used only for contextual weighting, not quality scoring.

7. **Temporal boundary.** Papers published after 30 Dec 2026 are not included; one 2027 paper (P001) was manually added as a key future reference.

---

## 7. Reproducibility

All scripts, raw API responses, intermediate CSVs, and final corpus artifacts are in `research/corpus/` and `scripts/`. The pipeline is deterministic given the cached OpenAlex responses:

```bash
python -X utf8 scripts/prepare_candidates.py
python -X utf8 scripts/enrich_manual.py
python -X utf8 scripts/build_corpus.py
python -X utf8 scripts/verify_dois.py
python -X utf8 scripts/build_citation_map.py
python -X utf8 scripts/render_report.py
```

The final corpus files (`papers.csv`, `papers.jsonl`, `references.bib`, `citation_map.json`, `stats.json`, `screening_log.csv`, `doi_verification.csv`) are the authoritative records.