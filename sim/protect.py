"""Closed-loop protection: plant -> sensors -> supervisor -> contactor -> plant. SIMULATION ONLY.

    python sim/protect.py cases     one pump, every fault and sensor fault -> protection_cases.csv, protection_events.csv
    python sim/protect.py compare   six methods on 400 matched runs -> protection_methods.csv, protection_runs.csv
    python sim/protect.py improve   Phase 5b: the improved rules against the Phase 4 rules on new pumps -> improved_*.csv
    python sim/protect.py traces    a dip with recovery, and the same dip followed by water loss -> protection_traces.png

Rules, limits set beforehand and results: 19_protection.md
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from types import SimpleNamespace

import numpy as np
import pandas as pd

from acquisition import RULES, Sensors, read
from diagnosis import HISTORY as HISTORY_8, SIGNALS as SEEN, features, signals
from dynamic import METHODS, OUT, REF_V, SIGNALS, make_pumps, make_runs
from plant import DT, NEVER, WINDOW, nominal, prepare, run
from scenarios import WORKERS, commission, frozen_limits, pump_row, to_plant
from small_test import P_RATED, V_RATED
from supervisor import LATCHED, ON, Supervisor, ticks

IDEAL = {"gain_v": 1., "gain_i": 1., "angle": 0., "noise_seed": 0}
METHOD = "fixed power"
SITE = "commissioned power"  # Phase 5b: the pump's own limit, a short wait after a dip, and two slow sensor checks
HISTORY = ["run", "t", "before", "state", "on", "bad", "ratio", "v", "v_low", "i_max", "contact", "misfit", "sum"]


def motor_terms(v, power):
    """Reactive power of a motor: magnetising part, its saturation, and leakage, which follows the current squared."""
    return np.stack([v**2, v**4, v**8, (power / v)**2], -1)


def learn(pump_rows, workers=1, low_flow=RULES["low_flow"]):
    """Phase 5b commissioning. Beside the healthy signals: power at the lowest normal flow, and the reactive power of the motor."""
    refs, flows = commission(pump_rows, workers), (low_flow, 200, 300)
    rows = [r | {"wear": 0., "flow": f, "v0": v, "v1": v, "tw0": 20., "tf0": 20.} for r in pump_rows for f in flows for v in REF_V]
    o = run(rows, 2, workers=workers)
    v, i, power = (o[k][-1].reshape(len(refs), len(flows), -1) for k in ("V", "I", "P"))
    v = v / V_RATED
    q = np.sqrt(np.maximum((3 * v * V_RATED * i)**2 - power**2, 0))
    return [r | {"low": np.polyfit(v[n, 0], power[n, 0], 2), "motor": np.linalg.lstsq(motor_terms(v[n].ravel(), power[n].ravel() / P_RATED), q[n].ravel(), rcond=None)[0]}
            for n, r in enumerate(refs)]


def limit_of(method, ref, limits):
    if method != SITE:
        return limits[method]
    return RULES["below_low_flow"] * np.polyval(ref["low"], 1.) / np.polyval(ref["P"], 1.)


def ratios(seen, refs, methods):
    """The chosen signal of each run, relative to that pump's healthy value."""
    pu, out = np.clip(seen["v"], REF_V[0], 1.15), np.empty(len(methods))
    for n, m in enumerate(methods):
        kind, name = m.split(" ", 1)
        key = SIGNALS[name]  # "commissioned" compares with the healthy value at rated voltage, as "fixed" does
        out[n] = seen[key][n] / np.polyval(refs[n][key], pu[n] if kind == "adjusted" else 1.)
    return out


class Loop:
    """The plant calls this after every window. It keeps the contact times and every tick for the property checks."""

    def __init__(self, specs, refs, methods, limits, links=None, adviser=None):
        self.links, self.adviser, self.past = links, adviser, []  # Phase 9: (reporter, gateway) per run; Phase 8: names the fault
        self.specs, self.sensors, self.refs, self.methods = specs, Sensors(specs), refs, methods
        self.sup = [Supervisor(limit_of(m, ref, limits), RULES["restart_s"] if m == SITE else RULES["start_s"]) for m, ref in zip(methods, refs)]
        self.ticks, self.contacts = [], []

    def __call__(self, k, wave):
        x = self.sensors.sample(k, wave[:6])
        seen, contact = read(x), wave[6].mean(0)
        ratio, ask = ratios(seen, self.refs, self.methods), np.zeros(len(self.sup), bool)
        if self.adviser:
            now = np.array([signals(seen, ref, n) if c >= 1 else [np.nan] * len(SEEN) for n, (ref, c) in enumerate(zip(self.refs, contact))])
            self.past = [*self.past, now][-HISTORY_8:]
            named = features(np.array(self.past).transpose(0, 2, 1)).T if len(self.past) == HISTORY_8 else None
        for n, (s, spec) in enumerate(zip(self.sup, self.specs)):
            c = contact[n]
            if spec.get("fault") == "contact" and (k + 1) * WINDOW > spec["t_sensor"]:
                c = spec["size"]
            before, misfit = s.state, np.nan
            if self.methods[n] == SITE and REF_V[0] <= seen["v"][n] <= REF_V[-1]:  # only where the motor was learned
                expected = motor_terms(max(seen["v"][n], .1), seen["P"][n] / P_RATED) @ self.refs[n]["motor"]
                misfit = seen["Q"][n] / max(expected, 1.) - 1
            r = SimpleNamespace(**{key: seen[key][n] for key in ("bad", "v", "v_low", "unbalance", "backwards")},
                                lines=seen["lines"][:, n], ratio=ratio[n], contact=c, misfit=misfit, sums=seen["sums"][:, n])
            t = k * WINDOW
            reporter, gateway = self.links[n] if self.links else (None, None)
            advice, press = spec.get("advice"), spec.get("t_reset", NEVER) <= t
            if self.adviser and named is not None and spec.get("advised", True) and s.closed_for >= s.wait:  # a start is not judged
                advice = self.adviser(named[n])
            if reporter:
                reporter.commands(s)
                press = press or reporter.reset
            ask[n] = s.tick(r, start=reporter.start if reporter else True, reset=press, advice=advice)
            if reporter:
                reporter.report(s, r, advice)
                gateway.tick()
            self.ticks.append((n, round(t + WINDOW, 6), before, s.state, ask[n], s.bad, r.ratio, r.v, r.v_low, r.lines.max(), c, misfit, r.sums.max()))
        for n, i in zip(*np.nonzero(np.diff(wave[6], axis=0).T)):  # contacts moved
            self.contacts.append((n, round(k * WINDOW + (i + 1) * DT, 6), "contacts closed" if wave[6, i + 1, n] else "contacts apart"))
        for n, i in zip(*np.nonzero((np.diff((wave[7] > 0).astype(int), axis=0) < 0).T)):
            self.contacts.append((n, round(k * WINDOW + (i + 1) * DT, 6), "current stopped"))
        return ask


def part(job):
    rows, specs, refs, methods, limits, seconds, index, adviser = job
    loop = Loop(specs, refs, methods, limits, adviser=adviser)
    out = run(rows, seconds, control=loop)
    events = [{"run": index[n], **e} for n, s in enumerate(loop.sup) for e in s.log]
    events += [{"run": index[n], "t": t, "reason": what} for n, t, what in loop.contacts]
    history = pd.DataFrame(loop.ticks, columns=HISTORY)
    history["run"] = np.asarray(index)[history.run]
    return out, events, history


def protect(rows, specs, refs, methods, seconds, workers=WORKERS, adviser=None):
    """Every run with its own sensors and supervisor. Returns plant channels, event table and tick table."""
    rows, limits = prepare(rows), frozen_limits()
    jobs = [(rows.iloc[k], [specs[n] for n in k], [refs[n] for n in k], [methods[n] for n in k], limits, seconds, k, adviser)
            for k in np.array_split(np.arange(len(rows)), min(workers, len(rows)))]
    if workers == 1:
        parts = [part(j) for j in jobs]
    else:
        with ProcessPoolExecutor(workers) as pool:
            parts = list(pool.map(part, jobs))
    out = {c: x if c == "t" else np.concatenate([o[c] for o, *_ in parts], axis=-1) for c, x in parts[0][0].items()}
    events = pd.DataFrame([e for _, ev, _ in parts for e in ev], columns=["run", "t", "from", "to", "rule", "reason"])
    return out, events.sort_values(["run", "t"], kind="stable", ignore_index=True), pd.concat([h for *_, h in parts], ignore_index=True)


def violations(history, specs, limits, methods, refs=None):
    """P1, P2 and P4 on every tick, worked out from the readings and not from the supervisor's own timers."""
    out = []
    for n, h in history.groupby("run"):
        was_on = h.before.isin(ON)
        out += [("P1", n, t) for t in h.t[was_on & (h.bad != "") & (h.on | (h.state != "SENSOR_FAULT"))]]
        left = h.before.isin(LATCHED) & (h.state != h.before)
        press = specs[n].get("t_reset", NEVER)
        out += [("P2", n, t) for t in h.t[left] if abs(t - WINDOW - press) >= WINDOW]
        streak, closed, limit = 0, 0, limit_of(methods[n], refs[n] if refs else None, limits)
        for t, before, on, contact, v, low, ratio in zip(h.t, h.before, h.on, h.contact, h.v, h.v_low, h.ratio):
            closed = closed + 1 if contact >= 1 and before in ON else 0
            qualifies = (closed > ticks(RULES["start_s"]) and low >= RULES["under_v"] and v <= RULES["over_v"] and ratio <= limit)
            streak = streak + 1 if qualifies else 0
            if on and streak * WINDOW > RULES["confirm_s"] + WINDOW + 1e-9:
                out.append(("P4", n, t))
    return out


# ---------------------------------------------------------------- one pump, every fault

T = 6.  # s, when things go wrong
CASES = {
    "healthy": {}, "dip to 65% for 0.6 s": {"dip_t": T, "dip_v": .65, "dip_len": .6}, "dip to 40% for 0.9 s, contactor opens": {"dip_t": T, "dip_v": .4, "dip_len": .9},
    "dip, then water lost": {"dip_t": T, "dip_v": .65, "dip_len": .6, "t_fault": T + 1.4, "prime_left": 0}, "water lost for good": {"t_fault": T, "prime_left": 0},
    "water lost, back during the wait": {"t_fault": T, "prime_left": 0, "t_recover": T + 3}, "dry start": {"prime0": 0}, "outlet shut": {"t_fault": T, "ramp": .2, "valve_closed": 1},
    "outlet valve 60% closed": {"t_fault": T, "ramp": .2, "valve_closed": .6},
    "jammed while running": {"t_fault": T, "ramp": .1, "jam": 5}, "jammed at the start": {"t_fault": 0, "ramp": .01, "jam": 5}, "phase lost": {"t_lost": T}, "phase missing at the start": {"t_lost": 0},
    "phase lost after the voltage sensors": {"t_lost": T, "lost_at_supply": 0}, "unbalance 6%": {"unbalance": .06}, "unbalance 3%": {"unbalance": .03}, "harmonics at the EN 50160 limit": {"h5": .06, "h7": .05},
    "voltage 70% for 5 s": {"dip_t": T, "dip_v": .7, "dip_len": 5}, "voltage 125%": {"t_step": T, "v1": 1.25}, "supply gone for 3 s": {"dip_t": T, "dip_v": 0, "dip_len": 3},
    "contactor needs 85%, supply 80%": {"v0": .8, "v1": .8, "pickup": .85}, "jam on a weak supply": {"t_fault": T, "ramp": .1, "jam": 5, "v0": .8, "v1": .8, "r_source": .6, "x_source": .5},
}
SENSOR_CASES = {f"{what}: {fault}" + (f" {size:g}" if size is not None else ""): {"fault": fault, "channels": ch, "size": size, "t_sensor": T + .07}
                for what, fault, ch, size in (
    ("one voltage", "missing", [0], None), ("one current", "missing", [4], None), ("one voltage", "zero", [2], None), ("one current", "zero", [3], None),
    ("all currents", "zero", [3, 4, 5], None), ("all voltages", "zero", [0, 1, 2], None), ("one voltage", "stuck", [1], None), ("one current", "stuck", [5], None),
    ("all channels", "stuck", [0, 1, 2, 3, 4, 5], None), ("one current", "gain", [3], 1.5), ("one voltage", "gain", [0], .8), ("one current", "gain", [3], 20), ("one current", "noise", [4], .1),
    ("two voltages", "swap", [0, 1], None), ("two currents", "swap", [3, 4], None), ("one current", "gain", [3], 1.05), ("all currents", "gain", [3, 4, 5], 1.3), ("contact feedback", "contact", [], 0.))}
EXPECT = {"healthy": "", "dip to 65% for 0.6 s": "", "dip to 40% for 0.9 s, contactor opens": "", "dip, then water lost": "R3", "water lost for good": "R3", "water lost, back during the wait": "R3", "dry start": "R3",
          "jammed while running": "R2", "jammed at the start": "R2", "phase lost": "R1", "phase missing at the start": "R1", "phase lost after the voltage sensors": "R1", "unbalance 6%": "R1", "unbalance 3%": "",
          "harmonics at the EN 50160 limit": "", "voltage 70% for 5 s": "R1", "voltage 125%": "R1", "supply gone for 3 s": "R1", "contactor needs 85%, supply 80%": "R1", "jam on a weak supply": "R1 R2"}


def onset(name):
    c = CASES.get(name, {})
    return min([c[k] for k in ("t_fault", "t_lost", "dip_t", "t_step") if k in c], default=0) if name in CASES else T + .07


def cases():
    n, limits = nominal(), frozen_limits()
    ref = commission([n])[0]
    names = [*CASES, *SENSOR_CASES]
    rows = [n | CASES.get(c, {}) for c in names]
    specs = [IDEAL | SENSOR_CASES.get(c, {}) | {"noise_seed": k} for k, c in enumerate(names)]
    specs[names.index("water lost for good")]["t_reset"] = 28.05
    # The same plant faults again while a classifier insists on the wrong answer
    lies = [("NORMAL", 1.), ("DRY_RUN", 1.), ("JAM_OR_BLOCKAGE", 1.)]
    copies = [(c, lie) for lie in lies for c in CASES]
    rows += [n | CASES[c] for c, _ in copies]
    specs += [specs[names.index(c)] | {"advice": lie} for c, lie in copies]
    methods = [METHOD] * len(rows)
    out, events, history = protect(rows, specs, [ref] * len(rows), methods, 32)
    bad = violations(history, specs, limits, methods)

    trips = events[events.rule.isin(["R0", "R1", "R2", "R3", "R4"])]
    table = []
    for k, c in enumerate(names):
        e, mine = events[events.run == k], trips[trips.run == k]
        row = {"case": c, "expected": EXPECT.get(c, "R0" if c in SENSOR_CASES else "")}
        if len(mine):
            t = mine.iloc[0]
            stop = e[(e.reason == "current stopped") & (e.t > t.t)].t.min()
            row |= {"rule": t.rule, "reason": t.reason, "event_to_command_s": t.t - onset(c), "command_to_no_current_ms": (stop - t.t) * 1000}
            again = e[(e.reason == "contacts closed") & (e.t > stop)].t.min()
            slow = out["t"][(out["t"] > stop) & ~(out["t"] > again) & (out["rpm"][:, k] < 290)]
            row["no_current_to_10pct_speed_s"] = slow[0] - stop if len(slow) else np.nan  # empty if it restarts first
        row |= {"trips": len(mine), "restarts": e.reason.str.startswith("retry").sum(), "final_state": history[history.run == k].state.iloc[-1]}
        table.append(row)
    d = pd.DataFrame(table)
    # P3: whatever the classifier says, trips by R0-R3 come at the same time, and a healthy pump keeps running
    base = {c: k for k, c in enumerate(names)}
    for j, (c, lie) in enumerate(copies, len(names)):
        a, b = trips[trips.run == base[c]], trips[trips.run == j]
        r4 = b[b.rule == "R4"].t.min()
        a, b = a[a.t < min(r4, 1e9) if r4 == r4 else a.t < 1e9], b[b.t < r4] if r4 == r4 else b
        if list(zip(a.t, a.rule)) != list(zip(b.t, b.rule)) or (EXPECT.get(c) == "" and len(b) + (r4 == r4)):
            bad.append(("P3", j, f"{c} with advice {lie[0]}"))
    d.round(3).to_csv(OUT / "protection_cases.csv", index=False)
    events["case"] = events.run.map(dict(enumerate(names + [f"{c} [advice {lie[0]}]" for c, lie in copies])))
    events.to_csv(OUT / "protection_events.csv", index=False)
    pd.set_option("display.width", 250, "display.max_colwidth", 60)
    print(d.round(3).to_string(index=False))
    r4 = trips[trips.rule == "R4"]
    print("R4 trips:", [(events.case[events.run == k].iloc[0], t) for k, t in zip(r4.run, r4.t)])
    print("runs", len(rows), "ticks", len(history), "violations", bad)


# ---------------------------------------------------------------- six methods

def compare(count_pumps=40, seconds=30, save=True):
    limits, rng = frozen_limits(), np.random.default_rng(600)  # pumps that no earlier study used
    pumps = make_pumps(rng, count_pumps)
    d = make_runs(pumps, rng, {"healthy": 5, "dry": 3, "dry start": 1, "valve shut": 1})
    base = [pump_row(m) for m in pumps]
    refs = commission(base, WORKERS)
    rows, spec = to_plant(base, d), d[["gain_v", "gain_i", "angle", "noise_seed"]].to_dict("records")
    n, count = len(d), len(METHODS)
    methods = [m for m in METHODS for _ in range(n)]
    all_refs, specs = [refs[k] for k in d.pump] * count, spec * count
    out, events, history = protect(pd.concat([rows] * count, ignore_index=True), specs, all_refs, methods, seconds)
    bad = violations(history, specs, limits, methods)

    r = pd.concat([d[["pump", "case", "onset", "drain", "dip", "dip_v", "dip_len"]]] * count, ignore_index=True)
    r["method"] = methods
    trips = events[events.rule.isin(["R0", "R1", "R2", "R3"])]
    by_run = trips.groupby("run")
    r["trips"] = by_run.size().reindex(r.index, fill_value=0)
    r["rule"], r["command"] = by_run.rule.first(), by_run.t.first()
    after = events[events.t >= events.run.map(r.command)]
    r["contacts_apart"] = after[after.reason == "contacts apart"].groupby("run").t.first()
    r["current_stopped"] = after[after.reason == "current stopped"].groupby("run").t.first()
    closed = events[events.reason == "contacts closed"].groupby("run").t.first()
    r["water_gone"] = np.select([r.case == "dry", r.case == "dry start"], [r.onset + r.drain, closed.reindex(r.index)], np.nan)
    r["stops"] = np.where(r.case == "dry", np.where(r.command < r.onset, "early", np.where(r.command.isna(), "missed", "ok")), np.where(r.command.isna(), "none", "trip"))
    r["final_state"] = history.groupby("run").state.last()
    r["pumped_L"] = out["Q"].sum(0) * WINDOW / 60
    if save:
        r.round(4).to_csv(OUT / "protection_runs.csv", index_label="run")

    table = []
    for m, x in r.groupby("method", sort=False):
        healthy, dry, start, shut = (x[x.case == c] for c in ("healthy", "dry", "dry start", "valve shut"))
        good = dry[dry.stops == "ok"]
        late = good.command - good.water_gone
        table.append({"method": m, "healthy_runs": len(healthy), "false_trips": (healthy.stops == "trip").sum(), "false_trips_by_supply_rules": healthy.rule.isin(["R0", "R1", "R2"]).sum(),
                      "healthy_locked_out": (healthy.final_state == "LOCKOUT").sum(), "dry_runs": len(dry), "early": (dry.stops == "early").sum(), "missed": (dry.stops == "missed").sum(),
                      "dry_starts": len(start), "dry_starts_missed": start.command.isna().sum(), "valve_shut_trips": (shut.stops == "trip").sum(),
                      "from_onset_p50": (good.command - good.onset).median(), "from_onset_p95": (good.command - good.onset).quantile(.95),
                      "from_empty_p50": late.median(), "from_empty_p95": late.quantile(.95), "over_2s_from_empty": (late > 2).sum(),
                      "dry_start_from_closing_p95": (start.command - start.water_gone).quantile(.95),
                      "command_to_no_current_ms_p95": ((x.current_stopped - x.command) * 1000).quantile(.95), "water_in_healthy_runs_m3": healthy.pumped_L.sum() / 1000})
    t = pd.DataFrame(table)
    if save:
        t.round(3).to_csv(OUT / "protection_methods.csv", index=False)
    pd.set_option("display.width", 250)
    print(t.set_index("method").T.round(3).to_string())
    print("rules that stopped healthy runs:", r[r.case == "healthy"].groupby(["method", "rule"]).size().to_dict())
    print("runs", len(r), "ticks", len(history), "violations", len(bad), bad[:10])
    x = r[(r.method == METHOD) & (r.case == "dry") & (r.stops == "ok")]
    print(x.assign(late=x.command - x.water_gone).nlargest(8, "late")[["pump", "onset", "drain", "dip", "command", "late"]].round(2).to_string())


# ---------------------------------------------------------------- Phase 5b: improved rules on new pumps

WRONG = {"one current reads 5% high": ([3], 1.05), "all currents read 30% high": ([3, 4, 5], 1.3), "all currents read 20% low": ([3, 4, 5], .8),
         "all voltages read 10% high": ([0, 1, 2], 1.1), "all voltages read 10% low": ([0, 1, 2], .9)}


def improved_set(count_pumps=48, seed=1000):
    """Both sets of rules on the same new runs, then sensor errors that Phase 4 could not find."""
    rng = np.random.default_rng(seed)
    pumps = make_pumps(rng, count_pumps)
    d = make_runs(pumps, rng, {"healthy": 5, "dry": 3, "dry start": 1, "valve shut": 1}).assign(wrong="")
    e = make_runs(pumps, rng, {"healthy": len(WRONG)}).assign(wrong=list(WRONG) * count_pumps)
    f = make_runs(pumps, rng, {"dry": 1}).assign(wrong="all currents read 30% high")
    base = [pump_row(m) for m in pumps]
    refs = learn(base, WORKERS)
    d = pd.concat([d.assign(method=METHOD), d.assign(method=SITE), e.assign(method=SITE), f.assign(method=METHOD), f.assign(method=SITE)], ignore_index=True)
    rows, specs = to_plant(base, d), d[["gain_v", "gain_i", "angle", "noise_seed"]].to_dict("records")
    for s, wrong, case in zip(specs, d.wrong, d.case):
        if wrong:
            s |= {"fault": "gain", "channels": WRONG[wrong][0], "size": WRONG[wrong][1], "t_sensor": 12. if case == "healthy" else 3.}
    return d, pumps, prepare(rows), specs, [refs[k] for k in d.pump]


def improve(count_pumps=48, seconds=26, seed=1000, save=True):  # seed 800 was round 1
    """The Phase 4 rules and the improved ones -> improved_*.csv"""
    limits, (d, pumps, rows, specs, all_refs) = frozen_limits(), improved_set(count_pumps, seed)
    keep_file = (lambda t, name, **k: t.to_csv(OUT / name, **k)) if save else (lambda *a, **k: None)
    # Every single fault of Phase 4 again, on the nominal pump
    n, names = nominal(), [*CASES, *SENSOR_CASES]
    one = learn([n])[0]
    rows = pd.concat([rows, prepare([n | CASES.get(c, {}) for c in names])], ignore_index=True)
    specs += [IDEAL | SENSOR_CASES.get(c, {}) | {"noise_seed": k} for k, c in enumerate(names)]
    methods, all_refs = [*d.method, *[SITE] * len(names)], all_refs + [one] * len(names)
    _, events, history = protect(rows, specs, all_refs, methods, seconds)
    bad = violations(history, specs, limits, methods, all_refs)

    trips = events[events.rule.isin(["R0", "R1", "R2", "R3"])]
    first = trips.groupby("run").first()
    d["dry_load"], d["limit"] = [pumps[k].dry for k in d.pump], [limit_of(m, r, limits) for m, r in zip(methods, all_refs[:len(d)])]
    d["rule"], d["command"], d["reason"] = first.rule, first.t, first.reason
    d["late"] = np.where(d.case == "dry", d.command - d.onset - d.drain, np.nan)
    keep = ["pump", "case", "wrong", "method", "dry_load", "limit", "flow", "v0", "v1", "dip", "dip_t", "dip_v", "dip_len", "onset", "drain", "rule", "command", "reason", "late"]
    keep_file(d[keep].round(4), "improved_runs.csv", index_label="run")
    table = []
    for m in (METHOD, SITE):
        x = d[(d.method == m) & (d.wrong == "")]
        dry, start = x[x.case == "dry"], x[x.case == "dry start"]
        caught = dry[dry.command > dry.onset]
        table.append({"method": m, "healthy_runs": (x.case == "healthy").sum(), "false_trips": x[x.case == "healthy"].command.notna().sum(), "dry_runs": len(dry), "early": (dry.command <= dry.onset).sum(),
                      "missed": dry.command.isna().sum(), "dry_starts": len(start), "dry_starts_missed": start.command.isna().sum(), "late_p50": caught.late.median(), "late_p95": caught.late.quantile(.95),
                      "late_max": caught.late.max(), "over_2s": (caught.late > 2).sum(), "valve_shut_stopped": x[x.case == "valve shut"].command.notna().sum(), "valve_shut_runs": (x.case == "valve shut").sum()})
    t = pd.DataFrame(table)
    keep_file(t.round(3), "improved_methods.csv", index=False)
    found = []
    for (wrong, case, m), x in d[d.wrong != ""].groupby(["wrong", "case", "method"], sort=False):
        since = x.command - (12. if case == "healthy" else x.onset + x.drain)
        found.append({"error": wrong, "pump": case, "method": m, "runs": len(x), "found_as_sensor_fault": (x.rule == "R0").sum(), "stopped_as_dry": (x.rule == "R3").sum(), "not_stopped": x.command.isna().sum(),
                      "stopped_before_the_error": (since < 0).sum() if case == "healthy" else 0, "delay_p50": since.median(), "delay_p95": since.quantile(.95)})
    keep_file(pd.DataFrame(found).round(3), "improved_sensors.csv", index=False)
    single = [{"case": c, "phase_4": EXPECT.get(c, "R0" if c in SENSOR_CASES else ""), "rule": first.rule.get(k, ""), "t": first.t.get(k), "reason": first.reason.get(k, "")} for k, c in enumerate(names, len(d))]
    keep_file(pd.DataFrame(single), "improved_cases.csv", index=False)
    pd.set_option("display.width", 250, "display.max_columns", 30)
    print(t.set_index("method").T.round(3).to_string())
    print(pd.DataFrame(found).round(2).to_string(index=False))
    print(pd.DataFrame(single).to_string(index=False))
    print("runs", len(methods), "ticks", len(history), "violations", len(bad), bad[:10])
    x = d[(d.method == SITE) & (d.wrong == "")]
    print(x[(x.case == "healthy") & x.command.notna() | (x.case == "dry") & ((x.late > 1.5) | x.command.isna())][keep].round(3).to_string())


def traces():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    n = nominal()
    names = ("dip to 65% for 0.6 s", "dip, then water lost")
    out, events, _ = protect([n | CASES[c] for c in names], [IDEAL | {"noise_seed": k} for k in range(2)], commission([n]) * 2, [METHOD] * 2, 28, workers=1)
    fig, ax = plt.subplots(4, 1, figsize=(8, 7.4), sharex=True, layout="constrained")
    for a, (key, label, scale) in zip(ax, (("V", "Supply voltage (V per phase)", 1), ("P", "Power (kW)", 1e-3), ("rpm", "Speed (rpm)", 1), ("Q", "Water flow (L/min)", 1))):
        for k, (name, c, ls) in enumerate((("dip, water stays", "#257de0", "-"), ("same dip, water lost at 7.4 s", "#f47230", "--"))):
            a.plot(out["t"], out[key][:, k] * scale, color=c, ls=ls, lw=1.5, label=name)
        a.set_title(label, loc="left", fontsize=9)
        a.grid(alpha=.2)
        a.spines[["top", "right"]].set_visible(False)
    ax[1].set_ylim(0, 6)
    top = ax[1].get_ylim()[1]
    marks = events[(events.run == 1) & (events.rule == "R3") | (events.run == 1) & events.reason.str.startswith("retry", na=False) | (events.run == 1) & (events.to == "LOCKOUT")]
    for e in marks.itertuples():
        text = "trip" if e.rule == "R3" else "locked out" if e.to == "LOCKOUT" else e.reason
        for a in ax:
            a.axvline(e.t, color="#666666", lw=.7, alpha=.6)
        after = e.to == "LOCKOUT"  # it follows the last trip closely, so its label goes on the other side
        ax[1].text(e.t + (.12 if after else -.12), top * .97, text, rotation=90, ha="left" if after else "right", va="top", fontsize=7.5, color="#444444")
    ax[-1].set_xlabel("Time (s)")
    fig.legend(*ax[0].get_legend_handles_labels(), loc="outside lower center", ncol=2, frameon=False)
    fig.suptitle("Simulation only: the supervisor opens and closes the contactor", fontsize=10)
    fig.savefig(OUT / "protection_traces.png", dpi=160)
    print(events.drop(columns="run").assign(run=events.run)[["run", "t", "from", "to", "rule", "reason"]].to_string(index=False))


if __name__ == "__main__":
    {f.__name__: f for f in (cases, compare, improve, traces)}[sys.argv[1]]()
