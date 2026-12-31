# Compatibility report: exported OpenModelica model

31 December 2026. **Simulation only.** Explanations and limits: [20 Exported model](../20_exported_model.md).

## Setup

| Item | Version |
|---|---|
| System | Windows 11, 64-bit |
| OpenModelica | 1.27.1 (64-bit), from build.openmodelica.org. Installer MD5 matched the published one and its signature was valid |
| Compiler | clang 22.1.4, supplied with OpenModelica |
| Modelica Standard Library | Not used by these models |
| Python | 3.12.10, 64-bit |
| FMPy | 0.3.32, in its own environment. All 29 packages with hashes: [requirements-sim.lock](../requirements-sim.lock) |
| Solver in the unit | CVODE, relative tolerance 1e-6 |

## Files

| File | SHA-256 |
|---|---|
| `plant/SwitchedLoad.mo` | `2002d62df4bac96562d00c515fa00c820cca2e9bd39bec0dc8254a85a52b3064` |
| `plant/PumpGuardian.mo` | `d6cb8c93a656581b1b29136360485f579ac8cb2881108ff1f70165fe91414179` |
| `plant/Native.mo` | `d94a94ba3acf329fc4031835f6b1e2e7ed28a6ae0b1dfcc2d5705b62746189dd` |
| `plant/export.mos` | `9573cb2f5e4a4638e946595988de33bdaa6a5ac71614565c71135b7476855369` |
| `requirements-sim.lock` | `c4f0cf2f5b65d1339876b6da94530d137103bea72f8e26dcc3bf806602aa711e` |
| `plant/build/SwitchedLoad.fmu` | `f290e2266363f1cb4c7f1cd6b11d2c2513c6c2862e795c70eb53c37f5882d483` |
| `plant/build/PumpGuardian.fmu` | `b3425e3c9e1477645bbbbed184a202516cefb0f5d6d4e485225d5a785fbcfb63` |

Each build gives the units a new identity, so the last two hashes change with every build. The results do not.

## Commands

    python -m venv .venv-fmu
    .venv-fmu/Scripts/python -m pip install --require-hashes -r requirements-sim.lock
    python sim/fmu_runner.py build
    .venv-fmu/Scripts/python sim/fmu_check.py load
    .venv-fmu/Scripts/python sim/fmu_check.py pump
    .venv-fmu/Scripts/python sim/fmu_check.py protect
    .venv-fmu/Scripts/python sim/fmu_check.py rebuild
    .venv-fmu/Scripts/python sim/fmu_check.py overlay
    python sim/fmu_check.py plot
    .venv-fmu/Scripts/python -m pytest tests/test_fmu.py

The build looks for OpenModelica through `OPENMODELICAHOME` or its usual folders.

## Verdicts

| Test | Observed | Verdict |
|---|---|---|
| Environment | Locked packages installed in a new empty environment, 7 of 7 tests passed there | Pass |
| Clean rebuild | Largest difference in any recorded value: 0 | Pass |
| FMI export | FMI 2.0 Co-Simulation only, win64, units declared, CVODE | Pass |
| Switched load, 200 µs steps | 2.48% of peak against a 1% limit | **Fail** |
| Switched load, 20 µs steps | 0.0001% of peak | Pass |
| Coupled plant | 24 of 24 cases within limits, including a dip that opens the contactor | Pass |
| Repeatability | Identical in the same process and a new one, from this folder with spaces in its path | Pass |
| Failure handling | Unknown name, wrong type, not a number and wrong unit refused or reported. A failed solve is returned as an invalid run | Pass |
| Protection | 40 of 40 cases match plant.py, no violations of P1, P2 or P4 | Pass |
| Compute | About 1 minute per simulated minute on one core, 122 MB peak memory, 3.8 MB for the build folder | Measured |
| Messaging (virtual CAN) | Done later without FMPy, 30 runs over six links: [23](../23_messages.md) | Pass |
| Offline 3D view | Done later: [25](../25_replay.md) | Pass |

Saved traces need about 2.4 MB per channel for each simulated minute (calculated: 300,000 values of 8 bytes).
