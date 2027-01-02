# Rebuild guide

**Simulation only.** Run everything from the project folder. Windows 11, Python 3.12.

## 1. Install

```powershell
python -m pip install -r requirements.txt
```

[requirements.txt](../requirements.txt) lists the versions used here. Two things are optional:

- **OpenModelica 1.27.1 and FMPy**, only for the [exported model](../20_exported_model.md). Its environment has its own [lock file](../requirements-sim.lock).
- **Blender 5.2**, only to draw the pump model again. **Node.js** is needed for one replay test, which is skipped without it.

## 2. Quick check, about 2 minutes

```powershell
python -m pytest tests -q --ignore=tests/test_fmu.py
```

## 3. Rebuild the results

| Command | Time | Writes |
|---|---|---|
| `python sim/dynamic.py calibrate`, then `test` | minutes | `results/rerun/`, to compare with the frozen tables |
| `python sim/first_trip.py` | minutes | `first_trip*.csv` |
| `python sim/scenarios.py cases` | minutes | `physics_*.csv` |
| `python sim/verify.py` | 3 min | `convergence.csv`, `energy_balance.csv` |
| `python sim/protect.py cases`, then `compare` | 10 min | `protection_*.csv` |
| `python sim/protect.py improve` | 7 min | `improved_*.csv` |
| `python sim/train.py data`, then `fit`, `test`, `loop` | 10 min | `diagnosis_*` |
| `python sim/gateway.py` | 2 min | `link_*.csv` |
| `python sim/benchmark.py` | 10 min | `benchmark*.csv` |
| `python sim/low_flow.py` | 1 min | `low_flow*.csv` |
| `python sim/final_checks.py low_flow`, then `combined`, `single` | 8 min | `final_*.csv`, `improved_events.csv` |
| `python sim/export_replay.py` | 2 min | `runs/`, `viewer/data.js` |
| `python sim/figures.py`, then `python paper/build_paper.py` | 1 min | Figures and the paper. Figure 1 is skipped without the TU Graz data |
| `python -X utf8 scripts/build_handbook.py` | seconds | The handbook |

Times are from one PC with 20 processor threads. Most studies use 12 processes. Set `WORKERS` to use fewer.

## 4. What cannot be rebuilt from a public copy

The raw datasets and manuals are not included because of their size and licences. Without them the data audits and Figure 1 cannot run. The derived tables are included.
