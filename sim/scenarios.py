"""Studies with the coupled plant (sim/plant.py). SIMULATION ONLY.

    python sim/scenarios.py traces       matched healthy and dry-run traces -> results/physics_traces.png
    python sim/scenarios.py cases        each fault against a healthy pump at the same voltage -> physics_cases.csv
    python sim/scenarios.py sensitivity  false and missed trips as each uncertain value changes -> physics_sensitivity.csv
    python sim/scenarios.py efficiency   the frozen test split at the IE3 efficiency -> physics_efficiency.csv
    python sim/scenarios.py heat         heating with each pump's own static head -> physics_heat.csv

Results and limits: 17_physical_model.md
"""
import os
import sys

import numpy as np
import pandas as pd

from dynamic import CONFIRM, METHODS, OUT, REF_V, SETS, SIGNALS, is_dry, held, make_pumps, make_runs, measure
from first_trip import first_trip
from plant import ALPHA_1, MOTOR, NEVER, PARAMETERS, T_REF, WINDOW, motor_row, nominal, run
from small_test import V_RATED, Motor

WORKERS = int(os.environ.get("WORKERS", 12))  # set WORKERS=6 to run two studies side by side
IE3 = .859  # minimum efficiency of a 2.2 kW 2-pole IE3 motor, IEC 60034-30-1


def pump_row(m):
    """Plant parameters of one virtual pump from dynamic.make_pumps."""
    return nominal() | motor_row(m) | {"j": m.j, "dry": m.dry, "static": m.static,
                                       "pipe_m": m.inertance * 9.81 * 60000 * np.pi / 4 * .05**2}


def to_plant(pump_rows, d):
    """The runs of the frozen protocol (dynamic.make_runs) as plant rows."""
    rows = pd.DataFrame([pump_rows[i] for i in d.pump])
    for k in ("flow", "v0", "v1", "t_step", "swing", "period", "phase", "freq", "dip_v", "dip_len", "drain"):
        rows[k] = d[k].to_numpy()
    case = d.case.to_numpy()
    rows["dip_t"] = np.where(d.dip, d.dip_t, NEVER)
    rows["tw0"] = rows["tf0"] = T_REF + (d.warm.to_numpy() - 1) / ALPHA_1
    rows["t_fault"] = np.where(np.isin(case, ["healthy", "dry start"]), NEVER, d.onset)
    rows["prime_left"] = np.where(case == "dry", 0., 1.)
    rows["prime0"] = np.where(case == "dry start", 0., 1.)
    rows["friction"] = np.select([case == "blockage", case == "valve shut"], [4., 400.], 1.)
    return rows


def commission(pump_rows, workers=1):
    """Each pump's healthy signals at 300 L/min, learned on site from the plant itself, as curves against measured voltage."""
    rows = pd.DataFrame(pump_rows).assign(wear=0., flow=300., tw0=T_REF, tf0=T_REF)
    rows = rows.loc[rows.index.repeat(len(REF_V))].assign(v0=np.tile(REF_V, len(rows)))
    o = run(rows.assign(v1=rows.v0), 2, workers=workers)
    v, *seen = (o[k][-1].reshape(-1, len(REF_V)) for k in ("V", *SIGNALS.values()))
    return [{k: np.polyfit(v[n] / V_RATED, x[n], 2) for k, x in zip(SIGNALS.values(), seen)} for n in range(len(v))]


def score(o, d, refs, limits):
    """The frozen limits and sensor errors on plant output: lowest held ratio and first trip for each method."""
    seen = measure(o, d, refs)
    ends = ((np.arange(len(o["V"]) - CONFIRM + 1) + CONFIRM) * WINDOW).round(6)
    armed = ends - CONFIRM * WINDOW >= np.where(d.case == "dry", d.onset, 2.)[:, None] - 1e-9
    out = {}
    for m in METHODS:
        x = held(seen[m])
        out[m] = pd.DataFrame({"ratio": np.where(armed.T, x, np.inf).min(0), "trip": first_trip(x, ends, limits[m])}, index=d.index)
    return out


def frozen_limits():
    return pd.read_csv(OUT / "limits.csv", index_col="method").limit


# ---------------------------------------------------------------- studies

def traces():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    supply = {"v0": 1., "dip_t": 3., "dip_v": .65, "dip_len": .6, "swing": .01, "t_fault": 5.}
    rows = [nominal() | supply | {"t_recover": 9.}, nominal() | supply | {"t_recover": 9., "prime_left": 0.}]
    o = run(rows, 14, window=.02)
    panels = (("V", "Voltage (V per phase)", 1), ("I", "Current (A)", 1), ("P", "Power (kW)", 1e-3), ("torque", "Motor torque (N·m)", 1),
              ("rpm", "Speed (rpm)", 1), ("Q", "Water flow (L/min)", 1), ("delivery_m", "Outlet pressure (m of water)", 1),
              ("winding_C", "Winding (°C)", 1))
    fig, ax = plt.subplots(4, 2, figsize=(9, 8.2), sharex=True, layout="constrained")
    for a, (k, label, scale) in zip(ax.T.flat, panels):
        for n, (name, c, ls) in enumerate((("healthy", "#257de0", "-"), ("water lost at 5 s, back at 9 s", "#f47230", "--"))):
            a.plot(o["t"], o[k][:, n] * scale, color=c, ls=ls, lw=1.5, label=name)
        a.set_title(label, loc="left", fontsize=9)
        a.axvspan(5, 9, color="#666666", alpha=.08, lw=0)
        a.grid(alpha=.2)
        a.spines[["top", "right"]].set_visible(False)
    ax[1, 0].set_ylim(0, 20)
    ax[2, 0].set_ylim(0, 8)
    ax[1, 0].text(.4, 18, "starting peak not shown", fontsize=8, color="#666666", va="top")
    ax[2, 0].text(.4, 7.2, "starting peak not shown", fontsize=8, color="#666666", va="top")
    for a in ax[-1]:
        a.set_xlabel("Time (s)")
    fig.legend(*ax[0, 0].get_legend_handles_labels(), loc="outside lower center", ncol=2, frameon=False)
    fig.suptitle("Simulation only: the same supply, with and without loss of water", fontsize=10)
    fig.savefig(OUT / "physics_traces.png", dpi=160)
    at = lambda t: round(t / .02) - 1
    show = pd.DataFrame({(name, f"{t:g} s"): {k: o[k][at(t), n] for k, *_ in panels}
                         for n, name in enumerate(("healthy", "dry")) for t in (2.9, 8.9, 13.9)})
    print(show.round(2).to_string())


CASES = {"healthy": {}}
CASES |= {f"outlet valve {r}% closed": {"valve_closed": r / 100} for r in (10, 20, 30, 40, 50, 60, 90)}
CASES |= {"outlet shut, pump full": {"valve_closed": 1.}}
CASES |= {f"suction {r}% closed": {"suction_closed": r / 100} for r in (10, 20, 30, 40, 50, 60, 80)}
CASES |= {f"{r}% of water in pump left": {"prime_left": r / 100} for r in (75, 50, 25)}
CASES |= {"dry, central dry load": {"prime_left": 0.}, "dry, dry load 0.1": {"prime_left": 0., "dry": .1}, "dry, dry load 0.5": {"prime_left": 0., "dry": .5},
          "outlet shut, shutoff power 700 W": {"valve_closed": 1., "p0": 700.}, "outlet shut, shutoff power 1340 W": {"valve_closed": 1., "p0": 1340.},
          "braking torque +50%": {"jam": .5}, "jammed": {"jam": 5.}, "worn, 10% leakage": {"wear": .1}, "worn, 20% leakage": {"wear": .2},
          "voltage unbalance 3%": {"unbalance": .03}, "harmonics at EN 50160 limit": {"h5": .06, "h7": .05},
          "phase lost while running": {"t_lost": 2.}, "phase missing at start": {"t_lost": 0.},
          "dry, then refilled": {"prime_left": 0., "t_recover": 4.}}


def cases():
    volts = (.8, .9, 1., 1.1, 1.15)
    rows = [nominal() | {"v0": v, "v1": v, "t_fault": 2.} | c for v in volts for c in CASES.values()]
    o = run(rows, 9, workers=WORKERS)
    d = pd.DataFrame([(v, c) for v in volts for c in CASES], columns=["voltage", "case"])
    for name, x, digits in (("V", o["V"], 1), ("I", o["I"], 3), ("I_highest_line", o["I_lines"].max(0), 3), ("P_W", o["P"], 1), ("power_factor", o["pf"], 4),
                            ("rpm", o["rpm"], 1), ("flow_L_min", o["Q"], 1), ("pump_head_m", o["head"], 2), ("suction_m", o["suction_m"], 2),
                            ("outlet_m", o["delivery_m"], 2), ("spare_suction_head_m", o["npsh_margin"], 2), ("torque_Nm", o["torque"], 3),
                            ("winding_C_after_9s", o["winding_C"], 1)):
        d[name] = x[-1].round(digits)
    healthy = d[d.case == "healthy"].set_index("voltage")
    for k in ("I", "P_W", "power_factor"):
        d[f"{k}_vs_healthy"] = (d[k] / d.voltage.map(healthy[k])).round(4)
    d.to_csv(OUT / "physics_cases.csv", index=False)
    pd.set_option("display.width", 250)
    print(d[d.voltage == 1].drop(columns=["voltage", "V"]).to_string(index=False))


def sensitivity():
    """Change one value at a time for every pump. Runs, noise and the other values stay the same."""
    limits, rng = frozen_limits(), np.random.default_rng(400)  # new pumps, not those of the frozen test
    pumps = make_pumps(rng, 40)
    d = make_runs(pumps, rng, {"healthy": 5, "dry": 3, "dry start": 1, "valve shut": 1})
    base = [pump_row(m) for m in pumps]
    levels, usable = [("base", "", np.nan, base)], {}
    skip = {"unbalance_angle", "tw0", "tf0", "fill", "cw", "cf", "rise", "share", "still"}  # no effect on a 14 s test
    for k, c in PARAMETERS.items():
        for side in ("low", "high"):
            if k in skip or c[side] == c["value"]:
                continue
            rows = [r | {k: c[side]} for r in base]
            if k in MOTOR:  # solve the motor again so that it still meets the nameplate
                fresh = [Motor(**{j: c[side] if j == k else getattr(m, j) for j in MOTOR}) for m in pumps]
                usable[k, side] = np.array([m.ok for m in fresh])
                rows = [r | motor_row(m) if m.ok else r for r, m in zip(rows, fresh)]
            levels.append((k, side, c[side], rows))
    refs = commission([r for *_, rows in levels for r in rows], WORKERS)
    o = run(pd.concat([to_plant(rows, d) for *_, rows in levels], ignore_index=True), 14, workers=WORKERS)
    out, first = [], None
    healthy, dry, shut, mid = (x.to_numpy() for x in (d.case == "healthy", is_dry(d), d.case == "valve shut", d.case == "dry"))
    for n, (k, side, value, _) in enumerate(levels):
        part = {c: o[c][:, n * len(d):(n + 1) * len(d)] for c in ("V", "I", "P")}
        s = score(part, d, refs[n * len(pumps):(n + 1) * len(pumps)], limits)
        first = first or s
        ok = usable.get((k, side), np.ones(len(pumps), bool))[d.pump]
        for m in METHODS:
            trip, was = s[m].ratio <= limits[m], first[m].ratio <= limits[m]
            early = mid & (s[m].trip <= d.onset)
            row = {"parameter": k, "level": side, "value": value, "method": m, "pumps": ok.sum() // (len(d) // len(pumps)),
                   "healthy_runs": (healthy & ok).sum(), "false_trips": (trip & healthy & ok).sum(), "false_trips_base": (was & healthy & ok).sum(),
                   "dry_runs": (dry & ok).sum(), "missed": (~trip & dry & ok).sum(), "missed_base": (~was & dry & ok).sum(),
                   "early_stops": (early & ok).sum(), "valve_shut_trips": (trip & shut & ok).sum(), "valve_shut_trips_base": (was & shut & ok).sum(),
                   "limit": limits[m], "lowest_healthy_ratio": s[m].ratio[healthy & ok].min(), "highest_dry_ratio": s[m].ratio[dry & ok].max()}
            out.append(row)
    t = pd.DataFrame(out)
    t.round(4).to_csv(OUT / "physics_sensitivity.csv", index=False)
    pd.set_option("display.width", 250)
    print(t[t.parameter == "base"].drop(columns=["parameter", "level", "value"]).round(3).to_string(index=False))
    t["change"] = (t.false_trips - t.false_trips_base).abs() + (t.missed - t.missed_base).abs()
    print(t[(t.method == "fixed power") & (t.parameter != "base")].sort_values("change", ascending=False)
          [["parameter", "level", "value", "pumps", "false_trips", "false_trips_base", "missed", "missed_base", "valve_shut_trips", "valve_shut_trips_base",
            "lowest_healthy_ratio", "highest_dry_ratio"]].round(3).to_string(index=False))


def efficiency():
    """The frozen test pumps, split at the IE3 minimum. Uses the saved decisions, so nothing is simulated again."""
    seed, n = SETS["test"]
    eff = pd.Series([m.eff for m in make_pumps(np.random.default_rng(seed), n)])
    t = pd.read_csv(OUT / "first_trip.csv")
    t["group"] = np.where(t.pump.map(eff) >= IE3, "meets IE3 85.9 %", "below IE3 85.9 %")
    rows = []
    for (g, m), x in t.groupby(["group", "method"], sort=False):
        h, f = x[x.case == "healthy"], x[is_dry(x)]
        rows.append({"group": g, "method": m, "pumps": x.pump.nunique(), "false_trip_pct": h.frozen_trip.mean() * 100,
                     "missed_dry_pct": (~f.frozen_trip).mean() * 100, "early_stop_pct": (x[x.case == "dry"].outcome == "early").mean() * 100})
    out = pd.DataFrame(rows)
    out.round(3).to_csv(OUT / "physics_efficiency.csv", index=False)
    print("efficiency of the 400 test motors: %.3f to %.3f, median %.3f" % (eff.min(), eff.max(), eff.median()))
    print(out.pivot(index="method", columns="group").round(2).to_string())


def heat():
    """Hours of heating as in sim/thermal.py, but with settled losses from the coupled plant and each pump's own static head."""
    import thermal
    rng = np.random.default_rng(300)  # the pumps of sim/thermal.py
    pumps = make_pumps(rng, thermal.N_PUMPS)
    for m in pumps:
        thermal.add_heat_path(m, rng)
    base = [pump_row(m) for m in pumps]
    shape = (len(pumps), len(thermal.VOLTS), len(thermal.LOADS), len(thermal.GRID))
    still = {"cw": 1e12, "cf": 1e12}  # hold the temperature while the losses are read
    rows = []
    for shared in (False, True):
        for r in base:
            for v in thermal.VOLTS:
                for target in thermal.LOADS.values():
                    for t in thermal.GRID:
                        rows.append(r | still | {"v0": v, "v1": v, "tw0": t, "tf0": t, "flow": target or 300, "prime0": float(target is not None)}
                                    | ({"static": 10.} if shared else {}))
    o = run(rows, 2, workers=WORKERS)
    copper = o["stator_loss"][-1]
    other = sum(o[k][-1] for k in ("rotor_loss", "iron_loss", "friction_loss"))
    tables = np.stack([o["I"][-1], o["P"][-1], copper, other], -1).reshape(2, *shape, 4)
    end = [thermal.heat(pumps, t, thermal.HOT_DAY)[round(thermal.ON / thermal.DT)] for t in tables]
    out = pd.DataFrame([{"voltage": v, "load": load, "winding_C_median": np.median(end[0][:, a, b]), "winding_C_max": end[0][:, a, b].max(),
                         "over_class_F_pct": (end[0][:, a, b] > thermal.CLASS_F).mean() * 100,
                         "median_with_shared_10m_static": np.median(end[1][:, a, b]), "largest_change_K": np.abs(end[0] - end[1])[:, a, b].max()}
                        for a, v in enumerate(thermal.VOLTS) for b, load in enumerate(thermal.LOADS)])
    out.round(2).to_csv(OUT / "physics_heat.csv", index=False)
    print(out.round(1).to_string(index=False))

    # Seconds matter here, so the winding temperature runs inside the coupled plant
    own = [r | {"cw": m.cw, "cf": m.cf, "still": m.still} for r, m in zip(base, pumps)]
    hot = {"tw0": 100., "tf0": 75.}
    starts, jam = run([r | hot for r in own], 3, workers=WORKERS), run([r | hot | {"t_fault": 1., "ramp": .1, "jam": 5.} for r in own], 25, workers=WORKERS)
    extra = (starts["stator_loss"] - starts["stator_loss"][-1]).sum(0) * WINDOW / np.array([m.cw for m in pumps])
    over = jam["winding_C"] > thermal.CLASS_F
    when = np.where(over.any(0), jam["t"][over.argmax(0)] - 1, np.nan)
    print("one start adds %.1f-%.1f K to the winding (median %.1f)" % (extra.min(), extra.max(), np.median(extra)))
    print("jammed from 100 C: first passes 155 C after %.1f s, half of the motors within %.1f s, %d of %d not within 24 s" % (
        np.nanmin(when), np.median(np.nan_to_num(when, nan=np.inf)), np.isnan(when).sum(), len(when)))
    pd.DataFrame({"pump": range(len(pumps)), "start_adds_K": extra, "jam_seconds_to_155C": when}).round(2).to_csv(OUT / "physics_heat_fast.csv", index=False)


if __name__ == "__main__":
    {f.__name__: f for f in (traces, cases, sensitivity, efficiency, heat)}[sys.argv[1]]()
