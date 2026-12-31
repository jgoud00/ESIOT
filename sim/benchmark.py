"""The wider benchmark: five arms on the same runs, five seeds, each arm switching its own pump. SIMULATION ONLY.

    python sim/benchmark.py    -> benchmark.csv, benchmark_pairs.csv, benchmark_runs.csv

Arms, endpoints and results: 24_benchmark.md
"""
import numpy as np
import pandas as pd

from diagnosis import Diagnoser
from dynamic import OUT, make_pumps, make_runs
from protect import SITE, learn, protect, violations
from scenarios import WORKERS, frozen_limits, pump_row, to_plant

SEEDS, PUMPS, SECONDS = (2001, 2002, 2003, 2004, 2005), 40, 20
ARMS = {"B0 fixed current": ("fixed current", False), "B3 adjusted current": ("adjusted current", False), "B4 adjusted current + advice": ("adjusted current", True),
        "BP fixed power": ("fixed power", False), "BP+ each pump's own power limit": (SITE, False)}
PAIRS = [("B4 adjusted current + advice", "B0 fixed current"), ("B4 adjusted current + advice", "B3 adjusted current"), ("BP fixed power", "B3 adjusted current"), ("BP+ each pump's own power limit", "BP fixed power")]


def main():
    base, runs = [], []
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        pumps = make_pumps(rng, PUMPS)
        d = make_runs(pumps, rng, {"healthy": 4, "dry": 3, "dry start": 1}).assign(seed=seed)
        d["pump"] += len(base)
        base += [pump_row(m) for m in pumps]
        runs.append(d)
    refs = learn(base, WORKERS)
    d = pd.concat([pd.concat(runs).assign(arm=a) for a in ARMS], ignore_index=True)
    specs = [s | {"advised": ARMS[a][1]} for s, a in zip(d[["gain_v", "gain_i", "angle", "noise_seed"]].to_dict("records"), d.arm)]
    methods, all_refs = [ARMS[a][0] for a in d.arm], [refs[p] for p in d.pump]
    _, events, history = protect(to_plant(base, d), specs, all_refs, methods, SECONDS, adviser=Diagnoser())
    bad = violations(history, specs, frozen_limits(), methods, all_refs)
    first = events[events.rule.isin(["R0", "R1", "R2", "R3", "R4"])].groupby("run").first()
    d["command"], d["rule"] = first.t, first.rule
    healthy, dry, start = d.case == "healthy", d.case == "dry", d.case == "dry start"
    d["false_stop"] = np.where(healthy, d.command.notna(), np.nan)
    d["early"] = np.where(dry, d.command <= d.onset, np.nan)
    d["caught"] = np.where(dry, d.command > d.onset, np.where(start, d.command.notna(), np.nan))
    d["late"] = np.where(dry & (d.command > d.onset), d.command - d.onset - d.drain, np.nan)
    d[["seed", "arm", "pump", "case", "flow", "v0", "v1", "dip", "onset", "drain", "rule", "command", "false_stop", "early", "caught", "late"]].round(4).to_csv(OUT / "benchmark_runs.csv", index_label="run")

    row = lambda x: {"healthy_runs": x.false_stop.count(), "false_stop_pct": 100 * x.false_stop.mean(), "dry_runs": x.caught.count(), "caught_pct": 100 * x.caught.mean(), "early_pct": 100 * x.early.mean(),
                     "late_p50": x.late.median(), "late_p95": x.late.quantile(.95), "stopped_by_advice": (x["rule"] == "R4").sum()}
    t = pd.DataFrame([{"arm": a, "seed": s} | row(x) for a in ARMS for s, x in [("all", d[d.arm == a]), *d[d.arm == a].groupby("seed")]])
    t.round(2).to_csv(OUT / "benchmark.csv", index=False)
    rng, pairs = np.random.default_rng(0), []
    pick = rng.integers(len(base), size=(5000, len(base)))  # whole pumps are drawn again
    for a, b in PAIRS:
        for what in ("false_stop", "early", "caught"):
            x, y = (d[d.arm == n].groupby("pump")[what].mean().to_numpy() for n in (a, b))
            gap = 100 * (x - y)
            pairs.append({"arm": a, "against": b, "endpoint": what, "difference_points": gap.mean(), "low": np.quantile(gap[pick].mean(1), .025), "high": np.quantile(gap[pick].mean(1), .975)})
    pd.DataFrame(pairs).round(2).to_csv(OUT / "benchmark_pairs.csv", index=False)
    pd.set_option("display.width", 250, "display.max_columns", 20)
    print(t.round(2).to_string(index=False), pd.DataFrame(pairs).round(2).to_string(index=False), sep="\n")
    print("runs", len(d), "ticks", len(history), "violations", len(bad), bad[:5])


if __name__ == "__main__":
    main()
