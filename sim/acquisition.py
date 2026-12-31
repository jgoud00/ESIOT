"""Simulated voltage and current sensors, and what the supervisor reads from them. SIMULATION ONLY.

Channels, in order: line voltages ab, bc, ca at the panel and line currents a, b, c, sampled together at 5 kHz.
All RMS values are true RMS over one 200 ms window. Power is two-wattmeter power. Values and reasons: configs/protection.json
"""
import json

import numpy as np
from scipy.signal import lfilter

from plant import DT, WINDOW
from small_test import I_RATED, ROOT, V_RATED

CONFIG = json.loads((ROOT / "configs/protection.json").read_text(encoding="utf8"))
RULES, CHECKS, SENSORS = ({k: v["value"] for k, v in CONFIG[g].items()} for g in ("rules", "checks", "sensors"))
NAMES = ("V ab", "V bc", "V ca", "I a", "I b", "I c")
V_LINE = 3**.5 * V_RATED
RANGE = np.repeat([SENSORS["range_V"], SENSORS["range_A"]], 3)[:, None]
RATED = np.repeat([V_LINE, I_RATED], 3)[:, None]
PER, CYCLE = round(WINDOW / DT), round(.02 / DT)
# kind -> channels it acts on; "gain" multiplies, "noise" adds that share of the range
FAULTS = ("missing", "zero", "stuck", "gain", "noise", "swap")


class Sensors:
    """One set of six sensors per run. spec: gain_v, gain_i, angle (degrees), noise_seed; optional fault, channels, size, t_sensor."""

    def __init__(self, spec):
        self.spec = [dict(s) for s in spec]
        self.rng = [np.random.default_rng(s["noise_seed"]) for s in self.spec]
        n = len(self.spec)
        self.gain = np.array([[s["gain_v"]] * 3 + [s["gain_i"]] * 3 for s in self.spec]).T
        self.offset = np.array([r.normal(0, SENSORS["offset"], 6) for r in self.rng]).T * RANGE
        self.late = np.radians([s["angle"] for s in self.spec]) / (2 * np.pi * 50)  # s, by which currents read late
        self.pole = np.exp(-2 * np.pi * SENSORS["bandwidth"] * DT)
        self.at_50 = abs((1 - self.pole) / (1 - self.pole * np.exp(-2j * np.pi * 50 * DT)))
        self.memory, self.last = np.zeros((6, 1, n)), np.zeros((6, 1, n))
        self.held = np.zeros((6, n))
        self.lsb = 2 * RANGE / 2**SENSORS["bits"]

    def sample(self, k, true):
        """Six channels x samples x runs of one window, as the converter reports them. Missing samples are NaN."""
        x, t = true.copy(), k * WINDOW + np.arange(PER) * DT
        faulty = [(n, s, t >= s["t_sensor"]) for n, s in enumerate(self.spec) if s.get("fault") and t[-1] >= s["t_sensor"]]
        for n, s, on in faulty:
            if s["fault"] == "swap":
                a, b = s["channels"]
                x[a, on, n], x[b, on, n] = true[b, on, n], true[a, on, n]
        noise = np.stack([r.normal(size=(7, PER)) for r in self.rng], -1)
        wobble = np.stack([r.normal(0, SENSORS["window_noise"], 2) for r in self.rng], -1).repeat(3, 0)
        x *= (self.gain * (1 + SENSORS["drift"] * k * WINDOW) * (1 + wobble))[:, None]
        x, self.memory = lfilter([1 - self.pole], [1, -self.pole], x, axis=1, zi=self.memory)
        x = x / self.at_50
        # Uneven sample times and the phase error both read the wave slightly early or late
        slope = np.diff(x, axis=1, prepend=self.last) / DT
        self.last = x[:, -1:].copy()
        when = SENSORS["jitter"] * noise[6]
        x[:3] += slope[:3] * when
        x[3:] += slope[3:] * (when - self.late)
        x += self.offset[:, None] + noise[:6] * (SENSORS["noise"] * RATED)[..., None]
        for n, s, on in faulty:
            for c in s.get("channels", ()):
                if s["fault"] == "gain":
                    x[c, on, n] *= s["size"]
                if s["fault"] == "noise":
                    x[c, on, n] += self.rng[n].normal(0, s["size"] * RANGE[c, 0], on.sum())
        x = np.clip(np.round(x / self.lsb[..., None]) * self.lsb[..., None], -RANGE[..., None], RANGE[..., None])
        for n, s, on in faulty:
            for c in s.get("channels", ()):
                if s["fault"] in ("missing", "zero"):
                    x[c, on, n] = np.nan if s["fault"] == "missing" else 0
                if s["fault"] == "stuck":
                    if t[0] - DT < s["t_sensor"]:  # the window in which it starts
                        self.held[c, n] = x[c, on.argmax(), n]
                    x[c, on, n] = self.held[c, n]
        return x


def read(x):
    """One window of samples -> what the rules use. `bad` names the first failed self-check, or is empty."""
    n = x.shape[2]
    gone = np.isnan(x)
    bad = np.full(n, "", object)

    def flag(broken, text):
        for c, k in zip(*np.nonzero(np.atleast_2d(broken))):
            bad[k] = bad[k] or (f"{NAMES[c]} {text}" if np.ndim(broken) == 2 else text)

    flag(gone.mean(1) > CHECKS["missing"], "samples missing")
    x, seen = np.where(gone, 0, x), np.maximum(PER - gone.sum(1), 1)
    size, step = np.abs(x), np.abs(np.diff(x, axis=1))
    count, m = np.cumsum(step == 0, axis=1), CHECKS["frozen"]
    flag(((count[:, m:] - count[:, :-m] == m) & (size[:, m + 1:] > .02 * RANGE[..., None])).any(1), "stuck")
    flag((size >= (1 - 2.**(2 - SENSORS["bits"])) * RANGE[..., None]).sum(1) > CHECKS["clipped"], "at the end of its range")
    flag((step > RANGE[..., None] / 4).sum(1) > CHECKS["jumps"], "jumping")
    rms = np.sqrt((x**2).sum(1) / seen)
    sums = []
    for part, rated, text in ((slice(0, 3), V_LINE, "voltages do not add to zero"), (slice(3, 6), I_RATED, "currents do not add to zero")):
        total = np.where(gone[part].any(0), 0, x[part].sum(0)).std(0)
        sums.append(total / np.maximum(rated, rms[part].max(0)))
        flag(sums[-1] > CHECKS["sum"], text)

    ab, bc, ca, ia, ib, ic = x
    power = (ab * ia - bc * ic).mean(0)
    phases = np.stack([((ab - ca) * ia).mean(0), ((bc - ab) * ib).mean(0), ((ca - bc) * ic).mean(0)]) / 3
    v, i = rms[:3].mean(0), rms[3:].mean(0)
    cycles = np.sqrt((x[:3]**2).mean(0).reshape(-1, CYCLE, n).mean(1))
    return {"bad": bad, "v": v / V_LINE, "v_low": cycles.min(0) / V_LINE, "unbalance": np.abs(rms[:3] - v).max(0) / np.maximum(v, 1),
            "lines": rms[3:] / I_RATED, "backwards": phases.min(0) < -.02 * V_RATED * I_RATED,
            "sums": np.array(sums), "Q": np.sqrt(np.maximum(3 * (v * i)**2 - power**2, 0)), "I": i, "P": power, "pf": power / np.maximum(3**.5 * v * i, 1)}
