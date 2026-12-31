"""The coupled plant, simplified to the assumptions of sim/dynamic.py, must give the same answers on random runs."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sim"))
import dynamic  # noqa: E402
from plant import run  # noqa: E402
from scenarios import pump_row, to_plant  # noqa: E402
from small_test import I_RATED, P_RATED  # noqa: E402

SAME = {"r_source": 0, "x_source": 0, "r_cable": 0, "x_cable": 0, "suction_loss": 0, "valve_loss": 0, "p_atm": 1e4, "sump_area": 1e9,
        "cw": 1e12, "cf": 1e12, "dropout": 0, "pickup": 0, "t_close": 0}


def test_agrees_with_the_frozen_model(monkeypatch):
    seconds = 8.  # covers every voltage step and fault onset
    monkeypatch.setattr(dynamic.simulate, "__defaults__", (seconds, dynamic.DT, False))
    rng = np.random.default_rng(5)
    pumps = dynamic.make_pumps(rng, 6)
    d = dynamic.make_runs(pumps, rng, {"healthy": 2, "dry": 2, "dry start": 1, "blockage": 1, "valve shut": 1})
    old, new = dynamic.run_batch((pumps, d)), run(to_plant([pump_row(m) for m in pumps], d).assign(**SAME), seconds)
    for k, rated in (("V", 231), ("I", I_RATED), ("P", P_RATED), ("rpm", 2900), ("Q", 300)):
        gap = np.abs(new[k] - old[k])[5:] / rated * 100  # % of rating, after the first second
        print(f"{k}: median {np.median(gap):.3f} %, 99th percentile {np.percentile(gap, 99):.2f} %, largest {gap.max():.2f} %")
        assert np.median(gap) < .5 and np.percentile(gap, 99) < 2, k
