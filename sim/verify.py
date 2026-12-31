"""Numerical checks of the coupled plant against limits fixed beforehand in 18_numerical_checks.md. SIMULATION ONLY.

    python sim/verify.py    -> results/convergence.csv, results/energy_balance.csv, results/failed_runs.csv
"""
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from scipy.optimize import brentq

import dynamic
from plant import MOTOR, RHO_G, WINDOW, nominal, prepare, run
from scenarios import commission, frozen_limits, pump_row, score, to_plant
from small_test import I_RATED, N_RATED, P_RATED, Motor, head, shaft_power

STEPS = (2e-4, 1e-4, 5e-5)  # s
RATED = {"I": I_RATED, "P": P_RATED, "rpm": N_RATED, "head": 25, "Q": 300, "start_peak": I_RATED, "event_peak": I_RATED}
FAST, SECONDS = 2e-4, 4.0  # one sample per 200 us whatever the step
T = 1.5  # s, when things happen
CASES = {
    "start and run": {}, "start and run, 80% voltage": {"v0": .8, "v1": .8}, "start and run, 115% voltage": {"v0": 1.15, "v1": 1.15},
    "45 Hz": {"freq": 45}, "52 Hz": {"freq": 52}, "start against 15 m static head": {"static": 15}, "dry start": {"prime0": 0},
    "dip to 70%": {"dip_t": T, "dip_v": .7, "dip_len": .3}, "dip to 30%, contactor re-closes": {"dip_t": T, "dip_v": .3, "dip_len": .3},
    "outlet valve 30% closed": {"t_fault": T, "ramp": .2, "valve_closed": .3}, "outlet valve 60% closed": {"t_fault": T, "ramp": .2, "valve_closed": .6},
    "outlet shut": {"t_fault": T, "ramp": .2, "valve_closed": 1}, "suction 80% closed": {"t_fault": T, "ramp": .2, "suction_closed": .8},
    "suction shut": {"t_fault": T, "ramp": .2, "suction_closed": 1}, "water lost": {"t_fault": T, "drain": .3, "prime_left": 0},
    "water lost and back": {"t_fault": T, "drain": .3, "prime_left": 0, "t_recover": 2, "fill": .5}, "phase lost": {"t_lost": T},
    "phase lost and back": {"t_lost": T, "t_found": 2}, "phase missing at start": {"t_lost": 0}, "unbalance 3%": {"unbalance": .03},
    "harmonics": {"h5": .06, "h7": .05}, "jammed": {"t_fault": T, "ramp": .1, "jam": 5}, "worn 20%": {"wear": .2}, "switched off": {"t_off": T},
}
# What must have happened by the end of the run, or it counts as failed
EVENT = {"dip to 30%, contactor re-closes": lambda c: c["closed"].min() == 0 and c["closed"][-1] == 1, "switched off": lambda c: c["closed"][-1] == 0,
         "water lost": lambda c: c["prime"][-1] == 0, "water lost and back": lambda c: c["prime"].min() == 0 and c["prime"][-1] == 1,
         "dip to 70%": lambda c: c["closed"].min() == 1, "phase lost and back": lambda c: c["closed"][-1] == 1}
IDEAL = {"r_source": 0, "x_source": 0, "r_cable": 0, "x_cable": 0, "sump_area": 1e6, "cw": 1e12, "cf": 1e12}


def attempt(names, rows, seconds, **options):
    """Run rows; any that blow up are listed and left out instead of being hidden."""
    failed = []
    while rows:
        try:
            return names, run(rows, seconds, **options), failed
        except FloatingPointError as e:
            failed += [{"case": names[k], "step_us": options.get("dt", 2e-4) * 1e6, "reason": "value not finite"} for k in e.args[1]]
            names, rows = ([x for k, x in enumerate(y) if k not in e.args[1]] for y in (names, rows))
    return [], None, failed


def measure_cases(job):
    """Settled values, peaks and energy balances of some cases at one step and iteration count."""
    names, dt, newton = job
    rows = [nominal() | CASES[n] for n in names]
    names, o, failed = attempt(names, rows, SECONDS, dt=dt, newton=newton, window=FAST)
    out, after = [], slice(round(T / FAST), None)
    settled = slice(-round(WINDOW / FAST), None)
    for n, name in enumerate(names):
        c = {k: v[..., n] for k, v in o.items()}
        row = {"case": name, "step_us": dt * 1e6, "newton": newton}
        if name in EVENT and not EVENT[name]({k: v[round(.1 / FAST):] for k, v in c.items() if v.ndim == 1}):
            failed.append({"case": name, "step_us": dt * 1e6, "reason": "the planned event did not happen"})
        row |= {"I": np.sqrt((c["I_lines"][:, settled]**2).mean(1)).mean()} | {k: c[k][settled].mean() for k in ("P", "rpm", "head", "Q")}
        row |= {"start_peak": c["I_lines"][:, :round(.5 / FAST)].max(), "event_peak": c["I_lines"][:, after].max()}
        lost = sum(c[k] for k in ("cable_loss", "stator_loss", "rotor_loss", "iron_loss", "friction_loss", "brake_loss", "pump_W"))
        work, static = c["P"].sum() * FAST, (nominal() | CASES[name])["static"]
        row |= {"input_J": work, "shaft_residual_J": work - lost.sum() * FAST - c["stored_J"][-1]}
        lift = RHO_G * (static - c["level"]) * c["Q"]
        row |= {"water_work_J": c["hydraulic_W"].sum() * FAST,
                "water_residual_J": (c["hydraulic_W"] - lift - c["pipe_loss_W"]).sum() * FAST - c["water_J"][-1]}
        row |= {"pumped_L": c["Q"].sum() * FAST / 60,
                "volume_residual_L": (nominal()["inflow"] - c["Q"]).sum() * FAST / 60 - c["level"][-1] * nominal()["sump_area"] * 1000}
        if name == "switched off":
            k = round((T + .03) / FAST)  # every pole has broken
            row |= {"coast_from_J": c["stored_J"][k], "coast_residual_J": c["stored_J"][k] - c["stored_J"][-1] - lost[k + 1:].sum() * FAST}
        out.append(row)
    return pd.DataFrame(out), failed


def trip_set():
    rng = np.random.default_rng(500)
    pumps = dynamic.make_pumps(rng, 12)
    return [pump_row(m) for m in pumps], dynamic.make_runs(pumps, rng, {"healthy": 2, "dry": 2, "dry start": 1})


def measure_trips(job):
    """V, I and P in 0.2 s windows for part of the trip-time runs."""
    part, dt = job
    pumps, d = trip_set()
    names, o, failed = attempt([f"trip run {k}" for k in part], to_plant(pumps, d.iloc[part]).to_dict("records"), 11, dt=dt)
    return part, dt, {k: o[k] for k in ("V", "I", "P")}, failed


def frozen_model(dt):
    """The 40 cases of `dynamic.py check` at one step."""
    rng = np.random.default_rng(1)
    pumps = dynamic.make_pumps(rng, 8)
    return dynamic.run_batch((pumps, dynamic.make_runs(pumps, rng, {c: 1 for c in dynamic.CASES})), dt)


def operating_points():
    """Settled plant against separately solved motor and pump/pipe equations."""
    n, rows = nominal(), []
    m = Motor(*(n[k] for k in MOTOR))
    motor = {"no load": {"prime0": 0, "dry": 0}, "rated load": {"prime0": 0, "dry": 1.1}, "rated load, 80% voltage": {"prime0": 0, "dry": 1.1, "v0": .8, "v1": .8},
             "locked": {"t_fault": 0, "ramp": .01, "jam": 60}}
    water = {f"valve {round(100 * x)}% closed, {f} Hz": {"t_fault": 0, "ramp": .01, "valve_closed": x, "freq": f} for x in (0, .3, .6, .9, 1) for f in (45, 50, 52)}
    water |= {"static 5 m": {"static": 5}, "static 15 m": {"static": 15}}
    o = run([n | IDEAL | c for c in (*motor.values(), *water.values())], 4)
    end = {k: o[k][-1] for k in ("I", "P", "rpm", "Q", "head")}

    def add(case, quantity, got, want, limit):
        rows.append({"check": "separate solution", "case": case, "quantity": quantity, "reference": want, "value": got,
                     "change_pct": 100 * abs(got - want) / max(abs(want), .1 * RATED[quantity]), "limit_pct": limit})
    for k, (name, c) in enumerate(motor.items()):
        v = c.get("v0", 1)
        if name == "locked":
            i, power, _ = m.run(v, end["rpm"][k])
        else:
            rpm, i, power, _ = m.settle(v, lambda s: c["dry"] * shaft_power(300, N_RATED) * (s / N_RATED)**3)
            add(name, "rpm", end["rpm"][k], rpm, .1)
        add(name, "I", end["I"][k], i, 1)
        add(name, "P", end["P"][k], power, 1)
    for k, (name, c) in enumerate(water.items(), len(motor)):
        t, s = prepare([n | IDEAL | c]).iloc[0], end["rpm"][k]
        pipe = lambda q: t.static + q * q * (t.k_suction + t.k_pipe + t.k_valve / max(1 - t.valve_closed, 1e-3)**2)
        q = brentq(lambda q: head(q, s) - pipe(q), 0, 400 * s / N_RATED)
        add(name, "Q", end["Q"][k], q, 1)
        add(name, "head", end["head"][k], pipe(q), 1)
    return pd.DataFrame(rows)


def compare(a, b, check, label):
    rows = []
    for name in a.index.intersection(b.index):
        for k, limit in (("I", 1), ("rpm", 1), ("head", 1), ("Q", 1), ("start_peak", 2), ("event_peak", 2)):
            x, y = a.at[name, k], b.at[name, k]
            rows.append({"check": check, "case": name, "quantity": k, "reference": y, "value": x, "detail": label,
                         "change_pct": 100 * abs(x - y) / max(abs(y), .1 * RATED[k]), "limit_pct": limit})
    return rows


def main():
    names = list(CASES)
    jobs = [(names[k::4], 5e-5, 2) for k in range(4)] + [(names[k::2], 1e-4, 2) for k in range(2)] + [(names, 2e-4, 2)] + [(names[k::2], 1e-4, 6) for k in range(2)]
    pumps, d = trip_set()
    split = {5e-5: 4, 1e-4: 2, 2e-4: 1}
    trips = [(p, dt) for dt, n in split.items() for p in np.array_split(np.arange(len(d)), n)]
    with ProcessPoolExecutor(12) as pool:
        cases, trip, old = [pool.submit(measure_cases, j) for j in jobs], [pool.submit(measure_trips, j) for j in trips], [pool.submit(frozen_model, dynamic.DT / k) for k in (4, 1)]
        points = pool.submit(operating_points)
        refs = commission(pumps)
        cases, trip, old, points = [c.result() for c in cases], [x.result() for x in trip], [x.result() for x in old], points.result()
    failed = [f for _, x in cases for f in x] + [f for *_, x in trip for f in x]
    t = pd.concat([x for x, _ in cases])
    at = {(s, n): g.set_index("case") for (s, n), g in t.groupby([t.step_us.round(), "newton"])}
    rows = compare(at[100, 2], at[50, 2], "step", "100 to 50 us") + compare(at[200, 2], at[100, 2], "step, for information", "200 to 100 us")
    rows += compare(at[100, 2], at[100, 6], "iterations", "2 to 6")

    limits, tripped = frozen_limits(), {}
    for dt in STEPS:
        o = {k: np.concatenate([v[k] for p, s, v, _ in sorted((x for x in trip if x[1] == dt), key=lambda x: x[0][0])], axis=1) for k in ("V", "I", "P")}
        tripped[dt] = score(o, d, refs, limits)
    side = lambda x: np.select([x.isna(), x <= d.onset.where(d.case == "dry", 0)], ["none", "before"], "after")
    for a, b, check in ((1e-4, 5e-5, "trip time"), (2e-4, 1e-4, "trip time, for information")):
        for m in limits.index:
            x, y = tripped[a][m].trip, tripped[b][m].trip
            moved = (x - y).abs().fillna(0).max() if (x.isna() == y.isna()).all() else np.inf
            rows.append({"check": check, "case": f"{len(d)} runs", "quantity": m, "reference": 0, "value": moved, "detail": f"largest shift in s; {(side(x) != side(y)).sum()} runs change order",
                         "change_pct": 100 * moved / WINDOW, "limit_pct": 99.9 if (side(x) == side(y)).all() else -1})  # under one decision interval, same order
    for k in ("I", "P"):
        gap = np.abs(old[0][k] - old[1][k]) / RATED[k] * 100
        for label, x in (("first second", gap[:5]), ("after the first second", gap[5:])):
            rows.append({"check": "frozen model, 500 to 125 us", "case": f"40 runs, {label}", "quantity": k, "detail": "largest 0.2 s window, % of rating", "change_pct": x.max(), "limit_pct": 1})
    c = pd.concat([pd.DataFrame(rows), points], ignore_index=True)
    c["verdict"] = np.where(c.change_pct < c.limit_pct, "pass", "fail")
    c.round(5).to_csv(dynamic.OUT / "convergence.csv", index=False)

    e = []
    for name, res, scale in (("electrical and shaft", "shaft_residual_J", "input_J"), ("water", "water_residual_J", "water_work_J"),
                             ("sump volume (L)", "volume_residual_L", "pumped_L"), ("coast-down", "coast_residual_J", "coast_from_J")):
        g = t[(t.newton == 2) & t[scale].notna() & (t[scale] > 1)]  # no balance to test where nothing was pumped or stored
        e.append(pd.DataFrame({"balance": name, "case": g.case, "step_us": g.step_us, "total": g[scale], "residual": g[res], "residual_pct": 100 * (g[res] / g[scale]).abs()}))
    e = pd.concat(e)
    e["limit_pct"], e["verdict"] = 1., np.where(e.residual_pct < 1, "pass", "fail")
    e.round(5).to_csv(dynamic.OUT / "energy_balance.csv", index=False)
    pd.DataFrame(failed, columns=["case", "step_us", "reason"]).to_csv(dynamic.OUT / "failed_runs.csv", index=False)

    pd.set_option("display.width", 220)
    print("runs", sum(len(j[0]) for j in jobs) + len(STEPS) * len(d), "failed", len(failed), failed)
    print(c.groupby(["check", "quantity"], sort=False).agg(tests=("verdict", "size"), worst=("change_pct", "max"), limit=("limit_pct", "min"), fails=("verdict", lambda x: (x == "fail").sum())).round(4).to_string())
    print(e.groupby(["balance", "step_us"], sort=False).agg(tests=("verdict", "size"), worst=("residual_pct", "max"), fails=("verdict", lambda x: (x == "fail").sum())).round(4).to_string())
    print(c[c.verdict == "fail"].to_string(index=False))
    print(e[e.verdict == "fail"].to_string(index=False))


if __name__ == "__main__":
    main()
