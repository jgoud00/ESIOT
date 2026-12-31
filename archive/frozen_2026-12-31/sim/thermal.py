"""Motor heating and cooling, linked to the electrical, shaft and water model. SIMULATION ONLY.

Losses heat the winding, a hotter winding has more resistance, and that changes speed, flow and losses again.
Heat takes minutes and the motor settles in under a second, so each heat step uses the settled motor (multi-rate).
Every heat value is assumed: the manufacturer publishes none. Run: python sim/thermal.py
"""
import copy
from concurrent.futures import ProcessPoolExecutor

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from dynamic import METHODS, OUT, V_RATED, make_pumps, make_runs, reference, run_batch
from small_test import N_RATED, P_RATED, flow, shaft_power

N_PUMPS, HOT_DAY, T_REF, CLASS_F = 60, 45., 20., 155.  # C; insulation class F is 155 C
VOLTS = (.80, 1.0, 1.15)
LOADS = {"low flow": 100, "normal flow": 300, "high flow": 380, "dry": None}
GRID = np.array([20., 70., 120., 170., 220.])
DT, ON, OFF = 5., 4 * 3600, 2 * 3600  # s
SPEEDS = np.linspace(2600, 3000, 9)


def warm(m, t):
    """The same motor at winding temperature t. Copper stator, aluminium rotor; the rotor is taken at winding temperature."""
    h = copy.copy(m)
    h.r1, h.r2 = m.r1 * (1 + .00393 * (t - T_REF)), m.r2 * (1 + .00403 * (t - T_REF))
    return h


def add_heat_path(m, rng):
    """Two bodies: winding, then iron and frame, then air. Heat paths are solved to give the drawn rise at rated load."""
    m.cw, m.cf = rng.uniform(1.5, 3) * 385, rng.uniform(10, 18) * 500  # J/K: copper, iron and frame
    rise, share = rng.uniform(50, 80), rng.uniform(.2, .5)  # K at rated load, part of it winding to frame
    h = warm(m, 40 + rise)
    n = h.settle(1, lambda n: P_RATED * n / N_RATED)
    copper, total = 3 * n[1]**2 * h.r1, n[2] - n[3]
    m.rwf, m.rfa, m.still = share * rise / copper, (1 - share) * rise / total, rng.uniform(2, 4)  # fan stopped
    m.rise = rise


def settle_table(m):
    """Settled current, input power, stator copper loss and other loss on a voltage x load x temperature grid."""
    out = np.zeros((len(VOLTS), len(LOADS), len(GRID), 4))
    for b, target in enumerate(LOADS.values()):
        if target:
            shaft = [shaft_power(flow(n, target), n) for n in SPEEDS]
        else:
            shaft = m.dry * shaft_power(300, N_RATED) * (SPEEDS / N_RATED)**3
        for c, t in enumerate(GRID):
            h = warm(m, t)
            for a, v in enumerate(VOLTS):
                _, i, p, mech = h.settle(v, lambda n: np.interp(n, SPEEDS, shaft))
                copper = 3 * i**2 * h.r1
                out[a, b, c] = i, p, copper, p - mech - copper
    return out


def heat(pumps, tables, ambient, on=ON, off=OFF, linked=True):
    """Winding and frame temperature over time, for every pump, voltage and load. Euler steps of 5 s."""
    par = {k: np.array([getattr(m, k) for m in pumps])[:, None, None] for k in ("cw", "cf", "rwf", "rfa", "still")}
    tw = np.full(tables.shape[:3], float(ambient))
    tf, history, balance = tw.copy(), [], np.zeros_like(tw)
    for step in range(round((on + off) / DT)):
        history.append(tw.copy())
        run = step * DT < on
        at = np.clip((tw if linked else np.full_like(tw, ambient)) - GRID[0], 0, GRID[-1] - GRID[0]) / (GRID[1] - GRID[0])
        k = np.minimum(at.astype(int), len(GRID) - 2)
        lo, hi = (np.take_along_axis(tables, (k + d)[..., None, None], 3)[..., 0, :] for d in (0, 1))
        copper, other = np.moveaxis((lo + (at - k)[..., None] * (hi - lo))[..., 2:], -1, 0) * run
        inner = (tw - tf) / par["rwf"]
        outer = (tf - ambient) / (par["rfa"] * (1 if run else par["still"]))
        balance += DT * (copper + other - outer)
        tw, tf = tw + DT * (copper - inner) / par["cw"], tf + DT * (other + inner - outer) / par["cf"]
    stored = par["cw"] * (tw - ambient) + par["cf"] * (tf - ambient)
    assert np.abs(balance - stored).max() < 1  # J: heat in = heat out + heat stored
    return np.array(history)


def signals(tables, refs, t):
    """The six detection signals at winding temperature t (one value per pump, voltage and load)."""
    k = np.clip(np.searchsorted(GRID, t, "right") - 1, 0, len(GRID) - 2)
    f = ((t - GRID[k]) / (GRID[k + 1] - GRID[k]))[..., None]
    lo, hi = (np.take_along_axis(tables, (k + d)[..., None, None], 3)[..., 0, :] for d in (0, 1))
    i, p = np.moveaxis((lo + f * (hi - lo))[..., :2], -1, 0)
    v = np.array(VOLTS)[None, :, None]
    out = {}
    for name, key, x in (("current", "I", i), ("power factor", "pf", p / (3 * v * V_RATED * i)), ("power", "P", p)):
        c = np.array([r[key] for r in refs]).T[:, :, None, None]
        out[f"fixed {name}"] = x / c.sum(0)
        out[f"adjusted {name}"] = x / (c[0] * v**2 + c[1] * v + c[2])
    return out


def check(pumps):
    # Rated load for a long time must give the rated rise the heat paths were solved for
    for m in pumps[:10]:
        tw = tf = 40.
        for _ in range(round(10 * 3600 / DT)):
            h = warm(m, tw) if _ % 60 == 0 else h
            if _ % 60 == 0:
                _n, i, p, mech = h.settle(1, lambda n: P_RATED * n / N_RATED)
            copper = 3 * i**2 * h.r1
            q = (tw - tf) / m.rwf
            tw, tf = tw + DT * (copper - q) / m.cw, tf + DT * (p - mech - copper + q - (tf - 40) / m.rfa) / m.cf
        assert abs(tw - 40 - m.rise) < .5, (tw - 40, m.rise)
    # A hot motor in the time-based model must settle to the same current and power as here
    d = make_runs(pumps[:20], np.random.default_rng(1), {"healthy": 1})
    d["v0"] = d["v1"] = 1.
    d["swing"], d["dip"], d["freq"], d["warm"], d["flow"] = 0., False, 50., 1.4, 300.
    sim = run_batch((pumps[:20], d))
    err = 0
    for k, m in enumerate(pumps[:20]):
        h = copy.copy(m)
        h.r1, h.r2 = m.r1 * 1.4, m.r2 * 1.4
        shaft = [shaft_power(flow(n, 300), n) for n in SPEEDS]
        _, i, p, _ = h.settle(1, lambda n: np.interp(n, SPEEDS, shaft))
        err = max(err, abs(sim["I"][-1][k] / i - 1), abs(sim["P"][-1][k] / p - 1))
    print(f"check: rated rise reproduced within 0.5 K; hot motor matches the time-based model within {err:.2%}")
    assert err < .015


if __name__ == "__main__":
    rng = np.random.default_rng(300)  # new pumps, not those of the frozen test
    pumps = make_pumps(rng, N_PUMPS)
    for m in pumps:
        add_heat_path(m, rng)
    with ProcessPoolExecutor(10) as pool:
        job = pool.submit(check, pumps)
        tables = np.array(list(pool.map(settle_table, pumps)))
        job.result()
    refs = [reference(m) for m in pumps]
    limits = pd.read_csv(OUT / "limits.csv", index_col="method").limit
    hist = heat(pumps, tables, HOT_DAY)
    end = hist[round(ON / DT)]
    unlinked = heat(pumps, tables, HOT_DAY, linked=False)[round(ON / DT)]
    cold, hot = signals(tables, refs, np.full_like(end, T_REF)), signals(tables, refs, end)
    rows = []
    for a, v in enumerate(VOLTS):
        for b, load in enumerate(LOADS):
            t = end[:, a, b]
            row = {"voltage": v, "load": load, "winding_C_median": np.median(t), "winding_C_max": t.max(),
                   "over_class_F_pct": (t > CLASS_F).mean() * 100,
                   "resistance_factor_max": 1 + .00393 * (t.max() - T_REF)}
            for m in METHODS:
                row[f"{m}: cold trip %"] = (cold[m][:, a, b] <= limits[m]).mean() * 100
                row[f"{m}: hot trip %"] = (hot[m][:, a, b] <= limits[m]).mean() * 100
            rows.append(row)
    table = pd.DataFrame(rows)
    table.round(2).to_csv(OUT / "thermal.csv", index=False)
    pd.set_option("display.width", 200)
    print(table.iloc[:, :6].round(2).to_string(index=False))
    print(table[["voltage", "load"] + [c for c in table if "current" in c or "fixed power:" in c or "adjusted power factor" in c]].round(1).T.to_string())
    print("linking heat to resistance adds up to %.1f K" % (end - unlinked).max())
    print("largest hot/cold change in signal:", {m: f"{np.abs(hot[m] / cold[m] - 1).max():.1%}" for m in METHODS})
    print("smallest healthy hot power ratio %.3f, limit %.3f" % (hot["fixed power"][:, :, :3].min(), limits["fixed power"]))
    rise = hist[:round(ON / DT), :, 1, 1] - HOT_DAY
    t63 = (rise > .632 * rise[-1]).argmax(0) * DT / 60
    print("time to 63%% of final rise: %.0f-%.0f min" % (t63.min(), t63.max()))

    fig, ax = plt.subplots(figsize=(6, 3.4), layout="constrained")
    hours = np.arange(len(hist)) * DT / 3600
    for a, b, c, label in ((0, 1, "#257de0", "normal flow, 80% voltage"), (1, 1, "#f47230", "normal flow, rated voltage"), (1, 3, "#00b894", "dry, rated voltage")):
        x = hist[:, :, a, b]
        ax.fill_between(hours, *np.percentile(x, [5, 95], axis=1), color=c, alpha=.15, lw=0)
        ax.plot(hours, np.median(x, axis=1), color=c, lw=2, label=label)
    ax.axhline(CLASS_F, color="#666666", lw=1)
    ax.text(0, CLASS_F - 2, "insulation limit (class F)", ha="left", va="top", color="#666666", fontsize=8)
    ax.axvline(ON / 3600, color="#666666", lw=1, ls=":")
    ax.text(ON / 3600 + .05, 100, "switched off", color="#666666", fontsize=8)
    ax.set(xlabel="Hours", ylabel="Winding temperature (°C)", title="Simulation only: median and 5–95% range, 45 °C day, assumed heat values")
    ax.title.set_fontsize(9)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(alpha=.2)
    fig.legend(frameon=False, fontsize=8, loc="outside upper center", ncol=3)
    fig.savefig(OUT / "thermal.png", dpi=160)
