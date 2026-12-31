# External data guide

Start with [the project record](../../13_project_record_and_roadmap.md) and [the audit instructions](../../HANDOFF.md). This directory contains public research material and derived tables. No files here are Pump Guardian simulation results.

| Folder or file | What it contains | Appropriate use |
|---|---|---|
| [Pedrollo CSV](pedrollo_curve.csv) and [PDF](pedrollo_F_EN_50Hz.pdf) | Manufacturer data and derived values | Initial target curve. The zero-flow row has no measured shaft power. Preserve blanks. |
| [Coverage](coverage.csv) | Initial Step 2 survey | Read with the Step 2B and Step 2C reports for later acquisitions. |
| [NLN](NLN/) | Motor 2 arrays, workbook, equipment sheets, inner archive index | Secondary rig. The archive inventory includes files that were never downloaded. |
| [23876928](23876928/) | Delton data and raw subset | Use [date groups](qb80_groups.csv). Seven flagged feature windows need explicit treatment. |
| [CIRA](CIRA/) | Industrial plant files | Review [gaps](cira_audit.csv) and locale-specific parsing first. |
| [18500146](18500146/) | Oviedo workbook and documentation | Licence discrepancy remains open. Do not incorporate into the distributable package. |
| [Step 2B](step2b/) | TU Graz and AGH archives, search results, startup and cycle inventories | Separate motor experiments. TU Graz carries noncommercial terms. |
| [Step 2C](step2c/) | Motor 4 arrays, three-phase RMS results, voltage study and search records | Controlled comparisons within the rig. The [request draft](step2c/data_request.md) is unsent. |

## Reading the waveform files

Each NPZ pairs with a JSON sidecar. Read it with NumPy and allow_pickle=False. Arrays are arranged as samples by source column, with a common one-dimensional time_s axis. Each column spans 300,000 samples at 20 kHz. The 15-second records can share a session. Keep group IDs with all derivatives.

- i1_A, i2_A and i3_A are measured current channels. v1_V, v2_V and v3_V are voltage tap channels. Confirm electrical reference before calculating line-to-line or phase power.
- [Motor 2](nln_waveforms.csv) reports per-channel ranges. [Motor 4](step2c/motor4_summary.csv) reports the median of three-channel mean RMS values across columns. See the [trace table](step2c/motor4_trace_rms.csv) for individual values.
- Join the Motor 4 summary to the workbook using setup plus measurement order. Orders repeat across setups. Pressure is discharge pressure. Do not impute synchronized suction pressure or infer simultaneous flow samples from the summary.
- Keep the original sample rate for source checks. Before comparing with the proposed 5 kHz simulated acquisition, design the anti-alias filter and document group delay, resampling and the retained spectrum. Do not resample held RMS data into an artificial AC waveform.

## Provenance and release

Use the original DOI and creator attribution in [10](../../10_reference_pump_and_data.md), [11](../../11_step_2b_evidence.md) and [12](../../12_step_2c_results.md). Record version, downloaded members, licence terms, transformation and independent session count for each new source. Keep archives immutable. The [initial](SHA256SUMS) and [Motor 4](step2c/SHA256SUMS) manifests are scoped to the files listed in each. Step 2B uses separate archive checks. A successful checksum validates file integrity only.

Future matched records should enter a separate versioned directory. Record machine and motor IDs, supply/drive topology, phase order, sensor locations, units, clock synchronization, known errors, load, operating history, event times, severity and allowed use. Deduplicate before fixing splits. Flag missing, unobservable or ambiguous labels. Reserve whole independent runs before fitting. Never turn simulated data into measured truth by renaming a folder.
