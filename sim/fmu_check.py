"""Checks of the exported OpenModelica plant. SIMULATION ONLY. Run in the separate environment, after `fmu_runner.py build`:

    .venv-fmu/Scripts/python sim/fmu_check.py load      switched load: exported unit against stand-alone OpenModelica
    .venv-fmu/Scripts/python sim/fmu_check.py pump      full pump: exported unit, stand-alone OpenModelica and sim/plant.py
    .venv-fmu/Scripts/python sim/fmu_check.py protect   the supervisor driving the exported unit; add "improved" for the Phase 5b rules
    .venv-fmu/Scripts/python sim/fmu_check.py rebuild   same results from a clean rebuild
    .venv-fmu/Scripts/python sim/fmu_check.py overlay   traces of all three solvers, then: python sim/fmu_check.py plot

Limits set beforehand and results: 20_exported_model.md
"""
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

import fmu_runner
from fmu_runner import STEP, Fmu, native
from plant import RHO_G, WINDOW, envelope, fault, nominal, prepare, run
from verify import CASES as EVERY, RATED, T

OUT = fmu_runner.ROOT / "results"
PER = round(WINDOW / STEP)
WORKERS = 6
PARTS = 10  # the unit notices a contact breaking only at the end of a step, so take 20 us steps
WAVES = ("vab", "vbc", "vca", "ia", "ib", "ic", "poles", "rpm", "Q", "torque", "head", "suction_m", "delivery_m", "prime", "level", "winding_C",
         "losses_W", "pump_W", "hydraulic_W", "stored_J")
SAME = ("r1 x sat mech r2 xm e0 g j stick dry p0 wear cav r_source x_source r_cable x_cable freq unbalance unbalance_angle h5 h7 t_close t_open dropout pickup lift "
        "static pipe_m sump_area cover inflow p_atm p_vap drain fill k_suction k_valve k_pipe ambient tw0 tf0 cw cf still rwf rfa "
        "valve_closed suction_closed friction jam prime0 lost_at_supply").split()


def drive(row, seconds, control=None, names=WAVES, parts=PARTS):
    """Step the exported pump through one row of plant inputs. control(k, wave) works as in plant.solve."""
    p = prepare([row]).iloc[0]
    steps = round(seconds / STEP)
    t = np.arange(steps) * STEP
    # Inputs are held during a step, so take them where plant.py takes them
    volts, faults = np.array([envelope(p, x + STEP / 2) for x in t], float), np.array([fault(p, x) for x in t], float)
    target = np.where(t < p.t_fault, p.prime0, np.where(t < p.t_recover, min(p.prime_left, p.prime0), 1.))
    on, lost = (t >= p.t_on) & (t < p.t_off), (t >= p.t_lost) & (t < p.t_found)
    out, closed, ask, held = np.empty((steps, len(names))), np.empty(steps), control is None, {}
    with Fmu("PumpGuardian", parts, **{k: p[k] for k in SAME}) as unit:
        read = unit.reader(names)
        for k in range(steps):
            now = {"v_supply": volts[k], "energise": bool(on[k] and ask), "line_lost": bool(lost[k]), "fault": faults[k], "prime_target": target[k]}
            changed = {a: b for a, b in now.items() if held.get(a) != b}
            if changed:
                unit.set(**changed)
                held = now
            unit.step()
            out[k], closed[k] = read(), unit.flag("closed")
            if control and (k + 1) % PER == 0:
                a = slice(k + 1 - PER, k + 1)
                ask = bool(control(k // PER, np.vstack([out[a, :6].T, closed[a], out[a, 6]])[..., None])[0])
    return dict(zip(names, out.T)) | {"closed": closed}


def windows(o):
    """The 200 ms values of one run, defined as in plant.run."""
    n = len(o["ia"]) // PER
    f = lambda x: x[:n * PER].reshape(n, PER).mean(1)
    lines, amps = [np.sqrt(f(o[k]**2)) for k in ("vab", "vbc", "vca")], [np.sqrt(f(o[k]**2)) for k in ("ia", "ib", "ic")]
    return {"V": np.mean(lines, 0) / 3**.5, "I": np.mean(amps, 0), "P": f(o["vab"] * o["ia"] - o["vbc"] * o["ic"])} | {
        k: f(o[k]) for k in ("rpm", "Q", "torque", "head", "suction_m", "delivery_m", "prime", "level", "winding_C") if k in o}


def verdicts(rows, name):
    d = pd.DataFrame(rows)
    d["verdict"] = np.where(d.change < d.limit, "pass", "fail")
    d.to_csv(OUT / name, index=False)
    pd.set_option("display.width", 220)
    print(d.groupby(["check", "quantity"], sort=False).agg(tests=("verdict", "size"), worst=("change", "max"), limit=("limit", "min"), fails=("verdict", lambda x: (x == "fail").sum())).to_string())
    print(d[d.verdict == "fail"].to_string(index=False))
    return d


# ---------------------------------------------------------------- switched load

def load_run(parts=1):
    """The events of Native.Load, applied from Python at the same ticks."""
    t_on, t_dip, t_back, t_off = (round(x / STEP) for x in (.0214, .1, .15, .2514))
    with Fmu("SwitchedLoad", parts) as u:
        read, out = u.reader(("v", "i")), []
        for k in range(round(.4 / STEP)):
            u.set(energise=t_on <= k < t_off, v_supply=.5 if t_dip <= k < t_back else 1.)
            u.step()
            out.append((*read(), u.flag("conducting")))
    return np.array(out, float)


def load():
    a = fmu_runner.Fmu("SwitchedLoad")
    m = a.about
    print("FMI", m.fmiVersion, "| Co-Simulation:", m.coSimulation is not None, "| Model Exchange:", m.modelExchange is not None, "| tool:", m.generationTool)
    print("solver flags in the unit:", fmu_runner.solver("SwitchedLoad"), fmu_runner.solver("PumpGuardian"))
    for v in m.modelVariables:
        if v.causality in ("input", "output", "parameter"):
            print(f"  {v.causality:9} {v.type:8} {v.name:12} unit {v.unit} start {v.start}")
    a.close()
    x, y, fine = load_run(), load_run(), load_run(10)
    with ProcessPoolExecutor(1) as pool:
        z = pool.submit(load_run).result()
    n = native("Native.Load", .4, t_on=.0214, t_dip=.1, t_back=.15, t_off=.2514)
    n = n.drop_duplicates("time", keep="last").set_index((n.time / STEP).round().astype(int).loc[lambda s: ~s.duplicated(keep="last")])
    ref = n.reindex(range(1, len(x) + 1))[["m.v", "m.i", "m.conducting"]].to_numpy(float)
    peak = np.abs(ref[:, 1]).max()
    stop = [np.nonzero(c[:, 2])[0].max() for c in (x, ref)]
    rows = [{"check": "switched load", "quantity": f"current, largest difference, % of peak, {step} us steps", "change": 100 * np.abs(c[:, 1] - ref[:, 1]).max() / peak, "limit": 1.}
            for c, step in ((x, 200), (fine, 20))]
    rows += [
            {"check": "switched load", "quantity": "time the current stops, steps apart", "change": float(abs(stop[0] - stop[1])), "limit": 1.5},
            {"check": "switched load", "quantity": "same result twice in one process, A", "change": np.abs(x - y).max(), "limit": 1e-12},
            {"check": "switched load", "quantity": "same result in a new process, A", "change": np.abs(x - z).max(), "limit": 1e-12}]
    verdicts(rows, "fmu_load.csv")


# ---------------------------------------------------------------- full pump

ON = {"t_on": .01}  # every version starts with the contacts open
UNITS = {"vab": "V", "ia": "A", "rpm": "1/min", "Q": "l/min", "torque": "N.m", "pump_W": "W", "head": "m", "winding_C": "degC", "stored_J": "J"}


def wrong_units(about, expected=UNITS):
    found = {v.name: v.unit for v in about.modelVariables}
    return [f"{k}: {found.get(k)} instead of {u}" for k, u in expected.items() if found.get(k) != u]


def finer(name):
    return drive(nominal() | ON | EVERY[name], 4, parts=2 * PARTS)


def water_balance(row, a):
    """Phase 3 checks: work done on the water that is unaccounted for, and sump volume, both in % of the total. None if nothing was pumped."""
    p, q = prepare([row]).iloc[0], a["Q"]
    f = np.array([fault(p, x) for x in np.arange(1, len(q) + 1) * STEP])
    area = lambda closed: np.maximum(1 - closed * f, 1e-3)
    friction = p.k_suction * (q / area(p.suction_closed))**2 + p.k_valve * (q / area(p.valve_closed))**2 + p.k_pipe * (1 + (p.friction - 1) * f) * q * q
    moving = RHO_G * p.pipe_m / (np.pi / 4 * .05**2) / 9.81 / 60000 * q[-1]**2 / 2
    total = lambda x: np.trapezoid(x, dx=STEP)
    work, litres = total(a["hydraulic_W"]), total(q) / 60
    if litres < 1:
        return None
    return (100 * abs(work - total(RHO_G * (p.static - a["level"] + friction) * q) - moving) / work,
            100 * abs(p.inflow * len(q) * STEP / 60 - litres - a["level"][-1] * p.sump_area * 1000) / litres)


def one_case(name):
    """The exported unit and stand-alone OpenModelica on one case, 4 s."""
    row = nominal() | ON | EVERY[name]
    p = prepare([row]).iloc[0]
    try:
        a = drive(row, 4)
    except Exception as e:
        return name, None, None, repr(e)
    mine = {k: float(p[k]) for k in ("v0", "dip_t", "dip_v", "dip_len", "t_on", "t_off", "t_lost", "t_found", "t_fault", "t_recover", "ramp", "prime_left")}
    try:
        n = native("Native.Pump", 4., **mine, **{f"m.{k}": float(p[k]) for k in SAME})
    except RuntimeError as e:
        return name, a, None, repr(e)[:300]
    if n.time.iloc[-1] < 4 - STEP / 2 or not np.isfinite(n.to_numpy(float)).all():
        return name, a, None, "stand-alone run incomplete"
    ticks = np.arange(1, len(a["ia"]) + 1) * STEP  # a few of its rows fall just beside a tick, so read it by time
    return name, a, {k: np.interp(ticks, n.time, n[f"m.{k}"].astype(float)) for k in WAVES}, ""


def pump():
    with Fmu("PumpGuardian") as u:
        print("wrong units:", wrong_units(u.about))
    names = list(EVERY)
    with ProcessPoolExecutor(WORKERS) as pool:
        done, fine = list(pool.map(one_case, names)), list(pool.map(finer, names))
    python = run([nominal() | ON | EVERY[n] for n in names], 4, window=STEP)
    rows, energy, failed = [], [], []
    for k, (name, a, n, why) in enumerate(done):
        if why:
            failed.append({"case": name, "reason": why})
            continue
        b = {c: python[c][:, k] for c in ("rpm", "Q", "torque", "head", "suction_m", "delivery_m", "prime", "level", "winding_C")}
        b |= dict(zip(("ia", "ib", "ic"), currents(python, k))) | {"I": np.sqrt((python["I_lines"][..., k]**2).reshape(3, -1, PER).mean(2)).mean(0)}
        for label, x in (("against stand-alone OpenModelica", n), ("against sim/plant.py", b), ("20 to 10 us steps", fine[k])):
            u, v = windows(a), windows(x) if x is not b else {c: b[c].reshape(-1, PER).mean(1) for c in ("rpm", "head", "Q")} | {"I": b["I"]}
            for q in ("I", "rpm", "head", "Q"):
                rows.append({"check": label, "case": name, "quantity": f"{q}, % of rating, after the first second",
                             "change": 100 * np.abs(u[q] - v[q])[5:].max() / RATED[q], "limit": 1.})
            top = [np.abs(np.array([y["ia"], y["ib"], y["ic"]])).max(0) for y in (a, x)]
            for q, s in (("starting peak", slice(0, round(.5 / STEP))), ("peak after an event", slice(round(T / STEP), None))):
                p1, p2 = (y[s].max() for y in top)
                rows.append({"check": label, "case": name, "quantity": f"{q}, %", "change": 100 * abs(p1 - p2) / max(p2, .1 * RATED["I"]), "limit": 2.})
        power, used = a["vab"] * a["ia"] - a["vbc"] * a["ic"], a["losses_W"] + a["pump_W"]
        put = np.trapezoid(power, dx=STEP)
        rows.append({"check": "energy", "case": name, "quantity": "unaccounted, % of input", "change": 100 * abs(put - np.trapezoid(used, dx=STEP) - a["stored_J"][-1]) / put, "limit": 1.})
        water = water_balance(nominal() | ON | EVERY[name], a)
        if water:
            rows += [{"check": "water", "case": name, "quantity": q, "change": x, "limit": 1.} for q, x in zip(("energy unaccounted, % of work", "sump volume, % of water pumped"), water)]
    d = verdicts(rows, "fmu_pump.csv")
    pd.DataFrame(failed, columns=["case", "reason"]).to_csv(OUT / "fmu_failed_runs.csv", index=False)
    print("cases", len(names), "failed", failed)
    print(d.sort_values("change", ascending=False).head(12).to_string(index=False))


def currents(python, k):
    """plant.run gives one-sample RMS values, so the sign is lost. Only sizes are compared."""
    return python["I_lines"][:, :, k]


# ---------------------------------------------------------------- protection

def one_protected(job):
    from protect import Loop, frozen_limits
    k, name, change, spec, ref, method = job
    loop = Loop([spec], [ref], [method], frozen_limits())
    try:
        drive(nominal() | change, 32, control=loop, names=WAVES[:7])
    except Exception as e:
        return k, name, None, None, repr(e)
    return k, name, loop.sup[0].log, loop.ticks, ""


def protect():
    from protect import CASES, HISTORY, IDEAL, METHOD, SENSOR_CASES, SITE, commission, frozen_limits, learn, violations
    new = "improved" in sys.argv[2:]  # the improved rules, compared with final_checks.py single
    method, folder = (SITE, "improved_") if new else (METHOD, "")
    ref, names = (learn if new else commission)([nominal()])[0], [*CASES, *SENSOR_CASES]
    jobs = []
    for k, c in enumerate(names):
        spec = IDEAL | SENSOR_CASES.get(c, {}) | {"noise_seed": k} | ({"t_reset": 28.05} if c == "water lost for good" else {})
        jobs.append((k, c, CASES.get(c, {}), spec, ref, method))
    with ProcessPoolExecutor(10) as pool:
        done = list(pool.map(one_protected, jobs))
    saved = pd.read_csv(OUT / f"{folder or 'protection_'}events.csv").fillna("")
    rows, bad, ticks = [], [], 0
    for (k, name, log, history, why), job in zip(done, jobs):
        if why:
            rows.append({"case": name, "verdict": "invalid run", "note": why})
            continue
        h = pd.DataFrame(history, columns=HISTORY)
        ticks += len(h)
        bad += [(name, *v) for v in violations(h, [job[3]], frozen_limits(), [method], [ref])]
        rules = ["R0", "R1", "R2", "R3"]
        a = [(e["rule"], e["reason"], e["t"]) for e in log if e["rule"] in rules]
        s = saved[(saved.run == k) & saved.rule.isin(rules)]
        b = list(zip(s.rule, s.reason, s.t))
        same = [x[0] for x in a] == [x[0] for x in b]
        shift = max((abs(x[2] - y[2]) for x, y in zip(a, b)), default=0.) if same else np.nan
        rows.append({"case": name, "trips": len(a), "trips_plant_py": len(b), "rules": " ".join(x[0] for x in a), "largest_shift_s": round(shift, 3),
                     "same_reason": [x[1] for x in a] == [x[1] for x in b], "final_state": h.state.iloc[-1], "verdict": "pass" if same and shift <= WINDOW + 1e-9 else "fail", "note": ""})
    d = pd.DataFrame(rows)
    d.to_csv(OUT / f"fmu_{folder}protection.csv", index=False)
    pd.set_option("display.width", 220)
    print(d.to_string(index=False))
    print("runs", len(d), "ticks", ticks, "violations", bad, d.verdict.value_counts().to_dict())


def rebuild():
    """Build everything again in new processes and compare the results, not the files: each build gets a new identity."""
    import subprocess
    row = nominal() | ON | EVERY["dip to 30%, contactor re-closes"]
    old = drive(row, 2.5)
    before = (fmu_runner.BUILD / "PumpGuardian.fmu").stat().st_mtime
    subprocess.run([sys.executable, fmu_runner.__file__, "build"], check=True, capture_output=True)
    assert (fmu_runner.BUILD / "PumpGuardian.fmu").stat().st_mtime > before
    with ProcessPoolExecutor(1) as pool:
        new = pool.submit(drive, row, 2.5).result()
    print("largest difference after a clean rebuild:", max(np.abs(old[k] - new[k]).max() for k in old))


def overlay():
    """Phase a current and speed of all three solvers through a dip that opens the contactor -> fmu_overlay.csv"""
    name = "dip to 30%, contactor re-closes"
    _, a, n, why = one_case(name)
    assert not why, why
    p = run([nominal() | ON | EVERY[name]], 4, window=STEP)
    d = pd.DataFrame({"t": np.arange(1, len(a["ia"]) + 1) * STEP, "ia_unit": a["ia"], "ia_openmodelica": n["ia"], "size_ia_plant_py": p["I_lines"][0, :, 0],
                      "rpm_unit": a["rpm"], "rpm_openmodelica": n["rpm"], "rpm_plant_py": p["rpm"][:, 0]})
    d[(d.t > 1.4) & (d.t < 2.4)].round(4).to_csv(OUT / "fmu_overlay.csv", index=False)


def plot():
    """Draw fmu_overlay.csv. Runs in the normal environment, which has matplotlib."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    d = pd.read_csv(OUT / "fmu_overlay.csv")
    d["ia_plant_py"] = d.size_ia_plant_py * np.sign(d.ia_openmodelica)  # only its size was recorded
    looks = (("openmodelica", "OpenModelica alone", "#1baf7a", "-", 3.5), ("unit", "exported unit", "#257de0", "-", 1.5), ("plant_py", "sim/plant.py", "#f47230", "--", 1.2))
    fig, ax = plt.subplots(2, 1, figsize=(8, 4.8), sharex=True, layout="constrained")
    for a, key, label in ((ax[0], "ia", "Current in phase a (A)"), (ax[1], "rpm", "Speed (rpm)")):
        for col, name, c, ls, lw in looks:
            a.plot(d.t, d[f"{key}_{col}"], color=c, ls=ls, lw=lw, label=name)
        a.set_title(label, loc="left", fontsize=9)
        a.grid(alpha=.2)
        a.spines[["top", "right"]].set_visible(False)
    ax[1].set_xlabel("Time (s)")
    fig.legend(*ax[0].get_legend_handles_labels(), loc="outside lower center", ncol=3, frameon=False)
    fig.suptitle("Simulation only: a dip to 30% opens the contactor, then it closes again", fontsize=10)
    fig.savefig(OUT / "fmu_overlay.png", dpi=160)


if __name__ == "__main__":
    {f.__name__: f for f in (load, pump, protect, rebuild, overlay, plot)}[sys.argv[1]]()
