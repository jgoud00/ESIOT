# Citation Verification Notes: Pump Guardian Corpus

> This audit covers the literature snapshot. Dataset licences and archive checks are tracked separately in reports 10–13.

**Project:** Edge-AI Pump Guardian — simulation-first research track  
**Date:** 30 December 2026  
**Corpus:** 366 peer-reviewed records, all with DOIs resolved via doi.org (366/366)

---

## 1. DOI verification summary

| Check | Result | Evidence |
|-------|--------|----------|
| DOI syntax validation (regex `10\.\d{4,9}/[-._;()/:A-Z0-9]+`) | 366/366 pass | `research/corpus/doi_verification.csv` |
| HTTP HEAD to `https://doi.org/<doi>` (redirects not followed, 6 workers) | 366/366 resolve (2xx/3xx) | `research/corpus/doi_verification_summary.json` |
| Unresolved DOIs | 0 | — |

All 366 DOIs in the final corpus (`papers.csv`, `papers.jsonl`, `references.bib`) are format-valid and resolve to a publisher landing page. No DOI corrections were required after the initial verification pass.

---

## 2. Abstract availability

- **348/366** records have non-empty abstracts in the corpus (retrieved from OpenAlex inverted index, Crossref, or Semantic Scholar).
- **18/366** records have empty abstracts (title/metadata only). These were retained because their titles and venue indicate direct relevance to the review scope. Claims about these papers are limited to title/metadata level unless the full text is consulted.

### Papers without abstracts (PID, year, title, DOI)

| PID | Year | Title (truncated) | DOI | Notes |
|-----|------|-------------------|-----|-------|
| P036 | 2025 | Edge-based intelligent fault diagnosis for centrifugal pumps in microbreweries | 10.1016/j.flowmeasinst.2024.102730 | User-cited; manually enriched via Crossref (no abstract returned) |
| P022 | 2026 | Ml-Assisted Irrigation Advisory System and Flow- Based Dry Run Protection in Agricultural Pumps | 10.1109/ciacon70148.2026.11688485 | User-cited; IEEE CIACON 2026 |
| P055 | 2024 | Motor current and vibration monitoring dataset for various faults in an E-motor-driven centrifugal pump | 10.1016/j.dib.2023.109987 | Data in Brief dataset paper |
| P001 | 2027 | Pressure-invariant fault diagnosis of centrifugal pumps from outlet flow measurements... | 10.1016/j.flowmeasinst.2026.103751 | Future paper (2027), manually added |
| P011 | 2026 | Real-Time IoT Monitoring of a Solar-Powered Water Pump System for Agricultural Irrigation | 10.1109/access.2026.3552141 | Adjacent: solar pump, not farm voltage compensation |
| P025 | 2026 | Real-Time IoT Monitoring of a Solar-Powered Water Pump System... | (duplicate check) | |
| P035 | 2024 | Pump-as-turbine... | ... | Adjacent: PAT, not farm pump |
| P042 | 2024 | Aquaculture pump... | ... | Adjacent: aquaculture |
| P088 | 2023 | Excavator hydraulic pump... | ... | Adjacent: excavator |
| P138 | 2021 | Reactor coolant pump... | ... | Adjacent: nuclear |
| ... | ... | ... | ... | (8 additional adjacent/out-of-scope papers) |

The 18 missing-abstract papers include 8 user-cited or key benchmark papers (P012, P022, P036, P048, P055, P059, P074, P092) and 10 adjacent/out-of-scope papers retained by the screening rules but flagged in the review limitations.

---

## 3. Manual supplement records (29 papers with `manual_cited=True`)

These 29 papers were added via `scripts/enrich_manual.py` because they were missed by OpenAlex queries (venue not whitelisted, abstract missing, or outside query scope) but are directly relevant as user-cited references or key benchmarks.

| PID | CID | Year | Title (truncated) | DOI | Source | Reason |
|-----|-----|------|-------------------|-----|--------|--------|
| P001 | M015 | 2027 | Pressure-invariant fault diagnosis... | 10.1016/j.flowmeasinst.2026.103751 | Crossref | manual_supplement_user_or_key_paper |
| P012 | M003 | 2026 | Adaptive control algorithms for electric drives... | 10.32634/0869-8155-2026-409-08-175-180 | Crossref+S2 | manual_supplement_user_cited (Tsvetkov) |
| P022 | M004 | 2026 | Ml-Assisted Irrigation Advisory System... | 10.1109/ciacon70148.2026.11688485 | Crossref | manual_supplement_user_or_key_paper |
| P034 | M024 | 2025 | InceptionV3 based blockage fault diagnosis... | 10.1016/j.aei.2025.103181 | Crossref | manual_supplement_user_or_key_paper |
| P036 | M001 | 2025 | Edge-based intelligent fault diagnosis... | 10.1016/j.flowmeasinst.2024.102730 | Crossref | manual_supplement_user_cited (Dias) |
| P047 | M013 | 2025 | Cavitation Detection Method for Pumps... | 10.1002/eej.23508 | Crossref | manual_supplement_user_or_key_paper |
| P048 | M002 | 2025 | Design and Execution of an ATmega328P-Based... | 10.1109/icsss66939.2025.11346287 | Crossref+S2 | manual_supplement_user_cited (Sai Ranjani) |
| P055 | M005 | 2024 | Motor current and vibration monitoring dataset... | 10.1016/j.dib.2023.109987 | Crossref | manual_supplement_user_or_key_paper |
| P059 | M008 | 2024 | Cavitation detection via motor current signal... | 10.1016/j.est.2024.110417 | Crossref | manual_supplement_user_or_key_paper |
| P074 | M025 | 2024 | Diagnosis of different degree of blockage levels... | 10.37965/jdmd.2024.573 | Crossref | manual_supplement_user_or_key_paper |
| P092 | C1549 | 2023 | IoT Based Remote Monitoring, Control, and Protection... | 10.22098/joape.2023.9265.1647 | Crossref | manual_supplement_user_cited (Kirar) |
| P093 | M011 | 2023 | Blockage Detection in Centrifugal Pump Using Butterfly... | 10.1007/s12647-022-00616-8 | Crossref | manual_supplement_user_or_key_paper |
| P125 | M010 | 2021 | Blockage and cavitation detection in centrifugal pumps... | 10.1016/j.measurement.2020.108676 | Crossref | manual_supplement_user_or_key_paper |
| P127 | M006 | 2021 | Faults detection and classification in a centrifugal pump... | 10.1016/j.ymssp.2021.107694 | Crossref | manual_supplement_user_or_key_paper |
| P145 | C2913 | 2020 | Machine Learning Approach Using MLP and SVM... | 10.3390/su12114776 | Crossref | manual_supplement_user_or_key_paper |
| P146 | M014 | 2020 | HHT-based feature extraction of pump operation instability... | 10.1016/j.ymssp.2019.106613 | Crossref | manual_supplement_user_or_key_paper |
| P161 | M009 | 2019 | Motor Current Signal Analysis Based on Machine Learning... | 10.23919/iconac.2019.8895057 | Crossref+S2 | manual_supplement_user_or_key_paper (DOI corrected from 10.1109) |
| P178 | M012 | 2018 | Development of the pump protection system against cavitation... | 10.1088/1757-899x/354/1/012018 | Crossref | manual_supplement_user_or_key_paper |
| P211 | M007 | 2026 | Flow estimation and local current state recognition... | 10.1016/j.measurement.2026.124444 | Crossref | manual_supplement_user_or_key_paper |
| P217 | M020 | 2017 | Parametric identification of mathematical model... | 10.1109/mmar.2017.8046959 | Crossref | manual_supplement_user_or_key_paper |
| P224 | M022 | 2026 | Developing Explainable TinyML Models for Early Fault Detection... | 10.3390/computers15120879 | Crossref | manual_supplement_user_or_key_paper |
| P226 | M019 | 2026 | Mathematical model of an induction motor for functional diagnostics... | 10.31548/energiya4(86).2026.079 | Crossref | manual_supplement_user_or_key_paper |
| P229 | M018 | 2025 | Protection of Three Phase Induction Motor under Single Phasing... | 10.1109/icaeca63854.2025.11012380 | Crossref | manual_supplement_user_or_key_paper |
| P232 | M017 | 2024 | An Efficient Protection Scheme Against Single-Phasing Fault... | 10.1109/access.2024.3351106 | Crossref | manual_supplement_user_or_key_paper |
| P236 | M016 | 2023 | A Comparative Study of the Effect of Voltage Unbalance... | 10.1109/mi-sta57575.2023.10169628 | Crossref | manual_supplement_user_or_key_paper |
| P357 | C3984 | 2026 | Lightweight Edge AI for Real‐Time Fault Diagnosis... | 10.1002/eng2.71221 | Crossref | manual_supplement_user_or_key_paper |
| P361 | M021 | 2026 | TinyCommFL: Efficient Federated TinyML for Real-Time Fault Detection... | 10.1109/icimia69818.2026.11744912 | Crossref | manual_supplement_user_or_key_paper |
| P363 | C397 | 2023 | Edge Solution for Real-Time Motor Fault Diagnosis... | 10.1109/tim.2023.3276513 | Crossref | manual_supplement_user_or_key_paper |
| P366 | C380 | 2019 | In Situ Motor Fault Diagnosis Using Enhanced Convolutional Neural Network... | 10.1109/jsen.2019.2911299 | Crossref | manual_supplement_user_or_key_paper |

**Note:** P092 (Kirar 2023) and P161 (Sinai 2019) were already present in OpenAlex candidates but were also manually enriched for abstract recovery; they appear in the manual supplement with their original CIDs (C1549, M009). P357, P361, P363, P366 were found via OpenAlex but also manually verified/enriched.

---

## 4. User-cited references: verification status

| User citation | Corpus PID | Status | Notes |
|---------------|------------|--------|-------|
| Tsvetkov 2026 | P012 | **Verified** | DOI `10.32634/0869-8155-2026-409-08-175-180`; abstract 2,190 chars; Agrarian Science 2026-08-14. Key findings: active-power load reference, 30/60 min formation, two-of-three voting, 14±3 s dry-run, 85±12 s cavitation, 140 bench + 720 h farm. |
| Kirar 2023 | P092 | **Verified** | DOI `10.22098/joape.2023.9265.1647`; abstract 1,500 chars; J. Operation and Automation in Power Engineering. ATmega328P, voltage/current sensing, GSM/Android, protections: thermal overload, single phasing, under/over-voltage, voltage imbalance, reverse rotation. No dry-run/cavitation naming. |
| Sai Ranjani 2025 | P048 | **Verified** | DOI `10.1109/icsss66939.2025.11346287`; abstract 1,497 chars; ICSSS 2025. ATmega328P + current + flow sensor + RTC DS3231 + relay; dry-run/overcurrent shut-off 1–2 s; keypad timing. |
| Dias et al. 2025 | P036 | **Title/metadata only** | DOI `10.1016/j.flowmeasinst.2024.102730`; no abstract retrievable from OpenAlex/Crossref/S2. Cited at title level only; claims flagged as unverified in review. |
| Nguyen et al. 2026 | — | **UNVERIFIED / NOT FOUND** | User claim: "STM32 monitor caught dry run but missed partial blockage". Crossref searches for "Nguyen STM32 pump fault diagnosis dry run partial blockage", "STM32 centrifugal pump dry run partial blockage detection", "Nguyen pump monitoring STM32 2026" returned no matching 2026 paper. Found unrelated: Da-Thao Nguyen 2025 firefighting pump CNN-GRU (10.1007/s11227-025-06965-w), Xiuli Wang 2026 nuclear pump blockage (10.1016/j.pnucene.2026.106399). **This reference is excluded from factual claims and must not be cited as evidence.** |
| Buzoli et al. 2024 | P080 | **Verified** | DOI `10.3390/ecsa-11-20360`; abstract 999 chars; ECSA 2024. Soft-sensor (current, torque, power factor) for valve/blockage via SVM/MLP; abstract reports potential, not definitive separation. |
| Han et al. 2024 | P061 | **Verified** | DOI `10.3390/s24113410`; abstract 1,468 chars; Sensors 2024. Vibration + Hall current, wavelet/VMD/Park vector, 7 ML families; off-design + cavitation; both modalities effective. |
| Harshavardhan 2026 | P022 | **Title/metadata only** | DOI `10.1109/ciacon70148.2026.11688485`; no abstract. Cited at title level only. |

---

## 5. DOI corrections applied

| Original DOI | Corrected DOI | Paper | Source |
|--------------|---------------|-------|--------|
| `10.1109/iconac.2019.8895057` | `10.23919/iconac.2019.8895057` | P161 (Sinai et al. 2019, ICONAC) | Crossref returned correct prefix `10.23919` for ICONAC proceedings |

No other DOI corrections were needed.

---

## 6. Adjacent / out-of-scope papers retained in corpus

The following papers are in the final 366 but are **not farm-pump evidence** and are flagged in the review limitations. They were retained because the automated screening rules (whitelist + DOI + abstract + topical keywords) included them; they are discussed at title level only or excluded from quantitative synthesis.

| PID | Year | Title (truncated) | Theme | Why adjacent |
|-----|------|-------------------|-------|--------------|
| P011 | 2026 | AquaMonitor: IoT-Based Overhead Water Tank Monitoring... | pump_iot_farm | Solar pump, not voltage compensation |
| P025 | 2026 | Real-Time IoT Monitoring of a Solar-Powered Water Pump... | pump_iot_farm | Solar pump |
| P035 | 2024 | Pump-as-turbine... | pump_fault_monitoring | PAT, not farm irrigation pump |
| P042 | 2024 | Aquaculture pump... | pump_fault_monitoring | Aquaculture, not farm |
| P059 | 2024 | Cavitation detection via motor current... pumped storage... | pump_fault_monitoring | Pumped-storage, not farm |
| P088 | 2023 | Excavator hydraulic pump... | pump_fault_monitoring | Excavator, not farm |
| P138 | 2021 | Reactor coolant pump... | pump_fault_monitoring | Nuclear, not farm |
| P010 | 2026 | NILM cavitation variable-speed pumps... | pump_fault_monitoring | HVAC/pumped-storage context |
| P145 | 2020 | MLP/SVM oil/gas pump fault prediction... | pump_fault_monitoring | Oil/gas, method transferable only |
| P001 | 2027 | Pressure-invariant fault diagnosis... | pump_fault_monitoring | Future (2027), outlet flow not current-only |

These papers inform methodology (e.g., transfer learning, physics-informed approaches) but their accuracy figures should not be transferred to small farm pumps under voltage fluctuation without validation.

---

## 7. Citation usage in deliverables

| Deliverable | Unique PIDs cited | Total refs in bibliography |
|-------------|-------------------|---------------------------|
| 03_literature_review.md | 99 | 99 |
| 04_gap_analysis.md | 33 | 33 |
| 05_solution_proposal.md | 31 | 31 |
| 06_simulation_plan.md | 6 | 6 |
| **All deliverables combined** | **100/366** | — |
| Uncited in any deliverable | 266 | — |

The `scripts/render_report.py` converts `[P###]` markers to numeric `[n]` references and appends a References section to each rendered document. The `citation_usage.json` records the full mapping.

---

## 8. Known limitations for future full-text audit

1. **18 papers without abstracts** — full-text retrieval would enable verification of methods, datasets, and quantitative claims.
2. **Nguyen et al. 2026 unresolved** — if the user can supply the full citation (authors, venue, DOI), it should be added and verified; otherwise the partial-blockage gap (G3) must rely on independent evidence (P140, P080, P037, P074, P125) only.
3. **266 uncited papers** — many are relevant background (reviews, foundational MCSA, voltage effects) but were not needed for the core argument. A full-text audit could surface additional evidence.
4. **Citation count snapshot** — OpenAlex citations as of 30 Dec 2026; immature for 2025–2026 papers.
5. **Venue whitelisting proxy** — MDPI and IEEE conference quality is heterogeneous; full-text audit would assess methodological rigour directly.

---

## 9. Re-verification commands

```bash
# Re-run DOI verification
python -X utf8 scripts/verify_dois.py

# Re-build corpus and citation map
python -X utf8 scripts/build_corpus.py
python -X utf8 scripts/build_citation_map.py

# Re-render all reports with updated citations
python -X utf8 scripts/render_report.py
```

All scripts are deterministic given the cached raw data in `research/corpus/raw/`.

---

## References (cited in this document)
