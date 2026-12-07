"""Figures for the random-date trace test (trace_test.py). Run: python trace_figures.py
Reads data/full/trace_*.csv, writes assets/defense-leakage/trace_*.png."""
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "full"
OUT = ROOT.parent / "assets" / "defense-leakage"
INK, INK2, MUTED, GRID, BAND, BAND2 = "#0b0b0b", "#52514e", "#8a8984", "#e4e3df", "#e9e8e4", "#d3d2cc"
BLUE, ORANGE, GREEN, YELLOW, PURPLE = "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#6250d6"
BG = "#fcfcfb"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12, "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                     "figure.facecolor": BG, "axes.facecolor": BG})
ORDER = ["LMT", "RTX", "NOC", "GD", "HII", "LHX", "LDOS", "BA", "TXT"]
NAMES = {"LMT": "Lockheed", "RTX": "RTX", "NOC": "Northrop", "GD": "General Dynamics", "HII": "Huntington Ingalls",
         "LHX": "L3Harris", "LDOS": "Leidos", "BA": "Boeing", "TXT": "Textron"}
S = json.loads((DATA / "trace_summary.json").read_text())
M = S["main"]


def style(ax, axis="y"):
    ax.grid(axis=axis, color=GRID, lw=0.8)
    ax.set_axisbelow(True)


def fan():
    """Random-date traces (matched firm mix) as grey bands; real deals' spread as blue lines."""
    p = pd.read_csv(DATA / "trace_paths.csv")
    days = list(range(-15, 0))
    cols = [f"d{k}" for k in days]
    # cumulative from the start of the trace: the stored cumsum starts at day -15, so it already is
    r = p[p.kind == "random"][cols] * 100
    d = p[p.kind == "deal"][cols] * 100
    fig, ax = plt.subplots(figsize=(11, 6))
    style(ax)
    rq = r.quantile([.05, .25, .5, .75, .95])
    dq = d.quantile([.05, .25, .5, .75, .95])
    ax.fill_between(days, rq.loc[.05], rq.loc[.95], color=BAND, lw=0, label="Random dates: middle 90%")
    ax.fill_between(days, rq.loc[.25], rq.loc[.75], color=BAND2, lw=0, label="Random dates: middle 50%")
    ax.plot(days, rq.loc[.5], color=INK2, lw=2, ls="--", label="Random dates: median")
    ax.plot(days, dq.loc[.5], color=BLUE, lw=2.6, marker="o", ms=4, label="Real deals: median")
    for q, lab in ((.05, "Real deals: 5th / 95th / 25th / 75th percentile"), (.95, None), (.25, None), (.75, None)):
        ax.plot(days, dq.loc[q], color=BLUE, lw=1.3, alpha=.8, label=lab)
    ax.axhline(0, color=INK2, lw=.8)
    for q in (.05, .95):
        ax.annotate(f"deals {int(q*100)}th: {dq.loc[q].iloc[-1]:+.1f}%", (-1, dq.loc[q].iloc[-1]), xytext=(6, 0),
                    textcoords="offset points", va="center", fontsize=10, color=INK)
        ax.annotate(f"random {int(q*100)}th: {rq.loc[q].iloc[-1]:+.1f}%", (-1, rq.loc[q].iloc[-1]), xytext=(6, -14 if q == .05 else 14),
                    textcoords="offset points", va="center", fontsize=10, color=INK2)
    ax.set_xlim(-15.3, 1.8)
    ax.set_xticks(days)
    ax.set_xlabel("Trading days before the deal is public (day 0)")
    ax.set_ylabel("Cumulative abnormal return from day −15 (%)")
    ax.set_title(f"15-day traces: {M['n']} real deals vs. {len(r):,} random dates from the same firms", loc="left", weight="bold", fontsize=13)
    ax.legend(frameon=False, loc="upper left", fontsize=10, ncol=2)
    fig.tight_layout()
    fig.savefig(OUT / "trace_fan.png", dpi=130)
    plt.close(fig)
    return dq, rq


def ranks():
    b = pd.read_csv(DATA / "trace_rank_bins.csv")
    fig, ax = plt.subplots(figsize=(11, 5.6))
    style(ax)
    x = (b.bin_lo + 2.5).values
    colors = [PURPLE if i == 0 else ORANGE if i == len(b) - 1 else BLUE for i in range(len(b))]
    ax.bar(x, b.deals, width=4.4, color=colors, alpha=.92, zorder=2)
    ax.axhspan(b.chance_lo.median(), b.chance_hi.median(), color=BAND2, alpha=.7, lw=0, zorder=1,
               label=f"90% chance range for any one bar ({b.chance_lo.median():.0f}–{b.chance_hi.median():.0f})")
    ax.axhline(b.expected.iloc[0], color=INK, lw=1.2, ls="--", zorder=4, label=f"Chance: {b.expected.iloc[0]:.1f} deals per bar")
    for i in (0, len(b) - 1):
        ax.annotate(f"{int(b.deals.iloc[i])}", (x[i], b.deals.iloc[i]), xytext=(0, 4), textcoords="offset points", ha="center", fontsize=11, weight="bold")
    ax.text(x[-1], -3.2, "top 5%\n(run-up)", ha="center", va="top", fontsize=10)
    ax.text(x[0], -3.2, "bottom 5%\n(drop)", ha="center", va="top", fontsize=10)
    ax.set_xlim(0, 100)
    ax.set_xticks(range(0, 101, 10))
    ax.set_xlabel("Where each deal's trace ranks among its firm's random-date traces (percentile)", labelpad=30)
    ax.set_ylabel("Number of deals")
    ax.set_title(f"{M['n']} deals by percentile rank: a leak would pile deals up at the right end", loc="left", weight="bold", fontsize=13)
    ax.legend(frameon=False, loc="upper center", fontsize=10.5)
    fig.tight_layout()
    fig.savefig(OUT / "trace_ranks.png", dpi=130)
    plt.close(fig)


def counts():
    nc = pd.read_csv(DATA / "trace_null_counts.csv")
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.8), sharey=True)
    for ax, col, real, p, title, c in ((axs[0], "k_up", M["k_up"], M["p_up_sim"], "Top 5% (run-ups)", ORANGE),
                                      (axs[1], "k_dn", M["k_dn"], M["p_dn_sim"], "Bottom 5% (drops)", PURPLE)):
        style(ax)
        v = nc[col].value_counts(normalize=True).sort_index() * 100
        ax.bar(v.index, v.values, width=.8, color=BAND2, zorder=2, label="10,000 studies of random dates")
        ax.axvline(real, color=c, lw=3, zorder=3, label=f"Real deals: {real}")
        ax.axvline(M["expected"], color=INK, lw=1.2, ls="--", zorder=3, label=f"Chance: {M['expected']:.1f}")
        ax.set_title(f"{title}: {real} deals, p = {p:.2f}", loc="left", weight="bold", fontsize=12.5)
        ax.set_xlabel("Deals landing in that 5% tail (of 323)")
        ax.legend(frameon=False, fontsize=10, loc="upper right")
    axs[0].set_ylabel("% of simulated studies")
    fig.tight_layout()
    fig.savefig(OUT / "trace_counts.png", dpi=130)
    plt.close(fig)


def firms():
    f = pd.read_csv(DATA / "trace_firms.csv").set_index("firm").loc[ORDER[::-1]]
    fig, ax = plt.subplots(figsize=(11, 6))
    style(ax, "x")
    y = np.arange(len(f))
    ax.hlines(y, f.null_lo, f.null_hi, color=BAND2, lw=10, zorder=1, label="90% chance range")
    ax.scatter(f.expected, y, marker="|", s=260, color=INK, zorder=2, label="Chance (5% of the firm's deals)")
    ax.scatter(f.k_up, y, s=80, color=BLUE, zorder=3, edgecolor=BG, lw=2, label="Real: deals in the firm's top 5%")
    for i, (t, r) in enumerate(f.iterrows()):
        ax.text(f.null_hi.max() + 0.8, i, f"{r.k_up:.0f} of {r.n:.0f}   p = {r.p_up:.2f}", va="center", fontsize=10.5)
    ax.set_yticks(y)
    ax.set_yticklabels([NAMES[t] for t in f.index])
    ax.set_xlim(-0.5, f.null_hi.max() + 4.5)
    ax.set_xlabel("Deals whose trace beats 95% of the firm's own random dates")
    ax.set_title(f"By company: no firm has more top-5% deals than chance (adjusted p = {M['firm_min_p_adj']:.2f})", loc="left", weight="bold", fontsize=12.5)
    ax.legend(frameon=False, fontsize=10, loc="upper center", bbox_to_anchor=(0.45, -0.13), ncol=3)
    fig.tight_layout()
    fig.savefig(OUT / "trace_firms.png", dpi=130)
    plt.close(fig)


def power():
    p = pd.read_csv(DATA / "trace_power.csv")
    sh = p[p.kind == "share"]
    fig, ax = plt.subplots(figsize=(11, 5.2))
    style(ax)
    for delta, ls in ((5.0, "-"), (3.0, "--")):
        s = sh[sh.delta_pct == delta]
        ax.plot(s.frac * 100, s.top5_count * 100, color=ORANGE, lw=2.4, ls=ls, marker="o", ms=6, label=f"Top-5% count, leaking deals +{delta:.0f}%")
        ax.plot(s.frac * 100, s.mean_rank * 100, color=BLUE, lw=2, ls=ls, marker="s", ms=5, label=f"Mean rank, leaking deals +{delta:.0f}%")
    ax.axhline(80, color=INK2, lw=1, ls="--")
    ax.axhline(5, color=INK2, lw=1, ls=":")
    ax.text(21.2, 80, "80%", va="center", fontsize=10)
    ax.text(21.2, 5, "5% false alarm", va="center", fontsize=10)
    ax.set_xlim(0, 25)
    ax.set_ylim(0, 102)
    ax.set_xlabel("Share of deals given a planted run-up (%)")
    ax.set_ylabel("Studies flagged (%)")
    ax.set_title("Method check: planted run-ups in random-date studies, how often each test catches them", loc="left", weight="bold", fontsize=12.5)
    ax.legend(frameon=False, fontsize=10, loc="upper left")
    fig.tight_layout()
    fig.savefig(OUT / "trace_power.png", dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    dq, rq = fan()
    print("deal quantiles at day -1:", dq[f"d-1"].round(2).to_dict(), "random:", rq["d-1"].round(2).to_dict())
    ranks(); counts(); firms(); power()
    print("done")
