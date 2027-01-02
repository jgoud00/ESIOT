# Pump Guardian | Development handoff

**2 January 2027 · All 11 phases of the [development plan](deliverables/Pump_Guardian_Development_Plan.docx) are closed. The project is simulation only, by decision.**

The research question changed after the small test. See section 2.0 of the [scope](07_simulation_only_scope.md).

| Phase | State | Where |
|---|---|---|
| 1 Benchmark and paper corrections | Complete | [Scoring amendment](docs/scoring_amendment.md) |
| 2 Physical model | Complete, assumed values | [17](17_physical_model.md) |
| 3 Numerical checks | Passed | [18](18_numerical_checks.md) |
| 4 Supervisor | Complete. Missed its 1.5 s goal | [19](19_protection.md) |
| 5 Exported model | Complete. Needs 20 µs steps | [20](20_exported_model.md) |
| 5b Improved protection | 1.5 s goal met. One of the sensor limits failed | [21](21_improvements.md) |
| 6 and 7 Measurements and validation | **Not done, no data. No Level 5 claim** | [Status](docs/measurement_status.md) |
| 8 Fault naming | Better than rules, but a restricted outlet cannot be named | [22](22_diagnosis.md) |
| 9 Messages | Passed | [23](23_messages.md) |
| 10 3D replay | Passed | [25](25_replay.md) |
| 11 Benchmark and release | Benchmark done. Code and results are on GitHub. The paper still needs its authors | [24](24_benchmark.md), [checklist](docs/release_checklist.md) |
| Final checks | Low flow and combined faults passed. Improved rules on the exported model not finished | [26](26_final_checks.md) |

**What is left needs a person:** author names, a licence, and the decision to commit and publish. See the [release checklist](docs/release_checklist.md). To run everything again, use the [rebuild guide](docs/rebuild.md).

Open the [project record](13_project_record_and_roadmap.md) for the complete technical history, evidence, future work and acceptance tests. Use [09](09_level_5_plan.md) to track engineering tasks. The [scope](07_simulation_only_scope.md) and [benchmark](06_simulation_plan.md) preserve the hypotheses and test definitions. The four-week Python-only proposal has been superseded for implementation.

## The original compatibility steps, now done

**First deliverable** — a reproducible compatibility report demonstrating that Python can advance a Windows x64 OpenModelica FMU and that the same inputs produce comparable native and imported behaviour. Do this before investing in a dashboard, datasets of simulated runs or model training.

1. Record the current working directory, interpreter and OS architecture, available disk, compiler location, OpenModelica version and installed Modelica library. Unknown items remain unverified. Existing Python 3.12 research scripts ran successfully. This does not establish an FMU runtime.
2. Establish an isolated simulator environment. Record the exact interpreter, resolved versions, dependencies and hashes. Leave research scripts and Blender's Python independent. Package versions are intentionally undecided until the smoke tests pass.
3. Build a simple switched load first. Export FMI 2.0 Co-Simulation with an explicit solver. Inspect modelDescription.xml and the Windows binary. Verify units, variable direction, numeric types and initial states. A Model Exchange-only file cannot use the proposed stepping loop.
4. Run identical input schedules in native OpenModelica and FMPy. Include start, a recoverable dip, restoration and switch opening. Log step status, input tick, current, power and contact state. Compare timestamps and waveform differences. Verify event order, current decay and resource cleanup on exit.
5. Repeat from a new process in this folder with spaces. Confirm that a missing variable, invalid unit and failed solver step are rejected visibly. If the loader fails, record missing DLLs and bitness before changing software. If traces diverge, check phase definitions, initialization, held input timing and solver tolerances before changing the plant.
6. Repeat with a representative motor coupled to a wet pump. A load-only result is a partial pass. For solver problems reduce the model to the smallest failing connection and record the failure. Do not clip simulated slip or overwrite current to force agreement.
7. Check a virtual CAN send, receive, loss and timeout with both endpoints in the same process. Separately test one local uncompressed GLB with matching Three.js core and addons. No physical bus or microcontroller timing can be inferred.
8. Recreate the tested environment and reproduce one run. Measure disk per simulated minute, wall time per simulated minute and peak memory before committing to the full matrix.

### Compatibility worksheet

Evidence for the finished rows is in the [compatibility report](results/compatibility.md), dated 31 December 2026. Replace a status only with a dated command, input hash, observed result and log location. A blocked viewer need not stop electrical modelling.

| Test | Evidence needed for a pass | State |
|---|---|---|
| Environment | Exact toolchain, interpreter, architecture, dependencies and clean rebuild | Pass |
| FMI export | FMU, metadata check, solver and native source hash | Pass |
| Switched load | Native and FMU overlays with explicit tolerances | Pass at 20 µs, **fail at 200 µs** |
| Coupled plant | Stable wet operation, supply dip and causal contactor response | Pass |
| Repeatability | Second process, actual project path and same schedule | Pass |
| Failure handling | Rejected malformed inputs and retained invalid-run logs | Pass |
| Messaging | Local event round trip and timeout independent of the plant clock | Pass ([23](23_messages.md)) |
| Offline view | Local geometry and trace displayed without network requests | Pass ([25](25_replay.md)) |
| Compute budget | Runtime, RAM, storage and revised feasible run count | Measured: large sets of runs stay on plant.py |

## Preserve these decisions

- **Machine identity** — Pedrollo F 32/160B, 400 V star, 50 Hz. Do not silently revert to the earlier 415 V example or the 2021 selector values. Keep other machines' constants in their own files.
- **Control authority** — One physical plant, one Python simulation clock, one deterministic supervisor issuing contactor requests. The classifier may abstain and cannot independently issue or veto a trip. The alert gateway and viewer have no direct actuator path.
- **Evidence** — Treat high head, a closed discharge valve, restricted suction, air ingestion and loss of prime as distinct scenarios. Preserve unknown labels. Never report synthetic dry-run recall as measured performance.
- **Isolation** — Calibration, development and final evaluation groups must be separate before fitting. Never pool thousands of correlated windows as independent experiments. Keep failed runs and unsuccessful tests in the results.
- **Boundaries** — Simulation only. No operational control of equipment, physical testing or external outreach is part of the current work. The [draft](research/level5/step2c/data_request.md) is unsent.

## Reproduce the existing research checks

Run from the project root in PowerShell with Python 3.12 and the existing audit packages (NumPy, pandas, PyMuPDF and openpyxl). These are real data-audit commands. They regenerate derived CSVs, so use a working copy if you need to preserve local edits to those tables.

```powershell
python -X utf8 scripts/audit_level5_sources.py
python -X utf8 scripts/audit_step2b.py
python -X utf8 scripts/audit_step2c.py
```

| Check | Latest local verification | Outputs and limitations |
|---|---|---|
| Initial audit | Passed, 44 checksum entries match | Curve, QB-80 groups and timing, Motor 2 RMS, CIRA summary. The original coverage table is a separate evidence assessment. |
| Step 2B | Passed, published MD5 values and ZIP integrity checked | 43 starts, 24 drive-cycle CSVs and 24 distinct DOI strings. No executable code from downloaded packages was run. |
| Step 2C | Passed, 41 checksum entries match | 10 Motor 4 conditions, 74 trace columns, 27 distinct DOI strings. Reads the extracted arrays without the full upstream archive. |

All three audits ran in an isolated working copy. The regenerated CSVs matched the project files byte for byte. The checksum lists cover their named files. Step 2B uses the downloaded metadata and ZIP checks. The historical DOI audit was read from disk. No live DOI resolution was repeated in this documentation pass.

### Maintenance rules

- Start with [README](README.md). When a stage changes, update this handoff, the status table in [13](13_project_record_and_roadmap.md) and the relevant boxes in [09](09_level_5_plan.md).
- For reports 03–06 and 08, edit the originals in `report_src/` and regenerate the root copies. The renderer rewrites those five reports and the citation-usage file. Do not renumber citations manually.
- Refresh the offline handbook after changing the project record, evidence notes, plan or handoff. The handbook builder uses the Python Markdown package.

```powershell
python -X utf8 scripts/render_report.py
python -X utf8 scripts/build_handbook.py
```

### Record the next result

Append the milestone and date, what was actually run, machine and dataset IDs, commands, dependency versions, expected and observed values, passed and failed assertions, artifact paths, limitations and the next unresolved decision. If there are no measured results, keep the milestone pending. Do not replace raw records or the underlying research snapshots with generated data.
