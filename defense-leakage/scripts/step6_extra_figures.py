"""Two extra Step 6 sensitivity charts.
  1. step6_speccurve.png - specification curve: every one-change run, sorted, with what changed underneath.
  2. step6_windows.png   - every possible event window (start x end, days -10..+10) in one triangle.
Reads data/full/step6_grid.csv and step6_deal_paths.csv. Run: python step6_extra_figures.py"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "full"
OUT = ROOT.parent / "assets" / "defense-leakage"
INK, INK2, MUTED, GRID, BAND2 = "#0b0b0b", "#52514e", "#8a8984", "#e4e3df", "#d3d2cc"
BLUE, ORANGE, PURPLE = "#2a78d6", "#eb6834", "#6250d6"
BG = "#fcfcfb"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12, "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                     "figure.facecolor": BG, "axes.facecolor": BG})
Z05 = 1.645  # one-sided 5% cut-off for the Average test

GROUPS = [  # (label shown, groups in step6_grid.csv)
    ("Return model", ["Normal-return model"]),
    ("Window length", ["Window (A5)"]),
    ("Day 0 shifted", ["Date (A1/A2)"]),
    ("Deal type", ["Announced? (A1)"]),
    ("Deal size", ["Size cut-off (A3)"]),
    ("Surprise", ["Surprise (A9)"]),
    ("Time period", ["Period"]),
    ("Isolated deals", ["Independence (A7)"]),
    ("Earnings screen", ["Earnings screen (A6)"]),
    ("Drop one firm", ["Drop one firm"]),
    ("Estimation window", ["Estimation window"]),
    ("Null / calibration", ["Calibration"]),
]


def spec_curve():
    g = pd.read_csv(DATA / "step6_grid.csv")
    g = g[g.model != "V2"].copy()  # volume is a different measure; keep price runs only
    g = g.sort_values("avg_z").reset_index(drop=True)
    x = np.arange(len(g))
    main = g.group == "Main run"
    noscreen = g.variation.str.startswith("No screen")

    fig, (ax, bx) = plt.subplots(2, 1, figsize=(14, 9.2), sharex=True,
                                 gridspec_kw={"height_ratios": [1.15, 1], "hspace": 0.06})
    # --- top: the result of every run
    ax.axhspan(Z05, 4, color=ORANGE, alpha=0.10, lw=0)
    ax.axhspan(-4, -Z05, color=PURPLE, alpha=0.08, lw=0)
    ax.axhline(0, color=INK2, lw=0.8)
    for y in (Z05, -Z05):
        ax.axhline(y, color=INK2, lw=1, ls="--")
    ax.text(0.3, 3.55, "Leak zone: deals ran up more than chance allows (one-sided p < 0.05)",
            color=INK, fontsize=11, va="top", weight="bold")
    ax.text(0.3, -3.55, "Drift-down zone: deals fell more than chance (the Step 6 dating-limit item)",
            color=INK, fontsize=11, va="bottom")
    ax.vlines(x, 0, g.avg_z, color=BAND2, lw=1.2, zorder=1)
    ax.scatter(x[~main], g.avg_z[~main], s=62, color=BLUE, edgecolor=BG, lw=1.5, zorder=3,
               label="One-change run (44)")
    ax.scatter(x[main], g.avg_z[main], s=170, marker="D", color=INK, edgecolor=BG, lw=1.5, zorder=4,
               label="Main run: M4, days −10..−1, 426 deals")
    ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(0.18, 0.66), fontsize=10.5)
    for i in np.where(noscreen)[0]:
        ax.annotate("Highest: earnings screen removed\n(earnings news leaks in)", (x[i], g.avg_z[i]),
                    xytext=(-40, 16), textcoords="offset points", ha="right", va="bottom", fontsize=10, color=INK2,
                    arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.9))
    low = g.avg_z.idxmin()
    ax.annotate(f"Lowest: {g.variation[low]}", (x[low], g.avg_z[low]), xytext=(14, -6),
                textcoords="offset points", fontsize=10, color=INK2, va="center")
    ax.set_ylim(-4, 4)
    ax.set_ylabel("Average-test z score\n(above 0 = run-up before news)")
    ax.set_title("Every way we re-ran the study: no run lands in the leak zone", loc="left",
                 weight="bold", fontsize=14)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)

    # --- bottom: what changed in each run
    rows = [lab for lab, _ in GROUPS]
    ymap = {grp: r for r, (_, grps) in enumerate(GROUPS) for grp in grps}
    for r in range(len(rows)):
        if r % 2 == 0:
            bx.axhspan(r - 0.5, r + 0.5, color=GRID, alpha=0.45, lw=0)
    for i, row in g.iterrows():
        if row.group == "Main run":
            bx.axvline(i, color=INK, lw=1, ls=":", alpha=0.6)
            continue
        bx.scatter(i, ymap[row.group], s=58, color=INK2, zorder=3)
    bx.set_yticks(range(len(rows)), rows)
    bx.set_ylim(len(rows) - 0.5, -0.5)
    bx.set_ylabel("What was changed\n(one thing per run)")
    bx.set_xticks([])
    bx.set_xlabel("Runs, sorted from lowest to highest z score  (dotted line = main run)")
    bx.spines["bottom"].set_visible(False)
    fig.subplots_adjust(left=0.17, right=0.98, top=0.95, bottom=0.06)
    fig.savefig(OUT / "step6_speccurve.png", dpi=130)
    plt.close(fig)
    return g


def window_triangle():
    p = pd.read_csv(DATA / "step6_deal_paths.csv")
    w = p.pivot(index="i", columns="day", values="ar") * 100
    days = list(w.columns)
    n = len(w)
    t = np.full((len(days), len(days)), np.nan)
    car = np.full_like(t, np.nan)
    for ia, a in enumerate(days):
        for ib, b in enumerate(days):
            if b < a:
                continue
            c = w.loc[:, a:b].sum(axis=1)
            car[ia, ib] = c.mean()
            t[ia, ib] = c.mean() / (c.std() / np.sqrt(n))

    cmap = LinearSegmentedColormap.from_list("pd", [PURPLE, "#f1f0ec", ORANGE])
    fig, ax = plt.subplots(figsize=(11.5, 9.6))
    ax.spines[["left", "bottom"]].set_visible(False)
    im = ax.imshow(t, cmap=cmap, norm=TwoSlopeNorm(0, -3, 3), origin="upper",
                   extent=(days[0] - 0.5, days[-1] + 0.5, days[-1] + 0.5, days[0] - 0.5))
    # cell gaps
    for k in np.arange(days[0] - 0.5, days[-1] + 1, 1):
        ax.axhline(k, color=BG, lw=1.2)
        ax.axvline(k, color=BG, lw=1.2)
    # "before the news" block: windows that end on day -1 or earlier
    ax.add_patch(Rectangle((-10.5, -10.5), 10, 10, fill=False, ec=INK, lw=1.6, ls="--"))
    ax.text(-10.3, -0.75, "Before the news (window ends by day −1)", fontsize=10.5, color=INK, weight="bold")
    # mark cells beyond the 95% line
    for ia, a in enumerate(days):
        for ib, b in enumerate(days):
            if np.isfinite(t[ia, ib]) and abs(t[ia, ib]) >= 1.96:
                ax.text(b, a, f"{car[ia, ib]:+.1f}%", ha="center", va="center", fontsize=7.5,
                        color="white", weight="bold")
    # main window
    ax.add_patch(Rectangle((-1.5, -10.5), 1, 1, fill=False, ec=INK, lw=2.6))
    ax.annotate("Main test window\ndays −10..−1\n(−0.25%, z −1.4)", (-1, -10), xytext=(3.2, -8.4),
                fontsize=10.5, color=INK, arrowprops=dict(arrowstyle="->", color=INK, lw=1.1))
    ax.axvline(-0.5, color=INK2, lw=0)  # keep limits tidy
    ax.set_xticks(days[::2])
    ax.set_yticks(days[::2])
    ax.set_xlabel("Window END day  (0 = first trading day after the announcement)")
    ax.set_ylabel("Window START day")
    ax.set_title("Every possible event window, 231 in all: none shows a run-up", loc="left",
                 weight="bold", fontsize=14)
    ax.text(-10.3, 9.6, "Each cell = average abnormal return of all 426 deals\nfrom START day through END day."
            "\nNumbers shown only where |t| ≥ 1.96.", ha="left", va="bottom", fontsize=10.5, color=INK2)
    cb = fig.colorbar(im, ax=ax, shrink=0.72, pad=0.02, ticks=[-3, -1.96, 0, 1.96, 3])
    cb.ax.set_yticklabels(["−3  fell", "−1.96", "0", "+1.96", "+3  rose"])
    cb.set_label("t statistic across deals (orange = stocks rose)", color=INK)
    cb.outline.set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "step6_windows.png", dpi=130)
    plt.close(fig)
    return t, car


if __name__ == "__main__":
    g = spec_curve()
    t, car = window_triangle()
    print("runs:", len(g), "max z", round(g.avg_z.max(), 2), "min z", round(g.avg_z.min(), 2))
    print("window t range", round(np.nanmin(t), 2), round(np.nanmax(t), 2), "cells |t|>=1.96:",
          int(np.sum(np.abs(np.nan_to_num(t)) >= 1.96)))
