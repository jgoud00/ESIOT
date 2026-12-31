"""Time-based motor + pump + pipe model and the dry-run experiment. SIMULATION ONLY.

    python sim/dynamic.py check      model checks (TU Graz part needs the local archive)
    python sim/dynamic.py calibrate  choose limits on calibration pumps
    python sim/dynamic.py test       score the frozen limits on new pumps
    python sim/dynamic.py stress     same test with three times the sensor error
    python sim/dynamic.py hot        same test with a hotter motor

The frozen tables in results/ are only read. Every command writes to results/rerun/ for comparison.
Rules and test cases: 15_test_protocol.md. First-trip analysis: sim/first_trip.py
"""
import io
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from types import SimpleNamespace

import numpy as np
import pandas as pd
from scipy.optimize import brentq

from small_test import CURVE, I_RATED, N_RATED, P_RATED, ROOT, V_RATED, Motor, head, shaft_power

OUT = ROOT / "results"  # frozen, read only
RERUN = OUT / "rerun"
W_RATED = N_RATED * 2 * np.pi / 60
WS = 2 * np.pi * 50
DT, WINDOW, T_END = 5e-4, .2, 14.0  # s
BLANK = 2.0     # s after switch-on in which no method may trip
CONFIRM = 5     # consecutive windows below the limit, i.e. 1 s
NORMAL = 300    # L/min, commissioning flow
REF_V = np.array([.80, .90, 1.0, 1.10])  # commissioning voltages
RECALL = .975   # share of calibration dry runs each limit must catch
SETS = {"calibrate": (100, 200), "test": (200, 400)}  # seed, pumps
CASES = {"healthy": 10, "dry": 5, "dry start": 3, "blockage": 3, "valve shut": 3}  # runs per pump
SIGNALS = {"current": "I", "power factor": "pf", "power": "P"}
METHODS = [f"{kind} {s}" for s in SIGNALS for kind in ("fixed", "adjusted")]

Q = CURVE.flow_L_min.to_numpy(float)
HEAD = head(Q, N_RATED)
SHAFT = np.array([shaft_power(q, N_RATED) for q in Q])


def simulate(p, volts, freq, t_end=T_END, dt=DT, trace=False):
    """Integrate many runs at once with RK4. `p` holds one value per run; volts(t) gives per-unit voltage.

    Phasors are per-phase RMS in a frame rotating at supply frequency. Returns window means of V, I, P, speed, flow.
    """
    ws = 2 * np.pi * freq
    l, g = p.x / WS, p.iron / (3 * p.e0**2)
    psi0, lm = p.e0 / WS, p.xm / WS

    def magnetising(a, guess):
        """Solve air-gap flux size x from x (2/l + saturating 1/Lm) = a."""
        x = guess
        for _ in range(3):
            s6 = p.sat * (x / psi0)**6
            x = x - (x * (2 / l + (1 - p.sat + s6) / lm) - a) / (2 / l + (1 - p.sat + 7 * s6) / lm)
        return x

    def rates(t, ps, pr, w, q, guess):
        v = volts(t) * V_RATED
        total = (ps + pr) / l
        size = np.abs(total) + 1e-12
        x = magnetising(size, guess)
        pm = total / size * x
        i_s, i_r = (ps - pm) / l, (pr - pm) / l
        i1 = i_s + 1j * ws * pm * g  # iron-loss current added in quasi-steady form
        wet = p.wet(t)
        r = np.maximum(w / W_RATED, 1e-3)
        qr = q / r
        shaft = wet * np.interp(qr, Q, SHAFT) + (1 - wet) * p.dry * SHAFT_NORMAL
        torque = 3 * p.poles * np.imag(np.conj(ps) * i_s)
        load = p.pump * r**2 * shaft / W_RATED + p.mech * w / p.w_mech**2
        dq = (wet * r**2 * np.interp(qr, Q, HEAD) - p.static - p.k * p.block(t) * q * np.abs(q)) / p.inertance
        return (v - p.r1 * i1 - 1j * ws * ps, -p.r2 * i_r - 1j * (ws - p.poles * w) * pr,
                (torque - load) / p.j, np.where((q <= 0) & (dq < 0), 0, dq), x, i1, v)

    n = len(p.r1)
    y = [np.zeros(n, complex), np.zeros(n, complex), np.zeros(n), np.zeros(n)]
    x = np.full(n, 1e-3)
    per = round(WINDOW / dt)
    acc, out = np.zeros((5, n)), []
    for step in range(round(t_end / dt)):
        t = step * dt
        k1 = rates(t, *y, x)
        x = k1[4]
        k2 = rates(t + dt / 2, *(a + dt / 2 * b for a, b in zip(y, k1)), x)
        k3 = rates(t + dt / 2, *(a + dt / 2 * b for a, b in zip(y, k2)), x)
        k4 = rates(t + dt, *(a + dt * b for a, b in zip(y, k3)), x)
        i1, v = k1[5], k1[6]
        now = np.array([v**2, np.abs(i1)**2, 3 * v * i1.real, y[2] * 60 / (2 * np.pi), y[3]])
        if trace:
            out.append(now)
        else:
            acc += now
            if (step + 1) % per == 0:
                out.append(acc / per)
                acc = np.zeros((5, n))
        y = [a + dt / 6 * (b + 2 * c + 2 * d + e) for a, b, c, d, e in zip(y, k1, k2, k3, k4)]
        y[3] = np.maximum(y[3], 0)  # check valve
    out = np.array(out)
    out[:, :2] = np.sqrt(out[:, :2])
    assert np.isfinite(out).all()
    return dict(zip(("V", "I", "P", "rpm", "Q"), out.transpose(1, 0, 2)))  # each: time x run


SHAFT_NORMAL = float(np.interp(NORMAL, Q, SHAFT))


def make_pumps(rng, n):
    """Random motors that all meet the Pedrollo nameplate, plus assumed inertia, dry load and pipework."""
    pumps = []
    while len(pumps) < n:
        m = Motor(r1=rng.uniform(1.5, 4), x=rng.uniform(2, 6), sat=rng.uniform(0, .5),
                  iron=rng.uniform(30, 100), mech=rng.uniform(15, 60))
        if m.ok:
            m.j, m.dry, m.static = rng.uniform(.004, .012), rng.uniform(.1, .5), rng.uniform(5, 15)
            m.inertance = rng.uniform(10, 50) / (np.pi / 4 * .05**2) / 9.81 / 60000  # 10-50 m of 50 mm pipe
            pumps.append(m)
    return pumps


def reference(m):
    """Commissioning: this pump's healthy I, P and power factor at normal flow, as a function of voltage."""
    speeds = np.linspace(2600, 3000, 9)
    k = (head(NORMAL, N_RATED) - m.static) / NORMAL**2
    loads = []
    for n in speeds:
        r = n / N_RATED
        lo, hi = 0., 400 * r
        for _ in range(40):  # bisection on the pump/pipe balance
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if head(mid, n) > m.static + k * mid**2 else (lo, mid)
        loads.append(shaft_power(lo, n))
    rows = [m.settle(v, lambda n: np.interp(n, speeds, loads))[1:3] for v in REF_V]
    i, power = np.array(rows).T
    pf = power / (3 * REF_V * V_RATED * i)
    return {k: np.polyfit(REF_V, y, 2) for k, y in (("I", i), ("P", power), ("pf", pf))}


def make_runs(pumps, rng, cases=CASES):
    """One row per run, with everything drawn at random as listed in the protocol."""
    d = pd.DataFrame([(i, c) for i in range(len(pumps)) for c, k in cases.items() for _ in range(k)],
                     columns=["pump", "case"])
    n = len(d)
    u = lambda a, b: rng.uniform(a, b, n)
    d["flow"], d["v0"], d["v1"], d["t_step"] = u(100, 380), u(.80, 1.15), u(.80, 1.15), u(3, 6)
    d["swing"], d["period"], d["phase"] = u(0, .03), u(2, 10), u(0, 2 * np.pi)
    d["dip"] = rng.random(n) < .5
    d["dip_t"], d["dip_v"], d["dip_len"] = u(3, 10), u(.4, .9), u(.1, 1)
    d["freq"], d["warm"], d["onset"], d["drain"] = u(49.5, 50.5), u(1, 1.25), u(4, 6), u(.2, 3)
    d["gain_v"], d["gain_i"], d["angle"] = 1 + .01 * rng.normal(size=n), 1 + .01 * rng.normal(size=n), rng.normal(size=n)
    d["noise_seed"] = rng.integers(2**31, size=n)
    return d


def run_batch(args, dt=DT):
    pumps, d = args
    a = {c: d[c].to_numpy() for c in d}
    m = [pumps[i] for i in d.pump]
    p = SimpleNamespace(**{k: np.array([getattr(i, k) for i in m]) for k in
                           "x xm sat iron e0 r1 r2 mech j dry static inertance".split()})
    p.r1, p.r2, p.poles, p.pump, p.w_mech = p.r1 * a["warm"], p.r2 * a["warm"], 1, 1, W_RATED
    p.k = (np.interp(a["flow"], Q, HEAD) - p.static) / a["flow"]**2
    case = a["case"]
    extra = np.select([case == "blockage", case == "valve shut"], [3., 399.], 0.)
    ramp = lambda t, width: np.clip((t - a["onset"]) / width, 0, 1)
    p.wet = lambda t: np.where(case == "dry start", 0., 1 - (case == "dry") * ramp(t, a["drain"]))
    p.block = lambda t: 1 + extra * ramp(t, 1.)

    def volts(t):
        v = np.where(t < a["t_step"], a["v0"], a["v1"]) * (1 + a["swing"] * np.sin(2 * np.pi * t / a["period"] + a["phase"]))
        return np.where(a["dip"] & (t >= a["dip_t"]) & (t < a["dip_t"] + a["dip_len"]), v * a["dip_v"], v)
    return simulate(p, volts, a["freq"], dt=dt)


def measure(sim, d, refs, worse=1):
    """What the controller sees: sensor drift since commissioning, noise, then six signals relative to healthy."""
    noise = np.array([np.random.default_rng(s).normal(0, .005 * worse, (2, len(sim["V"]))) for s in d.noise_seed]).transpose(1, 2, 0)
    angle = np.arccos(np.clip(sim["P"] / (3 * sim["V"] * sim["I"] + 1e-9), -1, 1)) + np.radians(worse * d.angle.to_numpy())
    v = sim["V"] * (1 + worse * (d.gain_v.to_numpy() - 1)) * (1 + noise[0])
    i = sim["I"] * (1 + worse * (d.gain_i.to_numpy() - 1)) * (1 + noise[1])
    seen = {"I": i, "P": 3 * v * i * np.cos(angle), "pf": np.cos(angle)}
    pu = np.clip(v / V_RATED, REF_V[0], 1.15)  # do not extrapolate the learned curve into dips
    out = {}
    for name, key in SIGNALS.items():
        c = np.array([refs[k][key] for k in d.pump]).T
        out[f"fixed {name}"] = seen[key] / np.polyval(c, 1.0)
        out[f"adjusted {name}"] = seen[key] / (c[0] * pu**2 + c[1] * pu + c[2])
    return out


def held(x):
    """Highest value in each run of CONFIRM windows: a trip happens when this is at or below the limit."""
    return np.lib.stride_tricks.sliding_window_view(x, CONFIRM, axis=0).max(-1)


def experiment(name, worse=1, heat=1):
    seed, n = SETS[name]
    rng = np.random.default_rng(seed)
    pumps = make_pumps(rng, n)
    refs = [reference(m) for m in pumps]
    d = make_runs(pumps, rng)
    d["warm"] = 1 + heat * (d.warm - 1)
    parts = [d.iloc[i:i + 400] for i in range(0, len(d), 400)]
    with ProcessPoolExecutor(12) as pool:
        sims = list(pool.map(run_batch, [(pumps, part) for part in parts]))
    traces = {m: [] for m in METHODS}
    for sim, part in zip(sims, parts):
        for m, x in measure(sim, part, refs, worse).items():
            traces[m].append(held(x))
    traces = {m: np.concatenate(x, axis=1) for m, x in traces.items()}
    ends = (np.arange(len(traces[METHODS[0]])) + CONFIRM) * WINDOW  # time at which each decision is made
    first = ends - CONFIRM * WINDOW  # start of the oldest window used
    # A dry run counts as caught only by windows that start after the water loss begins
    armed_from = np.where(d.case == "dry", d.onset, BLANK)
    ok = first[:, None] >= np.maximum(BLANK, armed_from) - 1e-9
    d["dry_load"] = [pumps[i].dry for i in d.pump]
    d["sat"] = [pumps[i].sat for i in d.pump]
    for m, x in traces.items():
        d[m] = np.where(ok, x, np.inf).min(0)
    armed = round(BLANK / WINDOW)
    d["sim_v_max_pu"] = np.concatenate([s["V"][armed:].max(0) for s in sims]) / V_RATED  # highest 0.2 s window
    d["sim_flow_mean"] = np.concatenate([s["Q"][armed:].mean(0) for s in sims])
    d["speed_at_arm"] = np.concatenate([s["rpm"][armed] for s in sims])
    return d, traces, ends, ok


def is_dry(d):
    return d.case.isin(["dry", "dry start"])


def calibrate():
    d, *_ = experiment("calibrate")
    limits = d.loc[is_dry(d), METHODS].quantile(RECALL)
    limits.rename("limit").rename_axis("method").to_csv(RERUN / "limits.csv")
    print(limits.round(4).to_string())
    print("Calibration false trips %:\n", ((d.loc[d.case == "healthy", METHODS] <= limits).mean() * 100).round(1).to_string())
    print("runs", len(d), "| slowest speed at 2 s:", round(d.speed_at_arm.min()))


def bootstrap(d, fn, n=5000, tail=2.5):
    """95 % interval by default, resampling whole pumps because runs of one pump are related."""
    rng = np.random.default_rng(7)
    groups = d.groupby("pump")[["bad", "bad2", "n"]].sum().to_numpy() if "bad2" in d else d.groupby("pump")[["bad", "n"]].sum().to_numpy()
    picks = rng.integers(len(groups), size=(n, len(groups)))
    return np.percentile(fn(groups[picks].sum(1)), [tail, 100 - tail])


def score(d, traces, ends, ok, limits):
    rows = []
    for m in METHODS:
        trip = d[m] <= limits[m]
        hit = (traces[m] <= limits[m]) & ok
        when = np.where(hit.any(0), ends[hit.argmax(0)], np.nan)
        delay = (when - d.onset)[(d.case == "dry") & trip]
        row = {"method": m, "limit": limits[m]}
        for label, mask, bad in (("false_trip", d.case == "healthy", trip), ("missed_dry", is_dry(d), ~trip)):
            g = pd.DataFrame({"pump": d.pump[mask], "bad": bad[mask].astype(int), "n": 1})
            lo, hi = bootstrap(g, lambda s: s[:, 0] / s[:, 1])
            row |= {f"{label}_pct": g.bad.mean() * 100, f"{label}_lo": lo * 100, f"{label}_hi": hi * 100}
        for c in ("dry", "dry start", "blockage", "valve shut"):
            row[f"tripped_{c.replace(' ', '_')}_pct"] = trip[d.case == c].mean() * 100
        row |= {"delay_median_s": delay.median(), "delay_p95_s": delay.quantile(.95)}
        # Same recall for every method, chosen on the test set itself: secondary, descriptive only
        row["false_trip_at_95pct_recall"] = (d.loc[d.case == "healthy", m] <= d.loc[is_dry(d), m].quantile(.95)).mean() * 100
        rows.append(row)
    return pd.DataFrame(rows)


def test():
    limits = pd.read_csv(OUT / "limits.csv", index_col="method").limit
    d, traces, ends, ok = experiment("test")
    table = score(d, traces, ends, ok, limits)
    table.round(4).to_csv(RERUN / "dynamic_test.csv", index=False)
    d.drop(columns=["sim_v_max_pu", "sim_flow_mean"]).round(4).to_csv(RERUN / "dynamic_runs.csv", index=False)
    h = d[d.case == "healthy"]
    rows = []
    for name, new, old in (("H1", "adjusted current", "fixed current"), ("H6", "fixed power", "adjusted current"),
                           ("H7", "fixed power", "adjusted power factor")):
        g = pd.DataFrame({"pump": h.pump, "bad": (h[new] <= limits[new]).astype(int),
                          "bad2": (h[old] <= limits[old]).astype(int), "n": 1})
        # three planned comparisons, so 1 - 0.05/3 intervals
        lo, hi = bootstrap(g, lambda s: 1 - s[:, 0] / np.maximum(s[:, 1], 1), tail=2.5 / 3)
        rows.append([name, new, old, g.bad.sum(), g.bad2.sum(), len(g), 1 - g.bad.sum() / max(g.bad2.sum(), 1), lo, hi])
    result = pd.DataFrame(rows, columns="id new old false_trips_new false_trips_old healthy_runs reduction lo hi".split())
    result.round(4).to_csv(RERUN / "hypotheses.csv", index=False)
    print(result.round(3).to_string(index=False))
    print(table.round(2).T.to_string())


def stress():
    """Secondary: the same test runs and frozen limits with three times the sensor error."""
    limits = pd.read_csv(OUT / "limits.csv", index_col="method").limit
    table = score(*experiment("test", worse=3), limits)
    table.round(4).to_csv(RERUN / "dynamic_stress.csv", index=False)
    print(table[["method", "false_trip_pct", "missed_dry_pct"]].round(2).to_string(index=False))


def hot():
    """Secondary: the same test runs and frozen limits with resistance up to 1.5 times cold, as sim/thermal.py found."""
    limits = pd.read_csv(OUT / "limits.csv", index_col="method").limit
    table = score(*experiment("test", heat=2), limits)
    table.round(4).to_csv(RERUN / "dynamic_hot.csv", index=False)
    print(table[["method", "false_trip_pct", "missed_dry_pct"]].round(2).to_string(index=False))


def check_steady():
    """1-2. Settles to the independent steady-state solution, and to the catalogue point."""
    rng = np.random.default_rng(1)
    pumps = make_pumps(rng, 8)
    d = make_runs(pumps, rng, {"healthy": 4})
    d["v0"] = d["v1"] = np.tile([.8, .9, 1.0, 1.15], 8)
    d["swing"], d["dip"], d["freq"], d["warm"], d["flow"] = 0., False, 50., 1., float(NORMAL)
    sim = run_batch((pumps, d))
    want = []
    for i, v in zip(d.pump, d.v0):
        m = pumps[i]
        speeds = np.linspace(2600, 2999, 12)
        k = (head(NORMAL, N_RATED) - m.static) / NORMAL**2
        loads = [shaft_power(brentq(lambda q: head(q, n) - m.static - k * q * q, 0, 400 * n / N_RATED), n) for n in speeds]
        want.append(m.settle(v, lambda n: np.interp(n, speeds, loads))[:3])
    rpm, i, power = np.array(want).T
    err = [np.abs(sim[k][-1] / w - 1).max() for k, w in (("rpm", rpm), ("I", i), ("P", power))]
    print("1. dynamic vs steady solution, largest error: speed %.3f%%, current %.2f%%, power %.2f%%" % tuple(100 * e for e in err))
    assert err[0] < .002 and max(err[1:]) < .01

    at = np.isclose(d.v0, 1.0)
    print("2. at 400 V, 300 L/min target: flow %.0f-%.0f L/min, speed %.0f-%.0f rpm" % (
        sim["Q"][-1][at].min(), sim["Q"][-1][at].max(), sim["rpm"][-1][at].min(), sim["rpm"][-1][at].max()))
    assert np.allclose(sim["Q"][-1][at], 300, rtol=.02)


def check_step():
    """3. Time step, on the full randomised scenarios."""
    rng = np.random.default_rng(1)
    pumps = make_pumps(rng, 8)
    d = make_runs(pumps, rng, {c: 1 for c in CASES})
    coarse, fine = run_batch((pumps, d)), run_batch((pumps, d), DT / 4)
    diff = [np.abs(coarse[k] - fine[k])[5:].max() / s for k, s in (("I", I_RATED), ("P", P_RATED))]
    print("3. step 0.5 ms vs 0.125 ms, largest window difference: current %.3f%%, power %.3f%% of rated" % tuple(100 * e for e in diff))
    assert max(diff) < .01


def check_start():
    """4. Starting current of the virtual motors: unpublished for this pump, so a plausibility check only."""
    pumps = make_pumps(np.random.default_rng(1), 8)
    one = SimpleNamespace(**{k: np.array([getattr(m, k) for m in pumps]) for k in
                             "x xm sat iron e0 r1 r2 mech j dry static inertance".split()})
    one.poles, one.pump, one.w_mech, one.k = 1, 1, W_RATED, (25 - one.static) / NORMAL**2
    one.wet, one.block = lambda t: 1., lambda t: 1.
    start = simulate(one, lambda t: np.ones(8), 50., 1., DT, True)
    locked = [abs(m.circuit(1., 1.)[0] / m.circuit(1., 1.)[2]) * V_RATED / I_RATED for m in pumps]
    t95 = (start["rpm"] > .95 * N_RATED).argmax(0) * DT
    print("4. locked-rotor current %.1f-%.1f x rated; reaches 95%% speed in %.2f-%.2f s" % (min(locked), max(locked), t95.min(), t95.max()))


def graz():
    """5. Same equations with the TU Graz motor's published values against its measured no-load test at 50 Hz."""
    from scipy.io import loadmat
    from scipy.optimize import curve_fit
    path = ROOT / "research/level5/step2b/Induction_motor.zip"
    if not path.exists():
        print("5. skipped: TU Graz archive is not on this computer")
        return
    base = "Induction_motor/Measurement_results/"
    z = zipfile.ZipFile(path)
    lm = pd.read_csv(io.BytesIO(z.read(base + "Equivalent_circuit_parameters/Lm.csv")))
    tests = loadmat(io.BytesIO(z.read(base + "Locked_rotor_and_no_load_tests/No_load_data.mat")), squeeze_me=True)["NLs"]
    row = next(r for r in tests if np.isclose(np.mean(r["f"]), 50, atol=1))
    v, i, power = (np.ravel(row[k]).astype(float) for k in ("Vs", "Is", "P"))
    r1 = float(np.mean(row["Rs"]))
    # Our saturation shape fitted to their magnetising curve, around the working flux
    psi0 = 400 / 3**.5 * .95 / WS
    shape = lambda f, l0, s: f / l0 * (1 - s + s * (f / psi0)**6)
    use = lm[lm.Flux_m.between(.1, .8)]
    (l0, sat), _ = curve_fit(shape, use.Flux_m, use.Im, [.25, .2])
    n = len(v)
    f = lambda a: np.full(n, float(a))
    # Iron loss at rated flux and friction are their separated losses; x is their mean 50 Hz leakage
    p = SimpleNamespace(x=f(.00925 * WS), xm=f(l0 * WS), sat=f(sat), iron=f(130.), e0=f(psi0 * WS), r1=f(r1), r2=f(1.012),
                        mech=f(16.1), j=f(.039), dry=f(0), static=f(1), inertance=f(1), k=f(1), poles=2, pump=0,
                        w_mech=WS / 2, wet=lambda t: 0., block=lambda t: 1.)
    pfe = pd.read_csv(io.BytesIO(z.read(base + "Locked_rotor_and_no_load_tests/Pfe_flux_sq.csv")))
    pfw = pd.read_csv(io.BytesIO(z.read(base + "Locked_rotor_and_no_load_tests/Pfw_flux_sq.csv")))
    order = np.argsort(pfe.Flux_sq_50Hz.dropna())
    p.iron = f(np.interp(psi0**2, pfe.Flux_sq_50Hz.dropna().iloc[order], pfe.Pfe1_50Hz.dropna().iloc[order]))
    p.mech = f(pfw.Pfw_50Hz.iloc[0])
    ramp = lambda t: v / V_RATED
    s = simulate(p, ramp, 50., 8.)
    t = pd.DataFrame({"V_phase": v, "I_measured": i, "I_model": s["I"][-1], "P_measured": power, "P_model": s["P"][-1]})
    t = t[t.V_phase > 100].sort_values("V_phase")
    print("5. TU Graz 3.7 kW motor, no load, 50 Hz (its own test supplied the parameters, so this checks equations only)")
    print(t.round(2).to_string(index=False))
    near = t[t.V_phase.between(.8 * V_RATED, 1.15 * V_RATED)]
    print("   at %.2f-%.2f of rated voltage, largest error: current %.1f%%, power %.1f%%; measured current rises %.0f%%" % (
        near.V_phase.min() / V_RATED, near.V_phase.max() / V_RATED,
        100 * (near.I_model / near.I_measured - 1).abs().max(), 100 * (near.P_model / near.P_measured - 1).abs().max(),
        100 * (near.I_measured.max() / near.I_measured.min() - 1)))
    return t


def check():
    with ProcessPoolExecutor(4) as pool:
        for job in [pool.submit(f) for f in (check_steady, check_step, check_start, graz)]:
            job.result()


if __name__ == "__main__":
    RERUN.mkdir(exist_ok=True)
    {"check": check, "calibrate": calibrate, "test": test, "stress": stress, "hot": hot}[sys.argv[1]]()
