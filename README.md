# Pump Guardian

**Which electrical signal best detects a dry run when supply voltage is unstable: fixed current, voltage-adjusted current or active power?** This simulation study compares the three on the same virtual pump.

**Current status · 31 December 2026** — A steady-state [small test](sim/small_test.py) is complete: active power separated dry from healthy pumps best, then voltage-adjusted current, then fixed current ([results](results/small_test.csv)). This is exploratory and depends on assumed motor values. The literature review, pump selection and measurement audits through Step 2C are complete. The next task is Step 3, testing OpenModelica and Python compatibility. The time-based simulator, AI, protection logic and viewer have not been built. No Level 4 or Level 5 result is claimed.

## Start here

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

## Folder guide

**On GitHub:** raw datasets, manufacturer PDFs and paper abstracts are not included because of their size and licences. Links to those files work only in the full local copy, and the data audits need them. Reports 10–12 list the original sources.

- `research/corpus/` holds the literature records, screening decisions, reference IDs and archived DOI results.
- `research/level5/` holds external measurements, source metadata and derived tables. Read [the data guide](research/level5/README.md) before fitting or sharing anything.
- `report_src/` holds the editable sources of the five citation-rendered reports. `scripts/` holds the research pipeline, data audits and documentation tools.
- `deliverables/` holds the offline handbook. The planned plant, simulator, viewer and results directories are future work.

The four-week schedule and Python-only physics model in earlier documents are historical. The current plan uses one coupled OpenModelica plant, Python and FMPy for orchestration, scikit-learn for diagnosis, virtual CAN for alerts and Blender with Three.js for offline replay. The ten-week outline is an estimate. Independent validation depends on obtaining matching measurements.
