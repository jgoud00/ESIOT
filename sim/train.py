"""Data, training and tests of the advisory diagnosis. SIMULATION ONLY.

    python sim/train.py data      simulate every run -> scratch file results/rerun/diagnosis_data.pkl
    python sim/train.py fit       train, choose on validation pumps, save diagnosis_model.json
    python sim/train.py test      score once on the test pumps -> diagnosis_metrics.csv, diagnosis_confusion.csv
    python sim/train.py loop      the supervisor with and without the advice on the test pumps -> diagnosis_loop.csv

Limits set beforehand and results: 22_diagnosis.md
"""
import json
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar

from acquisition import RULES, Sensors, read
from diagnosis import CLASSES, FEATURES, HISTORY, MODEL, SIGNALS, Diagnoser, features, signals
from dynamic import OUT, RERUN, make_pumps, make_runs
from plant import NEVER, WINDOW, prepare, run
from protect import SITE, learn, limit_of, protect, violations
from scenarios import WORKERS, pump_row, to_plant
from small_test import ROOT

SPLIT = json.loads((ROOT / "configs/synthetic_split.json").read_text(encoding="utf8"))
DATA = RERUN / "diagnosis_data.pkl"
LABEL = {"healthy": "HEALTHY", "healthy normal load": "HEALTHY", "dry": "DRY_RUN", "dry start": "DRY_RUN", "outlet restricted": "OUTLET_RESTRICTED", "outlet shut": "OUTLET_RESTRICTED",
         "suction restricted": "SUCTION_RESTRICTED", "jam": "JAM", "supply level": "SUPPLY_FAULT", "supply unbalance": "SUPPLY_FAULT", "phase lost": "SUPPLY_FAULT"}


# ---------------------------------------------------------------- data

def make_set():
    """Every pump and run, drawn at random from the split file."""
    rng, count, size = np.random.default_rng(SPLIT["seed"]), SPLIT["pumps"], SPLIT["fault_size"]
    pumps = make_pumps(rng, sum(count.values()))
    d = make_runs(pumps, rng, SPLIT["runs_per_pump"])
    d["split"] = np.repeat(list(count), list(count.values()))[d.pump]
    draw = lambda name: rng.uniform(*size[name], len(d))
    is_ = lambda name: d.case == name
    d.loc[is_("healthy normal load"), "flow"] = 300.
    d["size"] = np.select([is_(c) for c in ("outlet restricted", "outlet shut", "suction restricted", "jam", "supply unbalance")],
                          [draw("outlet restricted"), 1., draw("suction restricted"), draw("jam"), draw("supply unbalance")], 0.)
    level = np.where(rng.random(len(d)) < .5, draw("low supply"), draw("high supply"))
    d.loc[is_("supply level"), "v1"], d.loc[is_("supply level"), "t_step"] = level[is_("supply level")], d.onset[is_("supply level")]
    base = [pump_row(m) for m in pumps]
    rows = to_plant(base, d)
    rows["valve_closed"] = np.where(d.case.isin(["outlet restricted", "outlet shut"]), d["size"], 0.)
    rows["suction_closed"], rows["jam"], rows["unbalance"] = (np.where(is_(c), d["size"], 0.) for c in ("suction restricted", "jam", "supply unbalance"))
    rows["t_lost"] = np.where(is_("phase lost"), d.onset, NEVER)
    rows.loc[d.case.str.startswith(("healthy", "supply", "phase")).to_numpy(), "t_fault"] = NEVER
    d["low_voltage"] = (np.minimum(d.v0, d.v1) < SPLIT["low_voltage"]) & ~is_("supply level") | is_("supply level") & (d.v0 < SPLIT["low_voltage"])
    return pumps, base, d, prepare(rows)


class Watch:
    """Reads the sensors of every run and keeps the contactors closed, whatever happens."""

    def __init__(self, specs, refs):
        self.sensors, self.refs, self.rows = Sensors(specs), refs, []

    def __call__(self, k, wave):
        seen = read(self.sensors.sample(k, wave[:6]))
        closed = wave[6].min(0) >= 1
        self.rows.append([signals(seen, r, n) + [closed[n]] for n, r in enumerate(self.refs)])
        return np.ones(len(self.refs), bool)


def watch(job):
    rows, specs, refs = job
    w = Watch(specs, refs)
    run(rows, SPLIT["seconds"], control=w)
    return np.array(w.rows, float).transpose(1, 0, 2)  # run, window, signal


def data():
    pumps, base, d, rows = make_set()
    refs = learn(base, WORKERS)
    specs = d[["gain_v", "gain_i", "angle", "noise_seed"]].to_dict("records")
    parts = np.array_split(np.arange(len(d)), WORKERS)
    with ProcessPoolExecutor(WORKERS) as pool:
        x = np.concatenate(list(pool.map(watch, [(rows.iloc[k], [specs[n] for n in k], [refs[n] for n in d.pump.iloc[k]]) for k in parts])))
    RERUN.mkdir(exist_ok=True)
    pickle.dump((d, x, refs), open(DATA, "wb"))
    print("runs", len(d), "windows", x.shape)


def windows(d, x, refs):
    """Feature rows with their label. The second after a fault begins, dips and open contacts are left out of the scores."""
    ends = np.arange(HISTORY, x.shape[1] + 1)
    t = ends * WINDOW
    last = np.stack([x[:, e - HISTORY:e] for e in ends], 0)              # end, run, window, signal
    f = features(last[..., :len(SIGNALS)].transpose(2, 3, 0, 1)).transpose(1, 2, 0)  # end, run, feature
    closed = last[..., len(SIGNALS)].min(2) >= 1
    settled = t[:, None] - HISTORY * WINDOW >= 2 - 1e-9
    begins = d.onset.where(d.case.isin(["dry", "outlet restricted", "outlet shut", "suction restricted", "jam", "supply level", "phase lost"]), 0).to_numpy()
    grown = begins + np.where(d.case == "dry", d.drain, np.where(d.case.isin(["phase lost", "supply level"]), 0, 1.)) * (begins > 0)
    before, after = t[:, None] <= begins, t[:, None] - HISTORY * WINDOW >= grown - 1e-9
    label = np.where(before, "HEALTHY", d.case.map(LABEL).to_numpy())
    label = np.where((d.case == "supply unbalance").to_numpy(), "SUPPLY_FAULT", label)
    limit = np.array([limit_of(SITE, refs[p], {}) for p in d.pump])
    e, n = np.nonzero(closed & settled & (before | after))
    w = pd.DataFrame({"run": n, "t": t[e], "label": label[e, n], "limit": limit[n]})
    for c in ("pump", "case", "split", "low_voltage", "size", "flow"):
        w[c] = d[c].to_numpy()[n]
    return w, f[e, n]


# ---------------------------------------------------------------- models

def rule_names(w, f):
    """The baseline: name the fault with the supervisor's own limits, without learning."""
    c = {k: f[:, FEATURES.index(k)] for k in ("power mean", "voltage mean", "unbalance mean", "line_highest mean", "line_lowest mean")}
    supply = (c["voltage mean"] < RULES["under_v"]) | (c["voltage mean"] > RULES["over_v"]) | (c["unbalance mean"] > RULES["unbalance"]) | (c["line_lowest mean"] < RULES["dead_line"])
    return np.select([supply, c["line_highest mean"] > RULES["over_i"], c["power mean"] <= w.limit], ["SUPPLY_FAULT", "JAM", "DRY_RUN"], "HEALTHY")


def candidates():
    from sklearn.linear_model import LogisticRegression
    from sklearn.neural_network import MLPClassifier
    from sklearn.svm import LinearSVC
    return {"logistic regression": [LogisticRegression(C=c, max_iter=2000, class_weight="balanced") for c in (.1, 1, 10)],
            "linear support vector machine": [LinearSVC(C=c, class_weight="balanced", max_iter=5000) for c in (.01, .1)],
            "small network (16)": [MLPClassifier((16,), alpha=a, max_iter=120, early_stopping=False, random_state=0) for a in (1e-3, 1e-1)],
            "large network (64, 64)": [MLPClassifier((64, 64), alpha=a, max_iter=120, random_state=0) for a in (1e-3, 1e-1)]}


def layers(m):
    if hasattr(m, "coefs_"):
        return list(zip(m.coefs_, m.intercepts_))
    return [(m.coef_.T, m.intercept_)]


def scores(m, z):
    for k, (w, b) in enumerate(layers(m)):
        z = z @ w + b
        z = np.maximum(z, 0) if k < len(layers(m)) - 1 else z
    return z


def softmax(z):
    z = np.exp(z - z.max(1, keepdims=True))
    return z / z.sum(1, keepdims=True)


def macro_f1(true, named):
    from sklearn.metrics import f1_score
    return f1_score(true, named, labels=list(CLASSES), average="macro", zero_division=0)


def fit(columns=None, quiet=False):
    """Train on training pumps, choose strength, temperature and the UNKNOWN limit on validation pumps only."""
    d, x, refs = pickle.load(open(DATA, "rb"))
    w, f = windows(d, x, refs)
    use = np.ones(len(FEATURES), bool) if columns is None else np.array([c in columns for c in FEATURES])
    train, val = ((w.split == s) & ~w.low_voltage for s in ("train", "validation"))
    mean, scale = f[train].mean(0), np.where(use, f[train].std(0) + 1e-9, 1e12)  # a huge scale switches a feature off
    y = w.label.map({c: k for k, c in enumerate(CLASSES)}).to_numpy()
    # every third window is enough: neighbours share most of their history
    pick = train & (np.arange(len(w)) % 3 == 0)
    balance = np.bincount(y[pick]).min()
    rng = np.random.default_rng(0)
    even = np.concatenate([rng.choice(np.nonzero(pick & (y == k))[0], min((y[pick] == k).sum(), 3 * balance), replace=False) for k in range(len(CLASSES))])
    z, out = (f - mean) / scale, {}
    for name, options in candidates().items():
        best = max((m.fit(z[even], y[even]) for m in options), key=lambda m: macro_f1(w.label[val], np.array(CLASSES)[scores(m, z[val]).argmax(1)]))
        s = scores(best, z[val])
        true = y[val]
        temperature = np.exp(minimize_scalar(lambda a: -np.log(softmax(s / np.exp(a))[np.arange(len(true)), true] + 1e-12).mean(), bounds=(-4, 4), method="bounded").x)
        p = softmax(s / temperature)
        sure, right = p.max(1), p.argmax(1) == true
        threshold = next((c for c in np.arange(.2, .99, .01) if right[sure >= c].mean() >= .95), .99)
        out[name] = {"model": best, "temperature": temperature, "threshold": float(threshold), "macro_f1": macro_f1(w.label[val], np.array(CLASSES)[p.argmax(1)]),
                     "coverage": (sure >= threshold).mean(), "numbers": sum(a.size + b.size for a, b in layers(best))}
        if not quiet:
            print(f"{name:32} validation macro-F1 {out[name]['macro_f1']:.3f}  T {temperature:.2f}  UNKNOWN below {threshold:.2f}  answers {out[name]['coverage']:.0%}  {out[name]['numbers']} numbers")
    return out, mean, scale, (f[train].min(0), f[train].max(0)), (w, f)


def save(m, mean, scale, span):
    room = .25 * (span[1] - span[0])
    MODEL.write_text(json.dumps({"about": "Advice only, trained on simulated pumps. SIMULATION ONLY. See 22_diagnosis.md", "features": FEATURES, "classes": list(CLASSES),
                                 "mean": mean.tolist(), "scale": scale.tolist(), "low": (span[0] - room).tolist(), "high": (span[1] + room).tolist(),
                                 "temperature": float(m["temperature"]), "threshold": m["threshold"], "layers": [(w.tolist(), b.tolist()) for w, b in layers(m["model"])]}), encoding="utf8")


def fit_all():
    out, mean, scale, span, _ = fit()
    small = {k: v for k, v in out.items() if not k.startswith("large")}
    name = max(small, key=lambda k: small[k]["macro_f1"])
    save(out[name], mean, scale, span)
    pickle.dump((out, mean, scale, name), open(RERUN / "diagnosis_fit.pkl", "wb"))
    print("chosen:", name)
    # What each group of inputs is worth, on validation pumps
    groups = {"without voltage compensation": [c for c in FEATURES if "adjusted" not in c and "misfit" not in c], "without the motor check": [c for c in FEATURES if "misfit" not in c],
              "without slope and spread": [c for c in FEATURES if c.endswith("mean")]}
    rows = [{"inputs": "all", "macro_f1": out[name]["macro_f1"], "answers": out[name]["coverage"]}]
    for g, columns in groups.items():
        o = fit(columns, quiet=True)[0][name]
        rows.append({"inputs": g, "macro_f1": o["macro_f1"], "answers": o["coverage"]})
    a = pd.DataFrame(rows).round(3)
    a.to_csv(OUT / "diagnosis_inputs.csv", index=False)
    print(a.to_string(index=False))


def test():
    from sklearn.metrics import average_precision_score, precision_recall_fscore_support
    out, mean, scale, chosen = pickle.load(open(RERUN / "diagnosis_fit.pkl", "rb"))
    w, f = windows(*pickle.load(open(DATA, "rb")))
    sets = {"test": (w.split == "test") & ~w.low_voltage, "test, low voltage never trained": (w.split == "test") & w.low_voltage}
    rows, confusion, rng = [], [], np.random.default_rng(0)
    for where, k in sets.items():
        true, g = w.label[k].to_numpy(), w.pump[k].to_numpy()
        y = np.array([CLASSES.index(c) for c in true])
        named = {"rules only": (rule_names(w[k], f[k]), None, 0.)}
        for name, m in out.items():
            p = softmax(scores(m["model"], (f[k] - mean) / scale) / m["temperature"])
            named[name] = (np.array(CLASSES)[p.argmax(1)], p, m["threshold"])
        for name, (got, p, threshold) in named.items():
            some = [np.concatenate([np.nonzero(g == u)[0] for u in rng.choice(np.unique(g), len(np.unique(g)))]) for _ in range(200)]
            spread = np.quantile([macro_f1(true[s], got[s]) for s in some], [.025, .975])
            base = {"set": where, "model": name, "windows": len(true)}
            total = {"fault": "ALL", "f1": macro_f1(true, got), "f1_low": spread[0], "f1_high": spread[1]}
            if p is not None:
                sure = p.max(1) >= threshold
                bins = np.minimum((p.max(1) * 10).astype(int), 9)
                total |= {"brier": ((p - np.eye(len(CLASSES))[y])**2).sum(1).mean(), "calibration_error": sum(abs((got == true)[bins == b].mean() - p.max(1)[bins == b].mean()) * (bins == b).mean() for b in np.unique(bins)),
                          "answers": sure.mean(), "wrong_when_answering": (got != true)[sure].mean(), "numbers": out[name]["numbers"]}
            rows.append(base | total)
            pr, rc, f1, n = precision_recall_fscore_support(true, got, labels=list(CLASSES), zero_division=0)
            for j, c in enumerate(CLASSES):
                rows.append(base | {"fault": c, "windows": n[j], "precision": pr[j], "recall": rc[j], "f1": f1[j]} | ({"pr_area": average_precision_score(y == j, p[:, j]), "answers": (p.max(1) >= threshold)[y == j].mean()} if p is not None else {}))
            shown = np.where(p.max(1) >= threshold, got, "UNKNOWN") if p is not None else got
            t = pd.crosstab(pd.Series(true, name="true"), pd.Series(shown, name="named")).reindex(index=list(CLASSES), columns=[*CLASSES, "UNKNOWN"], fill_value=0)
            confusion.append(t.reset_index().assign(set=where, model=name))
    m = pd.DataFrame(rows)
    m.round(4).to_csv(OUT / "diagnosis_metrics.csv", index=False)
    pd.concat(confusion).to_csv(OUT / "diagnosis_confusion.csv", index=False)
    pd.set_option("display.width", 250, "display.max_columns", 30)
    print(m[m.fault == "ALL"].drop(columns=["fault", "precision", "recall", "pr_area"]).round(3).to_string(index=False))
    print("chosen:", chosen)
    print(m[(m.model == chosen) & (m.fault != "ALL")][["set", "fault", "windows", "precision", "recall", "f1", "pr_area", "answers"]].round(3).to_string(index=False))
    for c in confusion:
        if c.model.iloc[0] == chosen:
            print(c.drop(columns=["model"]).to_string(index=False))
    # The learned current at normal load: is it within 5 %?
    k = (w.case == "healthy normal load") & (w.split == "test")
    r = np.abs(f[k][:, FEATURES.index("current_adjusted mean")] - 1)
    print(f"healthy current at normal load, difference from I_ref(V): 95% within {100 * np.quantile(r, .95):.1f}%, worst {100 * r.max():.1f}%")
    one, x = Diagnoser(), f[(w.split == "test").to_numpy()][:2000]
    start = time.perf_counter()
    for row in x:
        one(row)
    print(f"one answer takes {1e6 * (time.perf_counter() - start) / len(x):.0f} us on this PC; model file {MODEL.stat().st_size / 1000:.0f} kB")


def loop():
    """P3 with the real model: the supervisor on the test pumps, with and without its advice."""
    _, _, d, rows = make_set()
    refs, k = pickle.load(open(DATA, "rb"))[2], np.nonzero((d.split == "test").to_numpy())[0]
    d = d.iloc[k].reset_index(drop=True)
    specs = [s | {"advised": on} for on in (False, True) for s in d[["gain_v", "gain_i", "angle", "noise_seed"]].to_dict("records")]
    all_refs, methods = [refs[p] for p in d.pump] * 2, [SITE] * len(specs)
    _, events, history = protect(pd.concat([rows.iloc[k]] * 2, ignore_index=True), specs, all_refs, methods, SPLIT["seconds"], adviser=Diagnoser())
    bad = violations(history, specs, {}, methods, all_refs)
    trips, n, table = events[events.rule.isin(["R0", "R1", "R2", "R3", "R4"])], len(d), []
    for r in range(n):
        a, b = (list(zip(x.t, x.rule)) for x in (trips[trips.run == r], trips[trips.run == r + n]))
        r4 = min((t for t, rule in b if rule == "R4"), default=np.inf)  # from here on the two runs differ
        table.append({"case": d.case[r], "changed": [x for x in a if x[0] < r4] != [x for x in b if x[0] < r4], "without": len(a) > 0, "with": len(b) > 0, "first_by_R4": len(b) > 0 and b[0][1] == "R4",
                      "earlier_s": a[0][0] - b[0][0] if a and b else np.nan})
    t = pd.DataFrame(table).groupby("case").agg(runs=("changed", "size"), r0_to_r3_changed=("changed", "sum"), stopped_without_advice=("without", "sum"), stopped_with_advice=("with", "sum"),
                                                first_stopped_by_r4=("first_by_R4", "sum"), earlier_s_median=("earlier_s", "median"), earlier_s_max=("earlier_s", "max")).reset_index()
    t.round(2).to_csv(OUT / "diagnosis_loop.csv", index=False)
    print(t.round(2).to_string(index=False), "\nviolations", bad[:10])


if __name__ == "__main__":
    {"data": data, "fit": fit_all, "test": test, "loop": loop}[sys.argv[1]]()
