# Pump Guardian | Reference pump and measured data

> The initial coverage table predates the additional motor and restriction datasets. See the [combined record and roadmap](13_project_record_and_roadmap.md) for current decisions and the next milestone.

**Week 1 • Steps 1 and 2 • 30 December 2026**

**Use the Pedrollo F 32/160B at 400 V, 50 Hz as the first simulation reference.** The manufacturer lists agriculture and irrigation for this series and provides curves for the exact three-phase variant. The evidence supports starting a coupled model. **There are zero matched independent experimental runs for this pump in the collected files.** The Level 5 validation criterion remains open. No parameter fitting, AI training, simulator installation or equipment testing was performed.

## 1. Equipment selection

| Candidate | Evidence and decision |
|---|---|
| [Pedrollo F 32/160B, F series 50 Hz](https://www.pedrollo.com/wp-content/uploads/schede-tecniche/EN/F_EN-datasheet_50Hz.pdf) | Selected. Nominal 3 HP class, three-phase current ratings, head table, shaft power, efficiency contours, suction curve and mechanical dimensions in the same publication. |
| [Kirloskar KDS 335++ 65 × 50](https://eshop.kirloskarpumps.com/monobloc-pump-kds-335-3-hp-three-phase-415-volts-size-65-mm-x-50-mm.html) | Stronger fit for an explicitly Indian 415 V scenario. The listing identifies the 3 HP variant, but the [series PDF](https://www.kirloskarpumps.com/kirloskar-pumps/wp-content/uploads/2024/12/KDS_GMC-Three-Phase-Monobloc-Pump.pdf) download returned HTTP 503. Equivalent curve coverage and matched recordings were not established. Keep separate. |
| Grundfos NK 80-250/270 with MG160MA | Strong secondary reference for the Dutch bench. Its 11 kW motor has starting-current, torque and inertia data. Do not scale those constants to the Pedrollo. |
| Delton QB-80, 0.5 HP, 220 V | Closest small-pump fault evidence collected. The rig has three pumps in parallel and lacks recorded three-phase voltage. Use for qualitative hydraulic comparisons. |

### Reference values for model inputs

See the [archived manufacturer sheet](research/level5/pedrollo_F_EN_50Hz.pdf). Page numbers below are PDF pages. Select **F**, not the single-phase Fm, and use **B** throughout.

| Quantity | Value | Basis |
|---|---|---|
| Motor rating, frequency, curve speed | 2.2 kW output, 3 HP, 50 Hz, 2,900 rpm | pp. 2–3. The speed is a curve reference, not a fixed shaft command. |
| Nominal electrical case | 400 V line-to-line RMS, star, 4.9 A listed current | p. 15. The alternative 230 V delta listing is 8.5 A. The catalogue current is not a healthy current at every load. |
| Hydraulic range | 100–400 L/min, head 30.5–18 m, shutoff head 31 m | p. 3, zero suction height. Shutoff is a wet zero-flow point, not loss of prime. |
| Suction and operating limits | Series suction lift up to 7 m, casing pressure limit 10 bar, clean water | p. 1. Available NPSH depends on pressure, elevation, losses and temperature. Do not set suction lift to 7 m by default. |
| Construction | Close coupled, DN50 inlet, DN32 outlet, dimension f = 436 mm, mass 36 kg | pp. 1, 17. The full assembly mass cannot determine rotating inertia. |
| Motor construction | IE3, insulation F, IP55 | pp. 1, 3. Inverter compatibility does not identify the starting arrangement of an actual installation. |

[Machine-readable curve](research/level5/pedrollo_curve.csv) contains eight tabulated head points and seven estimates each for shaft power and NPSH. The audit interpolates the page 3 vector curves against the plot axes, checks plotted head against the printed table within 0.5 m, and leaves uncharted shutoff power and NPSH blank. Reported digits reflect extraction precision. The catalogue cites EN ISO 9906 Grade 3B for performance curves. Instrument uncertainties for an individual machine are unknown.

**First steady operating point** — At 300 L/min (0.005 m³/s), use head 25 m, approximately 2.00 kW shaft input and approximately 2.21 m chart NPSH. At an assumed water density of 998.1 kg/m³ and g = 9.80665 m/s², hydraulic power is about 1.22 kW and inferred pump efficiency about 61%. This is an internal consistency check. Use the curve to set a system resistance giving this operating point, then let the coupled model determine speed and flow.

**Revision control** — The [earlier selector sheet](https://www.strefapartnera.pedrollopolska.pl/file/879/_.pdf) ([local copy](research/level5/F32160B_2021.pdf), 22 December 2021, code 4FN32149B7A) gives 30–17 m over the same range and different motor data. Retain it for comparison only. Do not combine its input power with the newer table to infer power factor.

**Open parameters** — Treat direct-on-line starting and a two-pole squirrel-cage machine as modelling assumptions. The implied reference slip at 2,900 rpm relative to 3,000 rpm is 3.33%. The selected sheet does not establish starting current, locked-rotor torque, stator/rotor circuit parameters, magnetizing inductance, shaft inertia, thermal constants, dry friction or the installation's pipe and source impedance. Keep those fields unknown until sourced or fitted with bounds. A 415 V study on this reference is 1.0375 per unit, not the nominal case.

## 2. Experimental evidence acquired

[Coverage table by machine, operating regime and signal](research/level5/coverage.csv) • [Local file hashes](research/level5/SHA256SUMS) • [Audit script](scripts/audit_level5_sources.py)

### A. Three-phase recordings from NLN-EMP

- **Source** — Bruinsma, Geertsma, Loendersloot and Tinga, [4TU.ResearchData v4](https://doi.org/10.4121/2b61183e-c14f-4131-829b-cc4822c369d0.v4), CC0 dataset. See the [acquisition notes](research/level5/NLN/README.txt), [condition workbook](research/level5/NLN/measurement%20overview.xlsx) and [inner archive inventory](research/level5/NLN/archive_inventory.csv). Treat embedded manufacturer sheets as reference documents.
- **Acquisition** — Used byte ranges on the 20,803,099,256-byte 7z file to inspect both archive indexes. The inventory lists 702 electrical and 575 vibration files. Saved the condition workbook, four equipment PDFs, README and selected six-channel groups. Verified selected members against archive CRCs. The complete archive was not downloaded or verified.
- **Format** — [Local waveforms](research/level5/NLN/) are compressed NumPy arrays with time_s, i1_A through i3_A, v1_V through v3_V. Each column has 300,000 samples at 20 kHz over 15 s. Matching JSON sidecars retain original paths, channel ordering, CSV headers, CRCs and SHA-256 hashes. The six CSV time grids agree within each group. Repeated columns do not establish independent sessions.
- **Use** — [Measured signal ranges](research/level5/nln_waveforms.csv) support checking sampling, RMS and frequency extraction. Voltage tap reference needs confirmation before conversion to line-to-line voltage. Motor 2 has 50%, 75% and 100% speed groups. Motor 4 has a 70% group with suction and discharge cavitation labels. The 11 and 22 kW machine association is inferred from the equipment sheets and observed speeds. Drive topology is unverified. Speed variation cannot substitute for a fixed-frequency voltage sweep.
- **Matched speed comparison** — The 75% healthy group has 30 columns and the 75% inner-race bearing fault (BPFI 3) has six. Both have a 37.47 Hz dominant FFT bin and 1,110 rpm in the workbook. The two flows are 100 and 105 m³/h, with discharge pressures of 0.8 and 0.7 bar (Motor 2 orders 2 and 29). Ten more columns are BPFI 1 at 100% speed, 50 Hz (order 22). Keep this last group separate. These are 46 six-channel trace columns in three conditions, not 46 independent machine runs.
- **Limits** — The spreadsheet gives condition-level speed, flow and discharge pressure. No synchronized suction pressure, shaft torque or dry-run transition was found. Motor 2 order 2 carries a noisy-pressure warning. Motor 4's initial flow readings are flagged, and its final discharge restriction has zero flow. Do not relabel it dry run. Keep these groups together for development only.

### B. Small-pump restrictions and air entrainment

- **Source** — Saunboon, Inkeaw, Sriboonruang and Saedan, [Zenodo 23876928 v1.0.0](https://doi.org/10.5281/zenodo.23876928), CC BY 4.0. [Sensor and label notes](research/level5/23876928/README.md).
- **Acquired** — Complete session metadata and feature table covering 180 recordings on nine dates, 52,777 windows and six labels. Seven windows carry the source outlier flag. Four extracted Pump 2 workbooks cover normal operation, air entrainment, suction restriction and discharge restriction. Each passed the ZIP member CRC check. [Raw timing audit](research/level5/qb80_raw.csv) found lengths of 114.14–121.31 s with increasing timestamps.
- **Limits** — Only vibration is sampled near 5 kHz. Current is a held 100 ms RMS statistic refreshed about every 0.11 s. Flow and pressure update at 20 Hz on separate clocks. The authors identify a wrong scaling factor for P1_Bar. Keep P1_Raw and P2_Raw as counts until calibrated. No voltage waveform, measured torque or continuous speed. Air entrainment is not a confirmed dry run.
- **Grouping** — [Recording assignments](research/level5/qb80_groups.csv) keep every file and its windows on the same date together across pumps. Exploration has 60 recordings, development 45, reserve 45. Isolate all 30 imbalance files because they share one date. All seal leaks occur on Pump 1, which has no healthy recordings. Keep the source split intact. These are proposed secondary-study groups. The reserve is not a sealed test for the farm pump.

### C. Additional records and exclusions

- **CIRA** — Martone and Zazzaro, [Zenodo 18479728](https://doi.org/10.5281/zenodo.18479728), CC BY 4.0. Acquired all eight unit-day CSVs for three 110 kW motor installations and their documentation. [Audit](research/level5/cira_audit.csv) found 144,930 rows, 58,255 missing cells and timestamp gaps up to 172 s. Median spacing is 1 s. One file uses semicolons and decimal commas. Actual pressure and temperature headers end in PV, unlike the README. Use for industrial context only. No current or voltage waveform.
- **Oviedo** — Pardo Vigil and colleagues, [Zenodo 18500146](https://doi.org/10.5281/zenodo.18500146). Inspected the [19-sheet acoustic workbook](research/level5/18500146/FFT_Full_Dataset.xlsx) for a 75 kW pump with ascending and descending inlet-pressure series. The [record metadata](research/level5/18500146.json) specifies CC BY 4.0 while the [authors' file](research/level5/18500146/ReadMe_RawData_HysteresisBasedStudyCavitationPump.txt) specifies CC BY-NC-SA. Exclude from model fitting and redistribution until clarified. The accompanying .m source was inspected as text only. MATLAB is not needed.
- **Search limits** — Screened manufacturer sites, public repositories, research articles and DataCite records. Local query0–3 JSON files preserve dataset searches for titles containing “centrifugal pump”, “dry running” with pump, “dry run” with pump, and “centrifugal pump” with “motor current”. Returned 89, 0, 0 and 8 metadata records respectively, including versions and derivatives. This is a bounded search. Absence of a match here does not prove no such measurements exist.

## 3. Decision and reproducibility

- **Proceed** to the isolated compatibility checks in [the Level 5 plan](09_level_5_plan.md). Use the selected pump for a Level 4 coupled simulation. Use the external rigs as separate experiments and do not pool their absolute current, pressure or fault thresholds.
- **Keep Level 5 open** until there are independent sessions on the same pump with voltage and current, shaft speed, hydraulic flow and differential head under nominal, changed-load and changed-voltage conditions. For a dry-run claim also require measured loss-of-prime onset and the electrical response. Reserve a complete session before fitting. No corpus in this folder meets that combined requirement.
- **Recheck offline** from the project root with `python -X utf8 scripts/audit_level5_sources.py` using Python 3.12, PyMuPDF, pandas and NumPy. The script verifies the source snapshots and regenerates curve, group, timing, RMS and CIRA tables. The coverage matrix is a separate evidence assessment. Individual Zenodo downloads were checked against published MD5 values. Extracted archive subsets use member CRCs. Keep these local reference files out of a public release until source-specific redistribution conditions are reviewed.
