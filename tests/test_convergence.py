"""Failure handling and the saved convergence study. Run: python -m pytest tests/test_convergence.py"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sim"))
import verify  # noqa: E402
from plant import nominal  # noqa: E402


def test_a_run_that_blows_up_is_listed_and_the_rest_kept(monkeypatch):
    rows = [nominal(), nominal() | {"j": 1e-9}, nominal()]  # almost no inertia is too stiff for this step
    names, out, failed = verify.attempt(["good", "too stiff", "also good"], rows, .4)
    assert names == ["good", "also good"] and out["I"].shape[1] == 2
    assert [f["case"] for f in failed] == ["too stiff"]


def test_a_missed_event_is_reported(monkeypatch):
    monkeypatch.setitem(verify.CASES, "switched off", {})  # the switch-off never comes
    monkeypatch.setattr(verify, "SECONDS", 1.8)
    _, failed = verify.measure_cases((["switched off"], 2e-4, 2))
    assert failed[0]["reason"] == "the planned event did not happen"


def test_saved_verdicts_follow_from_the_numbers():
    c = pd.read_csv(ROOT / "results/convergence.csv")
    done = c[c.verdict != "pending"]
    assert ((done.change_pct < done.limit_pct) == (done.verdict == "pass")).all()
    limits = done[done.check == "step"].groupby("quantity").limit_pct.unique()
    assert all(limits[k] == [1] for k in ("I", "rpm", "head", "Q")) and all(limits[k] == [2] for k in ("start_peak", "event_peak"))
