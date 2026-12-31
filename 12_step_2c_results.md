# Step 2C | What the measurements can establish

> The external observations below are separate from the planned simulation experiments. See the [combined record and roadmap](13_project_record_and_roadmap.md) for current decisions and the next milestone.

**Decision** — Keep the 400 V Pedrollo F 32/160B for the farm-pump simulation. Keep the 350 V Kirloskar and the NLN-EMP rigs as separate comparison cases. The search found new running-voltage evidence and three-phase fault recordings. It found no independent sessions matching the Pedrollo. The [Level 5 acceptance criteria](09_level_5_plan.md) remain open. No modelling or training has taken place.

## Running voltage

The [Punjab Agricultural University research digest](https://krishikosh.egranth.ac.in/server/api/core/bitstreams/8169af06-7143-4200-bd01-91ec9d75e285/content#page=77) (April 1982, section 4.5, figure 4.6, printed pages 66–67) describes a three-phase 3 HP Kirloskar monoblock driven from an adjustable supply. The listed motor is 350 V delta, 5.5 A and 1,440 rpm. The investigators measured discharge with a V-notch and recorded electrical and speed behaviour as voltage changed.

- The authors report little change in discharge between 400 and 300 V. Below 300 V current increased sharply, reaching 8 A at 190 V. Power factor was 0.70 at 400 V, 0.80 at 350 V and 0.88 at 280 V.
- [Selected numerical observations](research/level5/step2c/kirloskar_voltage.csv) distinguish the current rating from actual measurements. The [local digest](research/level5/step2c/irrigation_digest.pdf) is for source inspection. The scanned rated-flow text appears inconsistent with the plotted units, so it is excluded.
- Use the reported trend to challenge a simple linear current-versus-voltage assumption. The study provides no raw phase waveforms, frequency trace, event timestamps, repeat count or instrument uncertainty in this section. Neither the 300 V turning region nor 8 A is a Pedrollo threshold. Do not fit the target's healthy reference from these figures.

## What the cavitation labels mean

[NLN-EMP version 4](https://doi.org/10.4121/2b61183e-c14f-4131-829b-cc4822c369d0.v4) by Bruinsma, Geertsma, Loendersloot and Tinga is CC0. We used selective archive reads for Motor 4 at 70% speed. The [source workbook](research/level5/NLN/measurement%20overview.xlsx) supplies condition summaries, not hydraulic samples synchronized to the 20 kHz electrical traces. Use its Motor 4 header tolerances of ±5 rpm, ±0.1 bar and ±5 m³/h.

- Keep the original labels for traceability. Use inlet restriction and outlet restriction as the physical scenarios. No suction-pressure waveform, measured NPSH or time of bubble onset is established. The workbook also reports corrupted vibration data for suction condition 2.
- Order 36 has a closed discharge valve, zero flow and 1.7 bar discharge pressure. This is a valuable false-alarm challenge. It cannot supply a dry-run positive example. Order 31 has a zero discharge pressure reading and 25 m³/h of flow. Neither a zero flow reading nor a zero pressure reading proves an empty casing.
- Choose healthy 2 (order 39) as the descriptive reference. The authors flag the initial healthy flow as inconsistent. Keep all trace columns from one condition together. Independent session count is unknown. The other three-phase recordings in Step 2 are from Motor 2 and must remain separate.

### Measured comparison

The [summary](research/level5/step2c/motor4_summary.csv) includes 29 healthy trace columns and five columns per restriction level, 74 total. The 60 source CSVs passed the archive CRC checks. The [trace table](research/level5/step2c/motor4_trace_rms.csv) records the RMS of each complete 15-second channel. We averaged the three current RMS values within each column and took the median across columns per condition. We applied the same calculation to the three voltage taps. Voltage summaries varied by less than 0.13% relative to healthy. This series cannot stand in for a voltage sweep.

| Condition | Flow (m³/h) | Discharge (bar) | Current (A) | Change from healthy |
|---|---:|---:|---:|---:|
| Healthy 2 | 120 | 1.1 | 21.39 | — |
| Inlet 4 | 25 | 0.0 | 14.36 | −32.9% |
| Outlet 5, closed valve | 0 | 1.7 | 14.60 | −31.7% |

The two severe cases differ by only 0.24 A despite different hydraulic states. Use both as confounders in future tests. A low-current rule may detect unloading, but these records do not justify calling it dry run or setting a field threshold.

The [evidence folder](research/level5/step2c/) contains arrays named time_s, i1_A through i3_A and v1_V through v3_V, with member names and checksums in adjacent JSON files. Run **python scripts/audit_step2c.py** from the project root to regenerate the summary from the extracted arrays. Local archives are subsets. The entire 20.8 GB source was not downloaded. Only electrical channel time grids were checked. Hydraulic readings remain condition-level. 

## Dry run and matching machines

- The [Tsvetkov pumping study](https://www.vetpress.ru/jour/article/download/4297/3185#page=1) reports two field dry-running episodes. Only indexed text was available here. Direct PDF retrieval failed. The [household pump study](https://bestijournal.org/index.php/go/article/view/383) reports a power-based classifier with a small test set. Neither search yielded timestamped electrical records tied to verified loss of prime. See [Step 2B](11_step_2b_evidence.md) for the separate low-load power summaries.
- [IIIT Hyderabad's 3.7 kW record](https://doi.org/10.21227/cx2y-2v55) describes real motor current, vibration and temperature. Its metadata does not establish simultaneous supply voltage and differential head. The [Crompton record](https://doi.org/10.21227/1bzr-hq65) describes synthetic data. The [Pedrollo HF50B search hit](https://doi.org/10.6084/m9.figshare.6378302) is a gearbox drawing for a different model. None is eligible for target validation.
- The [DataCite log](research/level5/step2c/search.csv) records twelve targeted dataset queries returning 27 distinct DOI strings. The dc0–dc11 snapshots preserve returned metadata in that order. The search also examined institutional material, manufacturer records and journal pages. This is a bounded search across public records.

## Reuse and next decision

The [latest Oviedo record](https://zenodo.org/records/18500146) still lists CC BY 4.0 and points to the same README (MD5 4ee09dba21beb4748874d9bcc1d07019) specifying CC BY-NC-SA. The [related manuscript](https://zenodo.org/records/18422778) cannot resolve which terms apply to the data. Leave the dataset outside model fitting and public redistribution until the authors clarify. See the [local README](research/level5/18500146/ReadMe_RawData_HysteresisBasedStudyCavitationPump.txt).

Proceed with software compatibility testing independently of validation. For a future measured comparison, obtain matching same-machine nominal, changed-load and changed-voltage sessions plus a separately labelled loss-of-prime transition. Reserve at least one independent session before fitting. A [draft request for existing measurements](research/level5/step2c/data_request.md) is available. No messages have been sent.
