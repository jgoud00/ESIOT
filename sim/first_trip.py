"""First-trip analysis: score the first stop a real controller would make. SIMULATION ONLY.

    python sim/first_trip.py    about 3 minutes; writes results/first_trip*.csv and results/exact_runs.csv

The frozen scoring ignores trips before water loss and keeps watching the run. A controller cannot do that: its first
trip stops the pump. This replays the same traces and limits, finds the first trip without using the onset, and only
then compares it with the onset. The frozen results are unchanged. Definitions: docs/scoring_amendment.md
"""
import numpy as np
import pandas as pd

from dynamic import BLANK, CONFIRM, METHODS, OUT, WINDOW, bootstrap, experiment, is_dry

PAIRS = (("H1", "adjusted current", "fixed current"), ("H6", "fixed power", "adjusted current"),
         ("H7", "fixed power", "adjusted power factor"))
OUTCOMES = ["early", "spanning", "after", "none"]


def first_trip(x, ends, limit):
    """Time of the first trip per run, NaN if none. x: highest ratio in each window sequence (sequence x run)."""
    armed = ends - CONFIRM * WINDOW >= BLANK - 1e-9
    hit = (x <= limit) & armed[:, None]
    return np.where(hit.any(0), ends[hit.argmax(0)], np.nan)


def classify(trip, onset):
    """early: decided at or before onset. spanning: some evidence predates onset. after: all evidence follows onset."""
    start = trip - CONFIRM * WINDOW
    return np.select([np.isnan(trip), trip <= onset + 1e-9, start < onset - 1e-9], ["none", "early", "spanning"], "after")


def reduction(new, old):
    """Relative reduction, undefined when the comparator has no events."""
    return 1 - new / old if old else np.nan


def decisions(d, traces, ends, limits):
    """One row per run and method."""
    onset = d.onset.where(~d.case.isin(["healthy", "dry start"]), 0)  # a dry start has no water from time 0
    parts = []
    for m in METHODS:
        trip = first_trip(traces[m], ends, limits[m])
        outcome = np.where(d.case == "healthy", np.where(np.isnan(trip), "none", "false trip"), classify(trip, onset))
        parts.append(pd.DataFrame({
            "run": d.index, "pump": d.pump, "case": d.case, "method": m, "onset_s": onset.where(d.case != "healthy"),
            "evidence_start_s": trip - CONFIRM * WINDOW, "trip_s": trip, "outcome": outcome,
            "frozen_ratio": d[m], "frozen_trip": d[m] <= limits[m]}))
    return pd.concat(parts, ignore_index=True)


def summarise(t):
    """Counts per method and case. Delay is first trip minus onset, for trips that are not early."""
    rows = []
    for (m, c), g in t.groupby(["method", "case"], sort=False):
        n = g.outcome.value_counts()
        delay = (g.trip_s - g.onset_s)[g.outcome.isin(["spanning", "after"])]
        rows.append({"method": m, "case": c, "runs": len(g), "pumps": g.pump.nunique(),
                     "false_trips": n.get("false trip", 0)} | {o: n.get(o, 0) for o in OUTCOMES}
                    | {"pumps_with_trip": g.pump[g.trip_s.notna()].nunique(),
                       "early_then_credited": ((g.outcome == "early") & g.frozen_trip).sum(),
                       "frozen_trips": g.frozen_trip.sum(),
                       "delay_median_s": delay.median(), "delay_p95_s": delay.quantile(.95)})
    return pd.DataFrame(rows)


def paired(t):
    """Differences in percentage points (new minus old), with 98.3 % intervals for three comparisons."""
    rows = []
    for name, case, bad in (("false trips", ["healthy"], ["false trip"]), ("early stops before water loss", ["dry"], ["early"]),
                            ("missed dry runs, first trip", ["dry", "dry start"], ["none"]),
                            ("early or missed dry runs", ["dry", "dry start"], ["early", "none"])):
        for h, new, old in PAIRS:
            a, b = (t[(t.method == m) & t.case.isin(case)].set_index("run") for m in (new, old))
            g = pd.DataFrame({"pump": a.pump, "bad": a.outcome.isin(bad).astype(int), "bad2": b.outcome.isin(bad).astype(int), "n": 1})
            lo, hi = bootstrap(g, lambda s: 100 * (s[:, 0] - s[:, 1]) / s[:, 2], tail=2.5 / 3)
            x, y, n = g.bad.sum(), g.bad2.sum(), len(g)
            rows.append([h, name, new, old, x, y, n, 100 * (x - y) / n, lo, hi, reduction(x, y)])
    return pd.DataFrame(rows, columns="id endpoint new old count_new count_old runs diff_points lo hi relative_reduction".split())


def main():
    limits = pd.read_csv(OUT / "limits.csv", index_col="method").limit
    d, traces, ends, _ = experiment("test")
    assert len(d) == 9600 and is_dry(d).sum() == 3200
    t = decisions(d, traces, ends.round(6), limits)
    s, p = summarise(t), paired(t)
    d.rename(columns={"flow": "set_flow", "v0": "set_v0", "v1": "set_v1"}).to_csv(OUT / "exact_runs.csv", index_label="run")
    t.assign(**{c: t[c].round(6) for c in ("evidence_start_s", "trip_s")}).to_csv(OUT / "first_trip.csv", index=False)
    s.to_csv(OUT / "first_trip_summary.csv", index=False)
    p.to_csv(OUT / "first_trip_paired.csv", index=False)
    print(s.round(2).to_string(index=False))
    print(p.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
