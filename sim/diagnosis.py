"""Advisory fault naming. SIMULATION ONLY. It only names a fault. The supervisor alone decides about the contactor.

Inputs are what the voltage and current sensors gave in the last second, compared with values learned at commissioning.
Speed, flow, pressure, fault times, labels and run numbers are never inputs. Training: sim/train.py. Results: 22_diagnosis.md
"""
import json

import numpy as np

from small_test import ROOT

CLASSES = ("HEALTHY", "DRY_RUN", "OUTLET_RESTRICTED", "SUCTION_RESTRICTED", "JAM", "SUPPLY_FAULT")
SIGNALS = ("power", "power_adjusted", "current_adjusted", "pf_adjusted", "misfit", "voltage", "voltage_lowest", "unbalance", "line_highest", "line_lowest")
FEATURES = [f"{s} {how}" for s in SIGNALS for how in ("mean", "slope", "spread")]
HISTORY = 5  # windows, 1 s
MODEL = ROOT / "results/diagnosis_model.json"


def signals(seen, ref, n):
    """The ten signals of run n in one window, from acquisition.read() and the commissioning values."""
    from protect import P_RATED, REF_V, motor_terms
    v, p, i = float(seen["v"][n]), float(seen["P"][n]), float(seen["I"][n])
    at, lines = np.clip(v, REF_V[0], 1.15), seen["lines"][:, n]
    usual = {k: np.polyval(ref[k], at) for k in ("P", "I", "pf")}
    expected = motor_terms(np.clip(v, .5, 1.3), p / P_RATED) @ ref["motor"]
    return [p / np.polyval(ref["P"], 1.), p / usual["P"], i / usual["I"], float(seen["pf"][n]) / usual["pf"], min(seen["Q"][n] / max(expected, 50.) - 1, 3.),
            v, float(seen["v_low"][n]), float(seen["unbalance"][n]), lines.max(), lines.min()]


def features(last):
    """Mean, slope and spread of each signal over the last HISTORY windows. last: (HISTORY, signals, ...)"""
    x = np.asarray(last, float)
    k = np.arange(HISTORY) - (HISTORY - 1) / 2
    slope = np.tensordot(k, x, (0, 0)) / (k**2).sum()
    return np.stack([x.mean(0), slope, x.max(0) - x.min(0)], 1).reshape(len(FEATURES), *x.shape[2:])


class Diagnoser:
    """The trained model with plain arithmetic, so that it can be moved to a small controller."""

    def __init__(self, path=MODEL):
        try:
            m = json.loads(path.read_text(encoding="utf8"))
            assert m["features"] == FEATURES and m["classes"] == list(CLASSES)
            self.layers = [(np.array(w), np.array(b)) for w, b in m["layers"]]
            self.mean, self.scale, self.low, self.high = (np.array(m[k]) for k in ("mean", "scale", "low", "high"))
            self.temperature, self.threshold = m["temperature"], m["threshold"]
        except (OSError, ValueError, KeyError, AssertionError):
            self.layers = None  # no usable model: no advice, and protection goes on without it

    def shares(self, x):
        """Probability of each class for rows of features."""
        h = (np.asarray(x) - self.mean) / self.scale
        for k, (w, b) in enumerate(self.layers):
            h = h @ w + b
            if k < len(self.layers) - 1:
                h = np.maximum(h, 0)
        h = h / self.temperature
        h = np.exp(h - h.max(-1, keepdims=True))
        return h / h.sum(-1, keepdims=True)

    def __call__(self, x):
        """(fault name, confidence), ("UNKNOWN", confidence), or None without a model."""
        if self.layers is None:
            return None
        x = np.asarray(x, float)
        if not np.isfinite(x).all() or (x < self.low).any() or (x > self.high).any():
            return "UNKNOWN", 0.  # missing or unlike anything seen in training
        p = self.shares(x)
        return (CLASSES[p.argmax()] if p.max() >= self.threshold else "UNKNOWN"), float(p.max())
