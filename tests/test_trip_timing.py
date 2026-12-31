"""Timing rules of the first-trip analysis, and its agreement with the frozen study. Run: python -m pytest tests"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sim"))
from dynamic import CONFIRM, METHODS, WINDOW, held  # noqa: E402
from first_trip import classify, first_trip, paired, reduction  # noqa: E402

RESULTS = ROOT / "results"


def trip(windows, limit=.5):
    """First trip for one run given its 0.2 s window ratios."""
    x = held(np.array(windows, float)[:, None])
    ends = (np.arange(len(x)) + CONFIRM) * WINDOW
    return first_trip(x, ends, limit)[0]


def run(low, n=30):
    """n windows at 1.0, with the given window numbers at the limit."""
    w = np.ones(n)
    w[list(low)] = .5
    return w


def test_value_equal_to_the_limit_trips():
    assert trip(run(range(12, 17))) == pytest.approx(3.4)
    above = run(range(12, 17))
    above[14] = np.nextafter(.5, 1)
    assert np.isnan(trip(above))


def test_interrupted_confirmation_starts_again():
    assert np.isnan(trip(run([12, 13, 14, 15, 17, 18, 19, 20])))
    assert trip(run([12, 13, 14, 15, 17, 18, 19, 20, 21])) == pytest.approx(4.4)


def test_startup_windows_never_count():
    assert trip(run(range(30))) == pytest.approx(3.0)       # low from switch-on: earliest possible trip
    assert np.isnan(trip(run(range(9, 14))))                # oldest window starts at 1.8 s
    assert trip(run(range(10, 15))) == pytest.approx(3.0)   # oldest window starts at 2.0 s


def test_only_the_first_trip_counts():
    assert trip(run([*range(12, 17), *range(22, 27)])) == pytest.approx(3.4)


def test_outcome_boundaries():
    trips = np.array([3.9, 4.0, 4.1, 4.9, 5.0, 5.1, np.nan])
    assert list(classify(trips, 4.0)) == ["early", "early", "spanning", "spanning", "after", "after", "none"]


def test_zero_denominators():
    assert np.isnan(reduction(0, 0)) and np.isnan(reduction(3, 0)) and reduction(0, 24) == 1
    runs = [("healthy", "none"), ("healthy", "none"), ("dry", "after"), ("dry start", "after")]  # nothing goes wrong
    t = pd.DataFrame([(r, r // 2, c, m, o) for m in METHODS for r, (c, o) in enumerate(runs)],
                     columns=["run", "pump", "case", "method", "outcome"])
    p = paired(t)
    assert p.relative_reduction.isna().all() and (p[["diff_points", "lo", "hi"]] == 0).all(axis=None)


# False trips / 4,000, misses / 3,200, early / 2,000, early then credited: development plan, page 2
PLAN = {"fixed current": (2855, 67, 1208, 1173), "adjusted current": (888, 79, 341, 331),
        "fixed power factor": (1560, 61, 562, 548), "adjusted power factor": (24, 62, 11, 11),
        "fixed power": (0, 68, 0, 0), "adjusted power": (0, 60, 0, 0)}


@pytest.fixture(scope="module")
def trips():
    return pd.read_csv(RESULTS / "first_trip.csv")


def test_matches_the_audit(trips):
    for m, want in PLAN.items():
        g = trips[trips.method == m]
        early = (g.case == "dry") & (g.outcome == "early")
        dry = g.case.isin(["dry", "dry start"])
        assert (((g.case == "healthy") & (g.outcome == "false trip")).sum(), (dry & ~g.frozen_trip).sum(),
                early.sum(), (early & g.frozen_trip).sum()) == want, m


def test_exact_runs_reproduce_the_frozen_study():
    exact = pd.read_csv(RESULTS / "exact_runs.csv", index_col="run").rename(columns=lambda c: c.removeprefix("set_"))
    frozen = pd.read_csv(RESULTS / "dynamic_runs.csv")
    limits = pd.read_csv(RESULTS / "limits.csv", index_col="method").limit
    pd.testing.assert_frame_equal(exact[frozen.columns].round(4), frozen, check_exact=True, check_names=False)
    # Why the exact export exists: four decisions flip when the rounded file is rescored
    assert ((exact[METHODS] <= limits) != (frozen[METHODS] <= limits)).to_numpy().sum() == 4


def test_no_trip_before_three_seconds(trips):
    assert trips.trip_s.min() >= 3
    healthy = trips[trips.case == "healthy"]
    assert ((healthy.outcome == "false trip") == healthy.frozen_trip).all()
