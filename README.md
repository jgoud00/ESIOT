# Pump Guardian

**Which electrical signal best detects a dry run when supply voltage is unstable: current, power factor or active power?** This simulation study compares them on the same virtual pumps, with and without adjusting for voltage.

**Status, 2 January 2027: complete as a simulation project. No real pump was tested, and none will be.**

- **Main result:** active power had no false trips in 4,000 healthy runs, against 22% for voltage-adjusted current and 71% for fixed current. All methods caught over 95% of dry runs ([frozen test](16_results.md), [first-trip analysis](docs/scoring_amendment.md)).
- **Protection:** a [supervisor](19_protection.md) that switches the simulated pump. Its [improved version](21_improvements.md) stopped 95% of dry pumps within 1.08 s, missed none of 144 and never stopped a healthy one in 240 runs, all at 100 L/min or more. A site with lower flows must [set its limit there](26_final_checks.md): at 75 to 100 L/min that gave no false stop in 240 runs, against 30 with the usual setting.
- **What failed:** the original idea, voltage-adjusted current with AI advice, caught only 84.5% of dry runs ([benchmark](24_benchmark.md)). Also naming a restricted outlet ([diagnosis](22_diagnosis.md)), finding all currents 30% too high often enough, and noticing a voltage sensor that is 10% wrong ([details](21_improvements.md)).
- **Biggest unknown:** the power a dry pump draws is assumed. A real pump that draws more than its limit when dry would be missed.

The model meets the project's own Level 4 definition. **Level 5, a check against real measurements, is not reached** and was [closed without data](docs/measurement_status.md). A farm study with this same pump offers data on request, not yet asked for. The [paper draft](paper/dry_run_paper.docx) still needs its authors.

## Start here

- [3D replay](viewer/index.html) — open in a browser and watch a dip, a dry run and a lost connection. No network needed.
- [Complete offline handbook](deliverables/Pump_Guardian_Handbook.html) — open in a browser to read the project record, evidence, detailed plan and handoff in one file.
- [Project record and roadmap](13_project_record_and_roadmap.md) — what is done, why it matters, open questions and work through final evaluation.
- [Developer handoff](HANDOFF.md) — the first compatibility tests, audit commands and what to record.
- [Level 5 engineering checklist](09_level_5_plan.md) — active open-source architecture and acceptance criteria.

## What the measurements tell us

The [Pedrollo F 32/160B](research/level5/pedrollo_F_EN_50Hz.pdf) is the target machine. It is a 2.2 kW, 400 V star, three-phase pump. Its [catalogue curve](research/level5/pedrollo_curve.csv) provides a reproducible starting point. Independent measured runs matching this machine remain unavailable.

On a separate Dutch bench, the healthy reference measured 21.39 A. Severe inlet restriction measured 14.36 A and a closed outlet measured 14.60 A. The difference between these hydraulic conditions was only 0.24 A. A fixed undercurrent threshold alone would have little information for naming the cause. Neither case is a verified dry run. See the [condition table](research/level5/step2c/motor4_summary.csv).

## Evidence and decisions

| Document | What to use it for |
|---|---|
| [01 Research protocol](01_research_protocol.md) | Search, screening and limitations of the 366-record corpus |
| [03 Literature review](03_literature_review.md) | Existing approaches and their test conditions |
| [04 Gap analysis](04_gap_analysis.md) | Research questions and proposed contributions |
| [05 Original proposal](05_solution_proposal.md) | Design rationale and potential future hardware |
| [06 Benchmark plan](06_simulation_plan.md) | Scenario design, B0–B5, P1–P6 and statistical analysis |
| [07 Scope](07_simulation_only_scope.md) | Simulation-only boundary, hypotheses and excluded claims |
| [08 Citation verification](08_citation_verification_notes.md) | DOI snapshot, exceptions and unresolved citations |
| [09 Engineering plan](09_level_5_plan.md) | Current implementation sequence and tool responsibilities |
| [10 Reference selection](10_reference_pump_and_data.md) | Datasheets, initial dataset review and provenance |
| [11 Step 2B](11_step_2b_evidence.md) | Additional motor parameters and startup records |
| [12 Step 2C](12_step_2c_results.md) | Voltage tests, restriction measurements and remaining gaps |
| [13 Project record](13_project_record_and_roadmap.md) | Integrated status and future execution plan |
| [14 Novelty check](14_novelty_check.md) | What already exists and what the paper can claim |
| [15 Test protocol](15_test_protocol.md) | Rules, limits and cases fixed before the test |
| [16 Results](16_results.md) | Test results, failures, model checks and how to rerun |
| [17 Physical model](17_physical_model.md) | Coupled three-phase model, fault cases, which assumptions matter, heating |
| [18 Numerical checks](18_numerical_checks.md) | Step size, energy and water balance, with limits fixed beforehand |
| [19 Protection](19_protection.md) | Sensors, rules and states of the supervisor, and what happens when it really switches the pump |
| [20 Exported model](20_exported_model.md) | The same pump solved by OpenModelica, compared with the Python model |
| [21 Improved protection](21_improvements.md) | What was wrong with the supervisor, the fixes and two rounds of tests |
| [22 Diagnosis](22_diagnosis.md) | Naming the fault, and where that fails |
| [23 Messages](23_messages.md) | Alerts over an unreliable link |
| [24 Wider benchmark](24_benchmark.md) | Five methods, five seeds, each switching its own pump |
| [25 Replay](25_replay.md) | What the 3D view shows and how it was checked |
| [Measurement status](docs/measurement_status.md) | Why Phases 6 and 7 have no data |
| [Rebuild guide](docs/rebuild.md) and [release checklist](docs/release_checklist.md) | How to run everything again, and what is left before publishing |
| [Scoring amendment](docs/scoring_amendment.md) | First-trip analysis added after the test |

## Folder guide

**On GitHub:** raw datasets, manufacturer PDFs and paper abstracts are not included because of their size and licences. Links to those files work only in the full local copy, and the data audits need them. Reports 10–12 list the original sources.

- `research/corpus/` holds the literature records, screening decisions, reference IDs and archived DOI results.
- `research/level5/` holds external measurements, source metadata and derived tables. Read [the data guide](research/level5/README.md) before fitting or sharing anything.
- `report_src/` holds the editable sources of the five citation-rendered reports. `scripts/` holds the research pipeline, data audits and documentation tools.
- `configs/` holds every model value with its range and source.
- `sim/` holds the simulation, `results/` its tables and `tests/` the scoring tests. `archive/` holds an untouched copy of the frozen study.
- `deliverables/` holds the offline handbook and development plan. `plant/` holds the OpenModelica model. `viewer/` holds the 3D replay and `runs/` its recorded runs.

The four-week schedule and Python-only physics model in earlier documents are historical. The studies run on the Python model, and the OpenModelica model checks it. The virtual CAN link needs no extra package, and the viewer uses the browser's own WebGL instead of Three.js.
