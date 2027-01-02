# Reproduction log

**31 December 2026 and 1 January 2027, on the computer that made the results.** Not a check on a second computer. Commands are in the [rebuild guide](../docs/rebuild.md).

| Repeated | Result |
|---|---|
| Frozen study, 8 tables | Identical, and the [archive](../archive/frozen_2026-12-31/README.md) matches its checksums |
| Protection comparison, 2,400 runs | Identical |
| Protection single cases | Identical, except that the contact fault is found 0.2 s later. This is the corrected contact check ([note](../19_protection.md)) |
| Exported model built again from its sources | Difference 0 |
| Exported model: load | 20 µs step passes. The 200 µs step fails its limit with 2.48%, as [reported before](../20_exported_model.md) |
| Exported model: pump | 24 of 24 |
| Exported model: protection | 40 of 40, every trip at the same time |
| Paper and figures | Figures identical |
| Low-flow check | Same table twice |

## Tests

| Where | Result |
|---|---|
| This folder, main Python | 140 passed |
| This folder, exported-model Python | 7 passed |
| A fresh download from GitHub, commit bd41649, 2 January 2027 | 140 passed, all files match the manifest, and the paper builds. The 7 tests of the exported model were not run there, because its build is not published |

Versions: [requirements.txt](../requirements.txt) and [requirements-sim.lock](../requirements-sim.lock). Hashes of the exported models: [compatibility](compatibility.md).
