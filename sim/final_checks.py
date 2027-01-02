"""The last three checks, with the improved rules unchanged. SIMULATION ONLY. Limits and results: 26_final_checks.md

    python sim/final_checks.py low_flow    limit set at 100 or at 75 L/min -> final_low_flow.csv, final_low_flow_runs.csv
    python sim/final_checks.py combined    two faults at once -> final_combined.csv
    python sim/final_checks.py single      the 40 single cases, for fmu_check.py protect improved -> improved_events.csv
"""
import sys

from protect import *

SUPPLY = ["R0", "R1", "R2", "R3"]
FARM = (75, 100)  # L/min, healthy runs


def first_trips(events, d):
    first = events[events.rule.isin(SUPPLY)].groupby("run").first()
    d["rule"], d["command"], d["reason"] = first.rule, first.t, first.reason
    return d


def low_flow():
    rng = np.random.default_rng(4001)
    pumps = make_pumps(rng, 48)
    d = make_runs(pumps, rng, {"healthy": 5, "dry": 3, "dry start": 1})
    share = (d.flow - 100) / 280
    d["flow"] = np.where(d.case == "healthy", FARM[0] + share * (FARM[1] - FARM[0]), FARM[0] + share * (380 - FARM[0]))
    base, settings = [pump_row(m) for m in pumps], (RULES["low_flow"], FARM[0])
    refs = {s: learn(base, WORKERS, s) for s in settings}
    d = pd.concat([d.assign(limit_set_at=s) for s in settings], ignore_index=True)
    all_refs = [refs[s][p] for s, p in zip(d.limit_set_at, d.pump)]
    specs, methods = d[["gain_v", "gain_i", "angle", "noise_seed"]].to_dict("records"), [SITE] * len(d)
    _, events, history = protect(to_plant(base, d), specs, all_refs, methods, 20)
    bad = violations(history, specs, {}, methods, all_refs)
    first_trips(events, d)
    d["early"] = (d.case == "dry") & (d.command <= d.onset)
    d["late"] = np.where((d.case == "dry") & ~d.early, d.command - d.onset - d.drain, np.nan)
    d["dry_load"] = [pumps[p].dry for p in d.pump]
    d[["limit_set_at", "pump", "case", "dry_load", "flow", "v0", "v1", "dip", "onset", "drain", "rule", "command", "reason", "early", "late"]].round(4).to_csv(OUT / "final_low_flow_runs.csv", index_label="run")
    rows = []
    for s, x in d.groupby("limit_set_at"):
        healthy, dry = x[x.case == "healthy"], x[x.case != "healthy"]
        rows.append({"limit_set_at_L_min": s, "healthy_runs": len(healthy), "healthy_stopped": healthy.command.notna().sum(), "by_sensor_check": (healthy.rule == "R0").sum(),
                     "dry_runs": len(dry), "missed": dry.command.isna().sum(), "stopped_before_water_was_lost": dry.early.sum(), "late_p50": x.late.median(), "late_p95": x.late.quantile(.95)})
    t = pd.DataFrame(rows).round(3)
    t.to_csv(OUT / "final_low_flow.csv", index=False)
    print(t.T.to_string(header=False))
    print(d[d.command.notna() & (d.case == "healthy")].groupby(["limit_set_at", "rule"]).size().to_dict())
    print("runs", len(d), "ticks", len(history), "violations", len(bad), bad[:5])


def high_head(pump, static=20.):
    """The outlet moved up from its normal height, with the same pipe: the flow falls to where the pump can still reach it."""
    from plant import FLOWS, HEADS
    p = prepare([pump]).iloc[0]
    k = p.k_suction + p.k_valve + p.k_pipe
    q = np.linspace(1, 400, 4000)
    return {"static": static, "flow": float(q[np.argmin(np.abs(np.interp(q, FLOWS, HEADS) - static - k * q * q))])}


LOST = {"t_fault": T, "prime_left": 0}
COMBINED = {  # case -> (what happens, what must be done: stop, run, or nothing said)
    "water lost, 3% unbalance": (LOST | {"unbalance": .03}, "stop"), "water lost, worn pump": (LOST | {"wear": .2}, "stop"),
    "water lost, outlet 60% closed": (LOST | {"valve_closed": .6}, "stop"), "water lost just after a dip": (LOST | {"dip_t": T - 1, "dip_v": .5, "dip_len": .8}, "stop"),
    "jam, 3% unbalance": ({"t_fault": T, "ramp": .1, "jam": 5, "unbalance": .03}, "stop"), "phase lost, outlet 60% closed": ({"t_fault": T, "valve_closed": .6, "t_lost": T + 2}, "stop"),
    "3% unbalance and a dip": ({"unbalance": .03, "dip_t": T, "dip_v": .65, "dip_len": .6}, "run"), "worn pump": ({"wear": .2}, "run"), "high static head": ("head", "run"),
    "outlet 40% closed, worn pump": ({"t_fault": T, "valve_closed": .4, "wear": .2}, ""), "suction 60% and outlet 40% closed": ({"t_fault": T, "suction_closed": .6, "valve_closed": .4}, ""),
    "half the water left, outlet 60% closed": ({"t_fault": T, "prime_left": .5, "valve_closed": .6}, ""), "high static head, outlet 40% closed": ("head+", ""),
}


def combined():
    pumps = [pump_row(m) for m in make_pumps(np.random.default_rng(4002), 16)]
    refs = learn(pumps, WORKERS)
    d = pd.DataFrame([(c, v, p) for c in COMBINED for v in (.8, 1., 1.15) for p in range(len(pumps))], columns=["case", "voltage", "pump"])
    change = lambda c, p: high_head(p) | ({"t_fault": T, "valve_closed": .4} if c == "head+" else {}) if isinstance(c, str) else c
    rows = [pumps[p] | change(COMBINED[c][0], pumps[p]) | {"v0": v, "v1": v} for c, v, p in d.itertuples(index=False)]
    specs, methods, all_refs = [IDEAL | {"noise_seed": k} for k in range(len(d))], [SITE] * len(d), [refs[p] for p in d.pump]
    o, events, history = protect(rows, specs, all_refs, methods, 14)
    bad = violations(history, specs, {}, methods, all_refs)
    first_trips(events, d)
    k = round((T + 2) / WINDOW) - 1
    d["flow_at_8s"], d["must"] = o["Q"][k], d.case.map(lambda c: COMBINED[c][1])
    d["stopped"] = d.command.notna()
    d["before_the_fault"] = d.command < T - 1  # a stop before anything went wrong
    t = d.groupby("case", sort=False).agg(must=("must", "first"), runs=("case", "size"), stopped=("stopped", "sum"), before_the_fault=("before_the_fault", "sum"), flow_min=("flow_at_8s", "min"), flow_max=("flow_at_8s", "max"),
                                         rules=("rule", lambda r: " ".join(f"{a}:{n}" for a, n in r.value_counts().items())),
                                         at_80=("stopped", lambda s: int(s[d.voltage[s.index] == .8].sum())), at_100=("stopped", lambda s: int(s[d.voltage[s.index] == 1.].sum())), at_115=("stopped", lambda s: int(s[d.voltage[s.index] == 1.15].sum())))
    t["verdict"] = np.select([t.must == "", (t.must == "stop") & (t.stopped == t.runs) & (t.before_the_fault == 0), (t.must == "run") & (t.stopped == 0)], ["reported", "pass", "pass"], "fail")
    t.round(1).to_csv(OUT / "final_combined.csv")
    pd.set_option("display.width", 250)
    print(t.round(1).to_string())
    print("runs", len(d), "ticks", len(history), "violations", len(bad), bad[:5])


def single():
    n, names = nominal(), [*CASES, *SENSOR_CASES]
    specs = [IDEAL | SENSOR_CASES.get(c, {}) | {"noise_seed": k} | ({"t_reset": 28.05} if c == "water lost for good" else {}) for k, c in enumerate(names)]
    ref = learn([n])[0]
    _, events, history = protect([n | CASES.get(c, {}) for c in names], specs, [ref] * len(names), [SITE] * len(names), 32)
    events.assign(case=events.run.map(dict(enumerate(names)))).to_csv(OUT / "improved_events.csv", index=False)
    print("runs", len(names), "violations", violations(history, specs, {}, [SITE] * len(names), [ref] * len(names)))


if __name__ == "__main__":
    {f.__name__: f for f in (low_flow, combined, single)}[sys.argv[1]]()
