"""Closed-loop runs saved for the 3D replay. SIMULATION ONLY.

    python sim/export_replay.py    -> runs/<run_id>/replay.json and viewer/data.js

The viewer only plays these files back. It never runs the model.
"""
import base64
import json

import numpy as np

from can_bus import Link
from diagnosis import Diagnoser
from gateway import LINKS, Gateway, Reporter
from plant import NEVER, RHO_G, WINDOW, fault, nominal, prepare, run
from protect import CASES, IDEAL, SITE, Loop, frozen_limits, learn, limit_of
from small_test import ROOT

FINE = .02  # s, one supply cycle per stored value
SECONDS = 27
T = 6.
RUNS = {
    "a_dip_recovery": ("A. A dip in the supply, then recovery", CASES["dip to 65% for 0.6 s"], "good link"),
    "b_dip_water_lost": ("B. The same dip, then the water is lost", CASES["dip, then water lost"], "good link"),
    "c_no_connection": ("C. As B, but every message is lost", CASES["dip, then water lost"], "all frames lost"),
    "d_suction_restricted": ("D. Suction pipe 90% closed", {"t_fault": T, "suction_closed": .9}, "good link"),
    "e_outlet_shut": ("E. Outlet valve shut, pump full of water", {"t_fault": T, "valve_closed": 1}, "good link"),
    "f_current_limit": ("F. Healthy pump at low flow, fixed current limit", {"flow": 160}, "good link"),
    "g_power_limit": ("G. The same healthy pump, its own power limit", {"flow": 160}, "good link"),
}
METHOD_OF = {"f_current_limit": "fixed current"}  # the baseline; every other run uses the improved rules
KEEP = {"V": 1, "I": 3, "P": 0, "rpm": 1, "Q": 1, "level": 4, "delivery_m": 2, "suction_m": 2, "winding_C": 2, "prime": 3}  # channel -> decimals


class Fine:
    """Lets the 0.2 s supervisor control a run that is recorded every 20 ms, and keeps the peak current of each cycle."""

    def __init__(self, loop):
        self.loop, self.parts, self.ask, self.peak, self.closed = loop, [], np.zeros(len(loop.sup), bool), [], []

    def __call__(self, k, wave):
        self.peak.append(np.abs(wave[3:6]).max((0, 1)))
        self.closed.append(wave[6].mean(0))
        self.parts.append(wave.copy())
        if len(self.parts) == round(WINDOW / FINE):
            self.ask = self.loop(k // len(self.parts), np.concatenate(self.parts, axis=1))
            self.parts = []
        return self.ask


def main():
    pump, count = nominal(), len(RUNS)
    ref = learn([pump])[0]
    rows, pairs = [pump | c for _, c, _ in RUNS.values()], []
    for k, (_, _, link) in enumerate(RUNS.values()):
        down, up = Link(LINKS[link](k), k), Link(LINKS[link](100 + k), k)
        pairs.append((Reporter(down, up), Gateway(down, up)))
    methods, limits = [METHOD_OF.get(name, SITE) for name in RUNS], frozen_limits()
    # A, B and C share one set of sensor noise, and F and G another, so that they differ only where they should
    loop = Loop([IDEAL | {"noise_seed": seed} for seed in (0, 0, 0, 1, 2, 3, 3)], [ref] * count, methods, limits, links=pairs, adviser=Diagnoser())
    fine = Fine(loop)
    o = run(rows, SECONDS, window=FINE, control=fine)
    table, t = prepare(rows), (np.arange(round(SECONDS / FINE)) + 1) * FINE
    data = {}
    for k, (name, (title, case, link)) in enumerate(RUNS.items()):
        s, p = loop.sup[k], table.iloc[k]
        ticks = [x for x in loop.ticks if x[0] == k]
        channels = {c: np.round(o[c][:, k], n).tolist() for c, n in KEEP.items()}
        channels |= {"I_peak": np.round([x[k] for x in fine.peak], 2).tolist(), "closed": np.round([x[k] for x in fine.closed], 2).tolist(),
                     "angle": np.round(np.cumsum(o["rpm"][:, k]) * FINE * 2 * np.pi / 60, 2).tolist(), "litres": np.round(np.cumsum(o["Q"][:, k]) * FINE / 60, 3).tolist(),
                     "outlet_closed": np.round([p.valve_closed * float(fault(p, x)) for x in t], 2).tolist(), "suction_closed": np.round([p.suction_closed * float(fault(p, x)) for x in t], 2).tolist()}
        events = [{"t": e["t"], "state": e["to"], "rule": e["rule"], "reason": e["reason"]} for e in s.log if e["to"] != e["from"]]
        moves = [{"t": x, "what": what} for n, x, what in loop.contacts if n == k]
        advice = [{"t": e["t"], "name": e["reason"].split()[1], "confidence": float(e["reason"].split()[2])} for e in s.log if e["rule"] == "R5"]
        truth = [{"t": case[c], "what": text} for c, text in (("dip_t", "supply dips"), ("t_fault", "fault begins")) if case.get(c, NEVER) < NEVER]
        data[name] = {"run_id": name, "title": title, "note": "SIMULATION ONLY. Assumed pump values.", "step": FINE, "seconds": SECONDS, "tick": WINDOW, "link": link,
                      "units": {"V": "V per phase", "I": "A RMS", "I_peak": "A, highest in the cycle", "P": "W", "rpm": "1/min", "Q": "L/min", "level": "m", "delivery_m": "m of water", "suction_m": "m of water", "winding_C": "°C", "angle": "rad", "litres": "L"},
                      "signal": methods[k].split()[-1], "limit": round(limit_of(methods[k], ref, limits), 4), "ratio": [round(x[6], 4) for x in ticks], "channels": channels, "events": events, "contacts": moves, "advice": advice, "truth": truth, "messages": pairs[k][1].messages}
        folder = ROOT / "runs" / name
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "replay.json").write_text(json.dumps(data[name], ensure_ascii=False, separators=(",", ":")), encoding="utf8")
        print(name, [(e["t"], e["state"], e["rule"]) for e in events if e["rule"] or e["state"] == "LOCKOUT"], "advice", [(a["t"], a["name"]) for a in advice][:12], "messages", len(pairs[k][1].messages))
    glb = base64.b64encode((ROOT / "viewer/assets/pump.glb").read_bytes()).decode()
    (ROOT / "viewer/data.js").write_text("// Written by sim/export_replay.py. SIMULATION ONLY\nconst DATA = " + json.dumps({"glb": glb, "runs": data}, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf8")


if __name__ == "__main__":
    main()
