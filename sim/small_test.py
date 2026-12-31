"""Small test: can a current, voltage-adjusted or power limit tell a dry run from a healthy pump?

SIMULATION ONLY, steady running. Run: python sim/small_test.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import brentq, fsolve

ROOT = Path(__file__).resolve().parents[1]
# Pedrollo F 32/160B, 400 V star: catalogue values
V_RATED, I_RATED, P_RATED, N_RATED, N_SYNC = 400 / 3**.5, 4.9, 2200, 2900, 3000
CURVE = pd.read_csv(ROOT / "research/level5/pedrollo_curve.csv")
VOLTS = np.round(np.arange(.80, 1.151, .05), 2)
FLOWS = {"low": 150, "normal": 300, "high": 380}  # L/min at 2900 rpm
STATIC_HEAD = 10  # m, assumed
BLOCKAGE = 4      # pipe friction multiplier, i.e. half the flow area
N_PUMPS = 300


def head(q, n):
    """Catalogue head (m), scaled to speed n with the affinity laws."""
    r = n / N_RATED
    return r**2 * np.interp(q / r, CURVE.flow_L_min, CURVE.head_table_m)


def shaft_power(q, n):
    """Catalogue shaft power (W). Below 100 L/min it is unpublished: extend the first segment."""
    r = n / N_RATED
    c = CURVE.dropna()
    p100, p150 = c.shaft_kW_approx.iloc[:2]
    return 1000 * r**3 * np.interp(q / r, [0, *c.flow_L_min], [p100 - 2 * (p150 - p100), *c.shaft_kW_approx])


def flow(n, target, friction=1):
    k = (head(target, N_RATED) - STATIC_HEAD) / target**2 * friction
    return brentq(lambda q: head(q, n) - STATIC_HEAD - k * q * q, 0, 400 * n / N_RATED)


class Motor:
    """Per-phase equivalent circuit. Rotor resistance and magnetising reactance are solved to hit the nameplate."""

    def __init__(self, r1, x, sat, iron, mech):
        self.r1, self.x, self.sat, self.iron, self.mech = r1, x, sat, iron, mech
        self.e0 = V_RATED * .95

        def miss(p):
            self.r2, self.xm = p
            i, _, out = self.run(1, N_RATED)
            return i / I_RATED - 1, out / P_RATED - 1
        _, _, self.ok, _ = fsolve(miss, [1.5, 80], full_output=True)
        self.ok = self.ok == 1 and self.r2 > 0 and self.xm > 0
        if self.ok:
            self.eff = P_RATED / self.run(1, N_RATED)[1]
            self.ok = .84 < self.eff < .90  # IE3 2.2 kW 2-pole minimum is 85.9 %

    def circuit(self, e, s):
        i2 = e / (self.r2 / s + 1j * self.x)
        im = e / self.xm * (1 - self.sat + self.sat * (e / self.e0)**6)  # saturation
        i1 = i2 - 1j * im + e * self.iron / (3 * self.e0**2)
        return i1, i2, e + i1 * (self.r1 + 1j * self.x)

    def run(self, v, n):
        """Voltage (pu) and speed -> line current (A), input power (W), shaft output (W)."""
        s = 1 - n / N_SYNC
        e = brentq(lambda e: abs(self.circuit(e, s)[2]) - v * V_RATED, 1, 1.3 * v * V_RATED)
        i1, i2, vt = self.circuit(e, s)
        out = 3 * abs(i2)**2 * self.r2 * (1 - s) / s - self.mech * (n / N_RATED)**2
        return abs(i1), 3 * (vt * i1.conjugate()).real, out

    def settle(self, v, load):
        """Stable running point: first speed below synchronous where motor output meets the load."""
        n = brentq(lambda n: self.run(v, n)[2] - load(n), 2600, 2999.5)
        return (n, *self.run(v, n))


def simulate(rng):
    speeds = np.linspace(2600, 3000, 21)
    loads = {}
    for name, target in FLOWS.items():
        for cond, f in (("healthy", 1), ("blockage", BLOCKAGE)):
            loads[cond, name] = [shaft_power(flow(n, target, f), n) for n in speeds]
    rows, motors = [], []
    while len(motors) < N_PUMPS:
        m = Motor(r1=rng.uniform(1.5, 4), x=rng.uniform(2, 6), sat=rng.uniform(0, .5),
                  iron=rng.uniform(30, 100), mech=rng.uniform(15, 60))
        if not m.ok:
            continue
        dry = rng.uniform(.1, .5)  # dry load as a share of normal shaft power: unpublished, so varied
        for v in VOLTS:
            for (cond, name), p in loads.items():
                rows.append([len(motors), dry, m.sat, v, cond, name, *m.settle(v, lambda n: np.interp(n, speeds, p))])
            rows.append([len(motors), dry, m.sat, v, "dry", "none",
                         *m.settle(v, lambda n: dry * shaft_power(300, N_RATED) * (n / N_RATED)**3)])
        motors.append(m)
    return pd.DataFrame(rows, columns="pump dry_load sat v condition load rpm I P out".split()), motors


def score(d):
    """Add each method's signal: measured value / that pump's own healthy value at normal load."""
    ref = d[(d.condition == "healthy") & (d.load == "normal")]
    nominal = ref[ref.v == 1].set_index("pump")
    d["fixed current"] = d.I / d.pump.map(nominal.I)
    d["power"] = d.P / d.pump.map(nominal.P)
    # I_ref(V) is learned only at the calibration voltages
    fit = {p: np.polyfit(g.v, g.I, 2) for p, g in ref[ref.v.isin(CAL_V)].groupby("pump")}
    d["voltage-adjusted current"] = d.I / [np.polyval(fit[p], v) for p, v in zip(d.pump, d.v)]
    return d


METHODS = ["fixed current", "voltage-adjusted current", "power"]
CAL_V = [.80, .90, 1.0, 1.10]


def compare(d):
    """Limits come from calibration pumps and voltages; results from different pumps and voltages."""
    cal = d[(d.pump % 2 == 0) & d.v.isin(CAL_V)]
    test = d[(d.pump % 2 == 1) & ~d.v.isin(CAL_V)]
    out = []
    for m in METHODS:
        limit = cal.loc[cal.condition == "dry", m].quantile(.95)  # lowest limit that catches 95 % of dry runs
        trip = (test[m] <= limit).groupby(test.condition).mean() * 100
        by = test.pivot_table(index="pump", columns="condition", values=m, aggfunc=["min", "max"])
        clean = (by["max", "dry"] < by["min", "healthy"]).mean() * 100
        out.append([m, limit, trip["healthy"], 100 - trip["dry"], trip["blockage"], clean])
    return pd.DataFrame(out, columns=["method", "limit", "false_trip_pct", "missed_dry_pct",
                                      "blockage_called_dry_pct", "pumps_perfectly_separable_pct"])


def check(d, motors):
    assert abs(head(300, 2900) - 25) < 1e-9 and abs(shaft_power(300, 2900) - 2000) < 1e-6
    assert abs(flow(2900, 300) - 300) < 1e-6
    for m in motors:
        i, p, out = m.run(1, N_RATED)
        assert abs(i - I_RATED) < .01 and abs(out - P_RATED) < 2
        # Energy balance: input = output + copper + iron + mechanical losses
        s = 1 - N_RATED / N_SYNC
        e = brentq(lambda e: abs(m.circuit(e, s)[2]) - V_RATED, 1, 1.3 * V_RATED)
        i1, i2, _ = m.circuit(e, s)
        loss = 3 * abs(i1)**2 * m.r1 + 3 * abs(i2)**2 * m.r2 + m.iron * (e / m.e0)**2 + m.mech
        assert abs(p - out - loss) < 1e-3 * p
    assert d.rpm.between(2600, 3000).all() and np.isfinite(d[["I", "P"]]).all().all()


def plot(d):
    import matplotlib  # here, so the simulator also runs where it is not installed
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    for a, col, label in ((ax[0], "I", "Line current (A)"), (ax[1], "P", "Input power (W)")):
        for cond, load, colour in (("healthy", "normal", "#1f6fb4"), ("healthy", "low", "#3a9a5b"), ("dry", "none", "#c8452d")):
            g = d[(d.condition == cond) & (d.load == load)].groupby("v")[col]
            a.fill_between(VOLTS, g.quantile(.05), g.quantile(.95), color=colour, alpha=.18, lw=0)
            a.plot(VOLTS, g.median(), color=colour, label="dry run" if cond == "dry" else f"healthy, {load} flow")
        a.set(xlabel="Supply voltage (per unit)", ylabel=label, ylim=(0, None))
        a.grid(alpha=.25)
    ax[0].legend(frameon=False)
    fig.suptitle("Simulation only: median and 5-95 % range over assumed motor values")
    fig.savefig(ROOT / "results/small_test.png", dpi=160)


if __name__ == "__main__":
    d, motors = simulate(np.random.default_rng(1))
    check(d, motors)
    d = score(d)
    table = compare(d)
    table.round(3).to_csv(ROOT / "results/small_test.csv", index=False)
    plot(d)
    print(table.round(2).to_string(index=False))
