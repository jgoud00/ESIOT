"""Exploratory: does a power limit stop healthy pumps at the low flows a real farm used?

Writes results/low_flow.csv, and results/low_flow_setting.csv where each pump's limit is set at 75 instead of 100 L/min.
Steady running only. Not one of the frozen tests: no limit was set beforehand.
"""
from concurrent.futures import ThreadPoolExecutor

from protect import *

FLOWS, VOLTS, PUMPS = (60, 70, 75, 80, 85, 90, 100), (.85, 1., 1.15), 100
FARM = (75, 80, 85, 90)

if __name__ == "__main__":
    base = [pump_row(m) for m in make_pumps(np.random.default_rng(3001), PUMPS)]
    at = lambda flows, volts, **k: [r | {"flow": f, "v0": v, "v1": v} | k for r in base for f in flows for v in volts]
    healthy, dry = at(FLOWS, VOLTS), at((75, 300), VOLTS, prime0=0.)
    setting = at((75,), REF_V, wear=0., tw0=20., tf0=20.)
    with ThreadPoolExecutor() as pool:  # independent, so they run side by side
        refs = pool.submit(learn, base, max(WORKERS // 2, 1))
        out = pool.submit(run, healthy + dry + setting, 3, workers=max(WORKERS // 2, 1)).result()
        refs = refs.result()

    P, Q = out["P"][-1], out["Q"][-1]
    a, b = len(healthy), len(healthy) + len(dry)
    normal = np.array([np.polyval(r["P"], 1.) for r in refs])
    ratio, flow = P[:a].reshape(PUMPS, len(FLOWS), -1) / normal[:, None, None], Q[:a].reshape(PUMPS, len(FLOWS), -1)
    dry, low = P[a:b].reshape(PUMPS, -1) / normal[:, None], P[b:].reshape(PUMPS, -1)
    limit = {RULES["low_flow"]: np.array([limit_of(SITE, r, {}) for r in refs]),
             75: np.array([limit_of(SITE, r | {"low": np.polyfit(REF_V, p, 2)}, {}) for r, p in zip(refs, low)])}

    below = ratio <= limit[RULES["low_flow"]][:, None, None]
    table = pd.DataFrame([{
        "flow_setting_L_min": f, "flow_min": flow[:, j].min().round(1), "flow_max": flow[:, j].max().round(1),
        "lowest_power_share": ratio[:, j].min().round(3), "readings": ratio[:, j].size,
        "below_own_limit_pct": round(100 * below[:, j].mean(), 1),
        "below_fixed_limit_pct": round(100 * (ratio[:, j] <= .545).mean(), 1),
        "pumps_ever_below_own_limit": int(below[:, j].any(axis=1).sum()),
    } for j, f in enumerate(FLOWS)])
    farm = ratio[:, [FLOWS.index(f) for f in FARM]].reshape(PUMPS, -1)
    settings = pd.DataFrame([{
        "limit_set_at_L_min": s, "limit_min": x.min().round(3), "limit_max": x.max().round(3),
        "healthy_readings_75_to_90": farm.size, "healthy_below_pct": round(100 * (farm <= x[:, None]).mean(), 1),
        "dry_readings": dry.size, "dry_above_limit_pct": round(100 * (dry > x[:, None]).mean(), 1), "highest_dry_share": dry.max().round(3),
    } for s, x in limit.items()])
    for name, t in (("low_flow", table), ("low_flow_setting", settings)):
        t.to_csv(f"results/{name}.csv", index=False, lineterminator="\n")
        print(t.to_string(index=False))
