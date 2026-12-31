"""Paper figures from the saved results. Run: python sim/figures.py"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from dynamic import METHODS, OUT, ROOT, V_RATED, graz, is_dry

BLUE, ORANGE, AQUA, INK, GREY = "#257de0", "#f47230", "#00b894", "#191919", "#666666"
SIGNAL = {"current": BLUE, "power factor": ORANGE, "power": AQUA}
PAPER = ROOT / "paper"
plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": GREY,
                     "axes.labelcolor": GREY, "xtick.color": GREY, "ytick.color": GREY, "text.color": INK,
                     "axes.titlesize": 8, "axes.titlelocation": "left", "lines.linewidth": 2, "savefig.dpi": 300,
                     "font.family": "Arial"})


def save(fig, name):
    fig.savefig(PAPER / name)
    plt.close(fig)


def motor_check():
    t = graz()
    if t is None:
        return
    fig, ax = plt.subplots(1, 2, figsize=(3.45, 1.9), layout="constrained")
    for a, col, title in ((ax[0], "I", "Current (A)"), (ax[1], "P", "Input power (W)")):
        a.plot(t.V_phase / V_RATED, t[f"{col}_model"], color=BLUE, label="model")
        a.plot(t.V_phase / V_RATED, t[f"{col}_measured"], "o", color=ORANGE, ms=4, mec="white", mew=.5, label="measured")
        a.set(title=title, xlabel="Voltage (per unit)", ylim=(0, None))
        a.grid(alpha=.2)
    ax[0].legend(frameon=False)
    save(fig, "fig1_motor_check.png")


def distributions(d, limits):
    fig, ax = plt.subplots(2, 2, figsize=(3.45, 3.1), layout="constrained")
    for a, m in zip(ax.flat, ("fixed current", "adjusted current", "adjusted power factor", "fixed power")):
        bins = np.linspace(.1, 1.3, 61)
        for mask, c, label in ((d.case == "healthy", BLUE, "healthy"), (is_dry(d), ORANGE, "dry")):
            a.hist(d.loc[mask, m], bins, color=c, alpha=.6, weights=np.full(mask.sum(), 100 / mask.sum()), label=label)
        a.axvline(limits[m], color=INK, lw=1)
        a.set_title(m.capitalize())
        a.set_yticks([])
        a.spines["left"].set_visible(False)
    ax[0, 0].legend(frameon=False, loc="upper left")
    ax[0, 1].annotate("limit", (limits["adjusted current"], ax[0, 1].get_ylim()[1] * .93), xytext=(-3, 0),
                      textcoords="offset points", ha="right", color=GREY)
    fig.supxlabel("Signal divided by healthy reference", fontsize=8, color=GREY)
    save(fig, "fig2_distributions.png")


def tradeoff(d):
    fig, a = plt.subplots(figsize=(3.45, 2.5), layout="constrained")
    h, f = d[d.case == "healthy"], d[is_dry(d)]
    grid = np.linspace(0, 1.4, 1401)
    for m in METHODS:
        kind, signal = m.split(" ", 1)
        miss = np.array([(f[m] > x).mean() for x in grid]) * 100
        false = np.array([(h[m] <= x).mean() for x in grid]) * 100
        a.plot(miss, false, color=SIGNAL[signal], ls="--" if kind == "fixed" else "-", label=m.capitalize())
    a.set(xlim=(0, 15), ylim=(-1, 100), xlabel="Missed dry runs (%)", ylabel="False trips, healthy runs (%)")
    a.grid(alpha=.2)
    a.legend(frameon=False)
    save(fig, "fig3_tradeoff.png")


def by_condition(d, limits):
    h = d[d.case == "healthy"].assign(top=d[["set_v0", "set_v1"]].max(axis=1))
    fig, ax = plt.subplots(1, 2, figsize=(3.45, 2.3), sharey=True, layout="constrained")
    for a, col, edges, label in ((ax[0], "set_flow", [100, 150, 200, 250, 300, 380], "Set water flow (L/min)"),
                                 (ax[1], "top", [.8, .9, 1, 1.05, 1.1, 1.15], "Highest set voltage (pu)")):
        mid = [(x + y) / 2 for x, y in zip(edges, edges[1:])]
        for m in METHODS[:5]:
            kind, signal = m.split(" ", 1)
            rate = (h[m] <= limits[m]).groupby(pd.cut(h[col], edges)).mean() * 100
            a.plot(mid, rate, "--o" if kind == "fixed" else "-o", ms=3, color=SIGNAL[signal], label=m.capitalize(), clip_on=False)
        a.set(xlabel=label, ylim=(0, 100))
        a.grid(alpha=.2)
    ax[0].set_ylabel("False trips (%)")
    fig.legend(*ax[0].get_legend_handles_labels(), loc="outside upper center", ncol=2, frameon=False, fontsize=7)
    save(fig, "fig4_conditions.png")


if __name__ == "__main__":
    runs = pd.read_csv(OUT / "exact_runs.csv")  # the frozen export is rounded, which changes four decisions
    frozen = pd.read_csv(OUT / "limits.csv", index_col="method").limit
    motor_check()
    distributions(runs, frozen)
    tradeoff(runs)
    by_condition(runs, frozen)
