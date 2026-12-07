"""Random-date trace test: the main test (revision of Steps 4-5, 2026-12).

Idea (instructor feedback): do not decide in advance what counts as "anomalous" trading. Instead, pick
random dates from each company's own history, across all years, and build the 15-trading-day trace
before each one. That gives the distribution of what a normal 15-day stretch looks like for that stock.
Then ask: do the traces before real deals land in the extreme part of that distribution more often than
they should? If deals are ordinary, 5% of them land in the top 5% (and 5% in the bottom 5%), and their
percentile ranks are spread evenly from 0 to 100.

Definitions
  trace         days -15..-1 before day 0 (day 0 = first trading day the deal is public). Day 0 itself is
                not in the trace, so the public reaction cannot count as "extreme".
  trace value   the trace's cumulative abnormal return (model M4: SPY + peer index, fit on days -250..-41),
                divided by the stock's own estimation-window noise x sqrt(15) so calm and wild years
                (e.g. 2020) are on the same scale. The raw % version is run as a check.
  random dates  EVERY trading day of the firm, Jan 2010 - Oct 2026, that passes exactly the screens a deal
                passes: no earnings release in days -15..+5, no deal of the firm (>= 1% of revenue) with day 0
                in days -15..0, enough price history to fit the model. (Check: also no deal in the 15 days after.)
  deals         every deal >= 1% of prior-year revenue; same-firm deals on the same trading day are one deal;
                a deal is kept only if no other same-firm deal had its day 0 in days -15..-1 (otherwise its
                trace would contain that deal's public reaction); earnings screen -15..+5.
  comparison    each deal is ranked only against its own firm's random dates with the same quarter-end
                status (53% of deals fall in Mar/Jun/Sep/Dec), pooled across all years.

Tests (one null for all of them, see below)
  Top-5% count    deals whose trace beats 95% of their firm's random traces; chance = 5% of deals.
  Bottom-5% count same at the low end (a drop, the opposite of a leak).
  Mean rank       average percentile rank of the deals; chance = 50.
  By firm         each firm's top-5% count; the smallest firm p is judged against the smallest of 9 on
                  random dates (pays for looking at 9 firms).
  Even spread     chi-square of the 20 five-point percentile bins (are ranks uniform?).

Null: simulated studies. Each deal is replaced by a random date drawn from its own firm's matched random
dates (leaving that date out of its own comparison set), 10,000 times. For the top-5% count this is the
exact binomial test, which is reported beside it. Dependence check: deals on the same trading day are moved
together to one random date (the firms' residual moves are correlated, r from -0.68 to +0.38, average about
0); the chance range is the same width, so independence is a fair approximation. A first version chained
every deal within 15 days into one block; those long blocks could only land on a few special dates and the
null came out biased (11 expected top-5% deals instead of 16), so it was dropped.

Run: python trace_test.py      (about 5 minutes)
Outputs: data/full/trace_*.csv, trace_summary.json, trace_log.txt (stdout)
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binom, chi2

sys.path.insert(0, str(Path(__file__).resolve().parent))
import full_study as fs  # noqa: E402

DATA = Path(__file__).resolve().parents[1] / "data" / "full"
TRACE = (-15, -1)          # main trace
EARN_SCREEN = (-15, 5)     # earnings release in these days -> left out (deals and random dates alike)
STRICT_GAP = 15            # check: also keep random dates this many trading days BEFORE any deal out
ALPHA = 0.05               # "extreme" = top (or bottom) 5%
S_MAIN, S_SENS = 10000, 4000
rng = np.random.default_rng(20261207)


# --------------------------------------------------------------------------- abnormal returns, every day
def rolling_traces(ret, logv, peers, t, windows):
    """Trace values for firm t with day 0 = every trading day, computed with prefix sums.

    Same estimation rule as full_study.series (rows d0-250..d0-41, finite returns, >= 120 rows) and
    the same models. Returns dict[(model, window)] -> (car, sd) arrays of length n (NaN if not computable).
    """
    n = len(ret)
    y = ret[t].values
    m = ret["SPY"].values
    i_ = ret["ITA"].values
    p = peers[t].values
    ok = np.isfinite(y) & np.isfinite(m) & np.isfinite(i_) & np.isfinite(p)
    lv, ls = logv[t].values, logv["SPY"].values
    yz, mz, pz = (np.where(ok, a, 0.0) for a in (y, m, p))
    lvz, lsz = np.where(ok, lv, 0.0), np.where(ok, ls, 0.0)

    def pre(a):
        return np.concatenate([[0.0], np.cumsum(a)])

    # prefix sums over estimation rows (ok rows only)
    P = {k: pre(v) for k, v in dict(c=ok.astype(float), y=yz, m=mz, p=pz, yy=yz * yz, mm=mz * mz, pp=pz * pz,
                                    ym=yz * mz, yp=yz * pz, mp=mz * pz, d1=(yz - mz), d1s=(yz - mz) ** 2,
                                    dv=(lvz - lsz), dvs=(lvz - lsz) ** 2).items()}
    d0 = np.arange(n)
    lo = np.maximum(1, d0 + fs.EST0)
    hi = d0 + fs.EST1
    valid = (hi - lo >= fs.ESTMIN) & (d0 + fs.DAYS[0] >= 1) & (d0 + fs.DAYS[-1] < n)
    hi1 = np.clip(hi + 1, 0, n)
    lo_c = np.clip(lo, 0, n)

    def S(k):
        return P[k][hi1] - P[k][lo_c]

    N = S("c")
    valid &= N >= fs.ESTMIN
    out = {}
    Nn = np.where(valid, N, np.nan)
    # M1 market-adjusted: sd = std(y - m), ddof 1
    sd_m1 = np.sqrt((S("d1s") - S("d1") ** 2 / Nn) / (Nn - 1))
    # M2 / M4 by normal equations (batched 2x2 / 3x3)
    Sy, Sm, Sp = S("y"), S("m"), S("p")
    XtX4 = np.stack([np.stack([Nn, Sm, Sp], -1), np.stack([Sm, S("mm"), S("mp")], -1), np.stack([Sp, S("mp"), S("pp")], -1)], -2)
    Xty4 = np.stack([Sy, S("ym"), S("yp")], -1)
    XtX2 = XtX4[:, :2, :2]
    Xty2 = Xty4[:, :2]
    good = valid & np.isfinite(XtX4).all(axis=(1, 2))
    b4 = np.full((n, 3), np.nan)
    b2 = np.full((n, 2), np.nan)
    b4[good] = np.linalg.solve(XtX4[good], Xty4[good][..., None])[..., 0]
    b2[good] = np.linalg.solve(XtX2[good], Xty2[good][..., None])[..., 0]
    rss4 = S("yy") - (b4 * Xty4).sum(1)
    rss2 = S("yy") - (b2 * Xty2).sum(1)
    sd_m4 = np.sqrt(rss4 / (Nn - 3))
    sd_m2 = np.sqrt(rss2 / (Nn - 2))
    # V2: sd of (lv - ls) over estimation rows; normal level = est means
    sd_v2 = np.sqrt((S("dvs") - S("dv") ** 2 / Nn) / (Nn - 1))
    mean_dv = S("dv") / Nn

    # event-window sums (all rows; a NaN anywhere inside the window makes that window NaN, as in series())
    def wpre(a):
        return np.concatenate([[0.0], np.cumsum(np.nan_to_num(a, nan=0.0))])
    W = dict(y=wpre(y), m=wpre(m), p=wpre(p), lv=wpre(lv), ls=wpre(ls))
    nanc = wpre((~(np.isfinite(y) & np.isfinite(m) & np.isfinite(p) & np.isfinite(lv) & np.isfinite(ls))).astype(float))
    for wname, (a, b) in windows.items():
        L = b - a + 1
        s0 = np.clip(d0 + a, 0, n)
        s1 = np.clip(d0 + b + 1, 0, n)
        hole = (nanc[s1] - nanc[s0]) > 0
        wy, wm, wp = (np.where(hole, np.nan, W[k][s1] - W[k][s0]) for k in ("y", "m", "p"))
        car_m1 = wy - wm
        car_m2 = wy - (b2[:, 0] * L + b2[:, 1] * wm)
        car_m4 = wy - (b4[:, 0] * L + b4[:, 1] * wm + b4[:, 2] * wp)
        car_v2 = np.where(hole, np.nan, (W["lv"][s1] - W["lv"][s0]) - (W["ls"][s1] - W["ls"][s0]) - L * mean_dv)
        for mod, car, sd in (("M1", car_m1, sd_m1), ("M2", car_m2, sd_m2), ("M4", car_m4, sd_m4), ("V2", car_v2, sd_v2)):
            car = np.where(valid, car, np.nan)
            out[(mod, wname)] = (car, np.where(valid, sd, np.nan))
    return out


def check_against_series(ret, logv, peers, tr, firms, dates, k=40):
    """Spot-check the prefix-sum traces against full_study.series (the code every earlier step used)."""
    worst = 0.0
    for _ in range(k):
        t = firms[rng.integers(len(firms))]
        j = int(rng.integers(300, len(dates) - 12))
        s = fs.series(ret, logv, peers, t, j)
        for mod in ("M1", "M2", "M4", "V2"):
            car, sd = tr[t][(mod, "pre15")]
            if s is None:
                assert not np.isfinite(car[j]), (t, j, mod)
                continue
            ar, sd0 = s[mod]
            car0 = ar[(fs.DAYS >= -15) & (fs.DAYS <= -1)].sum()
            worst = max(worst, abs(car0 - car[j]), abs(sd0 - sd[j]))
    print(f"check vs full_study.series on {k} random firm-days: max abs difference {worst:.2e}")
    assert worst < 1e-9
    return worst


# --------------------------------------------------------------------------- samples
def build_samples(st, tr, gap_after=0):
    """Deals and random-date eligibility.

    A random date passes exactly the screens a deal passes: no deal of the firm with day 0 in days -15..0
    (so the trace holds no deal news and the date itself is not a deal), no earnings release in -15..+5,
    model computable. gap_after > 0 also keeps random dates that many trading days BEFORE any deal out
    (a stricter check: then a random trace can never overlap the run-up window of a coming deal).
    """
    dates, E = st["dates"], st["E"]
    n = len(dates)
    ev = st["ev_all"].copy()
    yr = np.array([d.year for d in dates])
    qe = np.array([d.month % 3 == 0 for d in dates])
    start_idx = {t: dates.searchsorted(pd.Timestamp(fs.START.get(t, fs.STUDY_START))) for t in fs.FIRMS}
    last_ok = n - 11  # same rule as full_study (room for days +1..+10)

    # one deal per firm per trading day (a contract and an arms sale on the same day become one deal)
    ev["types"] = ev.groupby(["tic", "d0"]).event_type.transform(lambda s: "+".join(sorted(set(s))))
    ev = ev.sort_values("pct_rev").groupby(["tic", "d0"]).tail(1).sort_values(["tic", "d0"]).copy()
    funnel = {"deals_ge_1pct_one_per_firm_day": len(ev)}

    # isolation: no other same-firm deal with day 0 inside this deal's trace (days -15..-1)
    prev_gap = ev.groupby("tic").d0.diff()
    ev["isolated"] = ~(prev_gap <= -TRACE[0])
    ev["earnings_near15"] = [bool(((E[t] - d >= EARN_SCREEN[0]) & (E[t] - d <= EARN_SCREEN[1])).any()) for t, d in zip(ev.tic, ev.d0)]
    ev["in_period"] = [(d >= start_idx[t]) & (d < last_ok) for t, d in zip(ev.tic, ev.d0)]
    ev["computable"] = [bool(np.isfinite(tr[t][("M4", "pre15")][0][d])) if d < n else False for t, d in zip(ev.tic, ev.d0)]
    ev = ev[ev.in_period]
    funnel["in_study_period"] = len(ev)
    funnel["isolated"] = int(ev.isolated.sum())
    funnel["isolated_no_earnings"] = int((ev.isolated & ~ev.earnings_near15).sum())
    deals = ev[ev.isolated & ~ev.earnings_near15 & ev.computable].copy()
    funnel["clean_with_price_history"] = len(deals)
    deals["qe"] = qe[deals.d0.values]
    deals["year"] = yr[deals.d0.values]
    deals = deals.sort_values(["d0", "tic"]).reset_index(drop=True)

    # random-date eligibility, every firm, every day
    allev = st["ev_all"]
    elig = {}
    for t in fs.FIRMS:
        ok = np.isfinite(tr[t][("M4", "pre15")][0]) & np.isfinite(tr[t][("V2", "pre15")][0])
        ok[: start_idx[t]] = False
        ok[last_ok:] = False
        bad = np.zeros(n + 40, bool)
        for e in E[t]:
            bad[max(0, e - EARN_SCREEN[1]): max(0, e - EARN_SCREEN[0] + 1)] = True  # day j with e in [j-15, j+5]
        for d in allev.d0[allev.tic == t].values:
            bad[d: d - TRACE[0] + 1] = True            # deal day 0 inside [j-15, j]  <=>  j in [d, d+15]
            if gap_after:
                bad[max(0, d - gap_after): d] = True   # stricter check: j in [d-gap, d-1]
        elig[t] = ok & ~bad[:n]
    return deals, elig, funnel, qe, yr


# --------------------------------------------------------------------------- p-values and the null
def match_code(kind, qe, yr, month=None):
    if kind == "fqe":
        return qe.astype(int)
    if kind == "firm":
        return np.zeros_like(yr)
    if kind == "fy":
        return yr
    if kind == "fm":
        return month
    raise ValueError(kind)


class Ranker:
    """Per firm and match group: sorted random-date trace values; p-values and ranks against them."""

    def __init__(self, tr, elig, firms, model, window, code, scale=True):
        self.groups = {}
        self.val = {}
        for t in firms:
            car, sd = tr[t][(model, window)]
            L = fs.WIN[window][1] - fs.WIN[window][0] + 1
            v = car / (sd * np.sqrt(L)) if scale else car
            self.val[t] = v
            e = elig[t] & np.isfinite(v)
            for g in np.unique(code[e]):
                self.groups[(t, g)] = np.sort(v[e & (code == g)])
        self.code = code

    def null(self, t, j):
        return self.groups.get((t, self.code[j]))

    def scores(self, t, j, x=None):
        """p_up, p_down, percentile rank of value x (default: firm t's own value on day j) vs firm t's random dates."""
        x = self.val[t][j] if x is None else x
        ns = self.null(t, j)
        N = len(ns)
        ge = N - np.searchsorted(ns, x, side="left")
        le = np.searchsorted(ns, x, side="right")
        lt = np.searchsorted(ns, x, side="left")
        return (1 + ge) / (N + 1), (1 + le) / (N + 1), (lt + 0.5 * (le - lt)) / N


def blocks_of(d0s, mode="none"):
    """Which deals move together in the null: 'none' = every deal on its own (main); 'date' = deals on
    the same trading day move to one shared random date (dependence check)."""
    if mode == "date":
        return np.unique(d0s, return_inverse=True)[1]
    return np.arange(len(d0s))


def simulate(deals, rk, elig, S, mode="none"):
    """Simulated studies under 'deals are ordinary'. Returns p_up, p_down, rank, drawn values x and drawn
    days j (each S x n).

    Each block (one deal, or all deals of one trading day in the dependence check) moves by a shift k such
    that every deal (firm f, day d) lands on an eligible random date d+k with the same match code. A drawn
    date's own p-value leaves itself out of its firm's comparison set.
    """
    n_days = len(rk.code)
    nD = len(deals)
    blk = blocks_of(deals.d0.values, mode)
    X = np.zeros((S, nD))
    J = np.zeros((S, nD), int)  # the drawn trading day for each pseudo-deal
    PU, PD, RK = np.zeros((S, nD)), np.zeros((S, nD)), np.zeros((S, nD))
    fallback = 0
    for b in np.unique(blk):
        idx = np.where(blk == b)[0]
        ks = np.arange(-n_days, n_days)
        okk = np.ones(len(ks), bool)
        for i in idx:
            t, d = deals.tic[i], deals.d0[i]
            tgt = d + ks
            inr = (tgt >= 0) & (tgt < n_days)
            m = np.zeros(len(ks), bool)
            m[inr] = elig[t][tgt[inr]] & (rk.code[tgt[inr]] == rk.code[d]) & np.isfinite(rk.val[t][tgt[inr]])
            okk &= m
        if not okk.any():  # no common shift: move each deal of the block on its own (still matched)
            fallback += 1
            for i in idx:
                t, d = deals.tic[i], deals.d0[i]
                cand = np.where(elig[t] & (rk.code == rk.code[d]) & np.isfinite(rk.val[t]))[0]
                pick = cand[rng.integers(len(cand), size=S)]
                X[:, i], J[:, i] = rk.val[t][pick], pick
                _fill(rk, t, pick, X[:, i], PU, PD, RK, i)
            continue
        kk = ks[okk][rng.integers(okk.sum(), size=S)]
        for i in idx:
            t, d = deals.tic[i], deals.d0[i]
            pick = d + kk
            X[:, i], J[:, i] = rk.val[t][pick], pick
            _fill(rk, t, pick, X[:, i], PU, PD, RK, i)
    return dict(x=X, j=J, p_up=PU, p_down=PD, rank=RK, fallback_blocks=fallback, n_blocks=len(np.unique(blk)))


def _fill(rk, t, pick, x, PU, PD, RK, i):
    for g in np.unique(rk.code[pick]):
        sel = rk.code[pick] == g
        ns = rk.groups[(t, g)]
        N = len(ns) - 1  # leave the drawn date itself out
        xv = x[sel]
        ge = len(ns) - np.searchsorted(ns, xv, side="left") - 1
        le = np.searchsorted(ns, xv, side="right") - 1
        lt = np.searchsorted(ns, xv, side="left")
        PU[sel, i] = (1 + ge) / (N + 1)
        PD[sel, i] = (1 + le) / (N + 1)
        RK[sel, i] = (lt + 0.5 * (le - lt)) / N


# --------------------------------------------------------------------------- statistics
def stats(PU, PD, RK, fidx, nF, alpha=ALPHA):
    """Statistics for each row (one study) of the p-value matrices."""
    up = PU <= alpha
    dn = PD <= alpha
    out = dict(k_up=up.sum(1), k_dn=dn.sum(1), mean_rank=RK.mean(1))
    fk = np.stack([up[:, fidx == f].sum(1) for f in range(nF)], 1)
    out["firm_k"] = fk
    bins = np.clip((RK * 20).astype(int), 0, 19)
    cnt = np.stack([(bins == b).sum(1) for b in range(20)], 1)
    e = RK.shape[1] / 20
    out["chi2"] = ((cnt - e) ** 2 / e).sum(1)
    out["bins"] = cnt
    return out


def test(deals, rk, sim, alpha=ALPHA):
    """Real-deal statistics and p-values against the simulated null."""
    sc = np.array([rk.scores(t, d) for t, d in zip(deals.tic, deals.d0)])
    firms = sorted(set(deals.tic))
    fidx = deals.tic.map({f: i for i, f in enumerate(firms)}).values
    nF = len(firms)
    real = stats(sc[None, :, 0], sc[None, :, 1], sc[None, :, 2], fidx, nF, alpha)
    null = stats(sim["p_up"], sim["p_down"], sim["rank"], fidx, nF, alpha)
    S = len(null["k_up"])

    def pv(nullv, realv, upper=True):
        return float((1 + ((nullv >= realv) if upper else (nullv <= realv)).sum()) / (S + 1))

    n = len(deals)
    res = dict(n=n, n_firms=nF, alpha=alpha, expected=alpha * n,
               k_up=int(real["k_up"][0]), k_dn=int(real["k_dn"][0]),
               p_up_sim=pv(null["k_up"], real["k_up"][0]), p_dn_sim=pv(null["k_dn"], real["k_dn"][0]),
               p_up_binom=float(binom.sf(real["k_up"][0] - 1, n, alpha)), p_dn_binom=float(binom.sf(real["k_dn"][0] - 1, n, alpha)),
               null_k_up_90=[float(np.quantile(null["k_up"], .05)), float(np.quantile(null["k_up"], .95))],
               null_k_sd=float(null["k_up"].std()), binom_k_sd=float(np.sqrt(n * alpha * (1 - alpha))),
               mean_rank=float(real["mean_rank"][0] * 100), p_rank_up=pv(null["mean_rank"], real["mean_rank"][0]),
               p_rank_dn=pv(null["mean_rank"], real["mean_rank"][0], upper=False),
               chi2=float(real["chi2"][0]), p_chi2_sim=pv(null["chi2"], real["chi2"][0]),
               p_chi2_asym=float(chi2.sf(real["chi2"][0], 19)))
    # firm by firm: each firm's p from its own null count; verdict = smallest p vs smallest of nF on random dates
    nk = null["firm_k"]
    srt = np.sort(nk, axis=0)

    def firm_p(k, f):  # P(null count >= k) for firm f
        return (1 + (S - np.searchsorted(srt[:, f], k, side="left"))) / (S + 1)
    rp = np.array([firm_p(real["firm_k"][0, f], f) for f in range(nF)])
    nullp = np.stack([firm_p(nk[:, f], f) for f in range(nF)], 1).min(1)
    res["firm_min_p"] = float(rp.min())
    res["firm_top"] = firms[int(rp.argmin())]
    res["firm_min_p_adj"] = float((1 + (nullp <= rp.min()).sum()) / (S + 1))
    firm_rows = []
    for f, name in enumerate(firms):
        cols = fidx == f
        firm_rows.append(dict(firm=name, n=int(cols.sum()), k_up=int(real["firm_k"][0, f]), expected=alpha * cols.sum(),
                              null_lo=float(np.quantile(nk[:, f], .05)), null_hi=float(np.quantile(nk[:, f], .95)),
                              p_up=float(rp[f]), k_dn=int((sc[cols, 1] <= alpha).sum()),
                              mean_rank=float(sc[cols, 2].mean() * 100)))
    bins_real = real["bins"][0]
    bins_lo = np.quantile(null["bins"], .05, axis=0)
    bins_hi = np.quantile(null["bins"], .95, axis=0)
    return res, pd.DataFrame(firm_rows), sc, dict(bins=bins_real, lo=bins_lo, hi=bins_hi, null_k_up=null["k_up"], null_k_dn=null["k_dn"])


# --------------------------------------------------------------------------- main
def main():
    st = fs.main(return_state=True)
    dates = st["dates"]
    ret, logv, peers = fs.load_panel()
    windows = {"pre15": TRACE, "pre10": (-10, -1), "day0": (0, 0)}
    fs.WIN.update(windows)
    tr = {t: rolling_traces(ret, logv, peers, t, windows) for t in fs.FIRMS}
    check_against_series(ret, logv, peers, tr, fs.FIRMS, dates)

    deals, elig, funnel, qe, yr = build_samples(st, tr)
    firms = sorted(set(deals.tic))
    funnel["random_dates_per_firm"] = {t: int(elig[t].sum()) for t in fs.FIRMS}
    funnel["firms_with_deals"] = firms
    print(json.dumps(funnel, indent=1))
    # random dates should not sit on top of deals: closest deal day 0 to any random date
    for t in firms:
        dd = st["ev_all"].d0[st["ev_all"].tic == t].values
        rj = np.where(elig[t])[0]
        diff = dd[None, :] - rj[:, None]
        assert not ((diff >= TRACE[0]) & (diff <= 0)).any(), t
        Et = st["E"][t]
        diff = Et[None, :] - rj[:, None]
        assert not ((diff >= EARN_SCREEN[0]) & (diff <= EARN_SCREEN[1])).any(), t
    print("checked: no random date has a deal in days -15..0 or an earnings release in days -15..+5")
    _, elig_strict, _, _, _ = build_samples(st, tr, gap_after=STRICT_GAP)
    funnel["random_dates_per_firm_strict"] = {t: int(elig_strict[t].sum()) for t in fs.FIRMS}

    code_fqe = match_code("fqe", qe, yr)

    base = {"d": deals}

    month = np.array([dd.month for dd in dates])

    def run(model="M4", window="pre15", match="fqe", scale=True, sub=None, alpha=ALPHA, S=S_SENS, label="", strict=False, mode="none"):
        el = elig_strict if strict else elig
        d = base["d"] if sub is None else base["d"][sub].reset_index(drop=True)
        code = match_code(match, qe, yr, month)
        rk = Ranker(tr, el, firms, model, window, code, scale)
        d = d[[rk.null(t, j) is not None and len(rk.null(t, j)) >= 50 for t, j in zip(d.tic, d.d0)]].reset_index(drop=True)
        sim = simulate(d, rk, el, S, mode)
        res, firm, sc, extra = test(d, rk, sim, alpha)
        res.update(label=label, model=model, window=window, match=match, scaled=scale,
                   fallback_blocks=sim["fallback_blocks"], n_blocks=sim["n_blocks"],
                   min_null_size=int(min(len(rk.null(t, j)) for t, j in zip(d.tic, d.d0))))
        return res, firm, sc, extra, d, rk, sim

    # ---------------- main run
    res, firm, sc, extra, d, rk, sim = run(S=S_MAIN, label="Main: M4, days -15..-1, firm x quarter-end")
    base["d"] = d  # every later run is one change from this exact deal list
    deals_out = d.drop(columns=[c for c in d.columns if c.startswith("_")]).copy()
    deals_out["car_pct"] = [tr[t][("M4", "pre15")][0][j] * 100 for t, j in zip(d.tic, d.d0)]
    deals_out["trace_value"] = [rk.val[t][j] for t, j in zip(d.tic, d.d0)]
    deals_out["p_up"], deals_out["p_down"], deals_out["pct_rank"] = sc[:, 0], sc[:, 1], sc[:, 2] * 100
    deals_out["n_random_dates"] = [len(rk.null(t, j)) for t, j in zip(d.tic, d.d0)]
    deals_out["top5"] = deals_out.p_up <= ALPHA
    deals_out["bottom5"] = deals_out.p_down <= ALPHA
    deals_out["day0"] = dates[d.d0.values].date
    deals_out["announce"] = pd.to_datetime(deals_out.announce).dt.date
    keep = ["tic", "announce", "day0", "types", "pct_rev", "amount", "text", "url", "qe", "car_pct", "trace_value",
            "pct_rank", "p_up", "p_down", "top5", "bottom5", "n_random_dates"]
    deals_out[keep].to_csv(DATA / "trace_deals.csv", index=False)
    firm.to_csv(DATA / "trace_firms.csv", index=False)
    pd.DataFrame(dict(bin_lo=np.arange(0, 100, 5), bin_hi=np.arange(5, 101, 5), deals=extra["bins"],
                      chance_lo=extra["lo"], chance_hi=extra["hi"], expected=len(d) / 20)).to_csv(DATA / "trace_rank_bins.csv", index=False)
    pd.DataFrame(dict(k_up=extra["null_k_up"], k_dn=extra["null_k_dn"])).to_csv(DATA / "trace_null_counts.csv", index=False)
    print(json.dumps(res, indent=1))
    print(firm.round(3).to_string(index=False))
    print(deals_out.sort_values("p_up")[["tic", "day0", "types", "pct_rev", "car_pct", "pct_rank", "p_up"]].head(25).round(3).to_string(index=False))

    # ---------------- traces for the fan chart: cumulative AR days -15..-1 (+ day 0..+5 shown separately)
    path_rows = []
    days = np.arange(-15, 6)
    for kind, pairs in (("deal", list(zip(d.tic, d.d0))), ("random", None)):
        if kind == "random":  # random dates with the deals' firm and quarter-end mix: one random date per deal x 20
            pairs = []
            for t, j in zip(d.tic, d.d0):
                cand = np.where(elig[t] & (code_fqe == code_fqe[j]))[0]
                pairs += [(t, int(c)) for c in rng.choice(cand, 20, replace=False)]
        for t, j in pairs:
            s = fs.series(ret, logv, peers, t, j)
            ar = s["M4"][0][(fs.DAYS >= -15) & (fs.DAYS <= 5)]
            cum = np.cumsum(ar)
            path_rows.append(dict(kind=kind, tic=t, j=j, **{f"d{k}": float(c) for k, c in zip(days, cum)}))
    pd.DataFrame(path_rows).round(6).to_csv(DATA / "trace_paths.csv", index=False)

    # ---------------- method check 1: a known public event (earnings day 0) on the same random dates
    # earnings day-0 volume and |return| vs the firm's random dates' day 0 (no fixed threshold)
    ech = []
    for mod in ("V2", "M4"):
        rkd = Ranker(tr, elig, firms, mod, "day0", np.zeros_like(yr), scale=True)
        for t in firms:
            for e in st["E"][t]:
                if e < len(dates) - 11 and e >= dates.searchsorted(pd.Timestamp(fs.START.get(t, fs.STUDY_START))) and np.isfinite(rkd.val[t][e]):
                    x = rkd.val[t][e]
                    if mod == "M4":  # size of the move either way: rank |x| against |random|
                        ns = np.sort(np.abs(rkd.groups[(t, 0)]))
                        pu = (1 + len(ns) - np.searchsorted(ns, abs(x), side="left")) / (len(ns) + 1)
                    else:
                        pu = rkd.scores(t, e)[0]
                    ech.append(dict(model=mod, tic=t, d0=int(e), top5=pu <= ALPHA))
    ech = pd.DataFrame(ech)
    earn_check = ech.groupby("model").top5.agg(["mean", "size"]).reset_index()
    print("earnings day 0 in top 5% of the firm's random day 0s:\n", earn_check)

    # ---------------- method check 2: plant run-ups into random-date studies, count catches
    # Half of the simulated studies set each test's 5% cut-off (nothing planted); the other half get a
    # planted run-up of known size and are scored with the same function. Three tests are scored:
    # top-5% count (a few deals), mean rank (every deal a little), firm by firm (one company).
    fidx = d.tic.map({f: i for i, f in enumerate(firms)}).values
    nF = len(firms)
    half = S_MAIN // 2
    sdJ = np.zeros_like(sim["x"])
    for i, t in enumerate(d.tic):  # each drawn date's own noise, so +X% is scaled like a real trace
        sdJ[:, i] = tr[t][("M4", "pre15")][1][sim["j"][:, i]]

    def score(X):
        PU, RK = np.zeros_like(X), np.zeros_like(X)
        for i in range(X.shape[1]):
            ns = rk.null(d.tic[i], d.d0[i])
            N = len(ns)
            PU[:, i] = (1 + N - np.searchsorted(ns, X[:, i], side="left")) / (N + 1)
            RK[:, i] = np.searchsorted(ns, X[:, i], side="left") / N
        up = PU <= ALPHA
        fk = np.stack([up[:, fidx == f].sum(1) for f in range(nF)], 1)
        return up.sum(1), RK.mean(1), fk

    K0, R0, F0 = score(sim["x"][:half])
    k_cut = int(min(k for k in range(len(d) + 1) if (K0 >= k).mean() < 0.05))
    r_cut = np.quantile(R0, 0.95)
    F0s = np.sort(F0, axis=0)

    def firm_minp(F):
        p = np.stack([(half - np.searchsorted(F0s[:, f], F[:, f], side="left")) / half for f in range(nF)], 1)
        return p.min(1)
    fm_cut = np.quantile(firm_minp(F0), 0.05)
    flag_at = k_cut
    Xb, sdb = sim["x"][half:], sdJ[half:]
    pw = []
    for kind, deltas, fracs in (("share", [0.03, 0.05], [0.0, 0.02, 0.04, 0.06, 0.08, 0.10, 0.15, 0.20]),
                                ("all", [0.005, 0.01, 0.02], [1.0]),
                                ("firm", [0.02, 0.04, 0.06], [1.0])):
        for delta in deltas:
            for fr in fracs:
                if kind == "share":
                    mask = rng.random(Xb.shape) < fr
                elif kind == "all":
                    mask = np.ones(Xb.shape, bool)
                else:
                    pick = rng.integers(nF, size=Xb.shape[0])
                    mask = fidx[None, :] == pick[:, None]
                K, R, F = score(Xb + mask * (delta / (sdb * np.sqrt(15))))
                pw.append(dict(kind=kind, delta_pct=delta * 100, frac=fr, n_leaking=fr * len(d),
                               top5_count=float((K >= k_cut).mean()), mean_rank=float((R > r_cut).mean()),
                               firm_by_firm=float((firm_minp(F) < fm_cut).mean())))
    power = pd.DataFrame(pw)
    power.to_csv(DATA / "trace_power.csv", index=False)
    print("cut-offs from", half, "unplanted studies: top-5% count >=", k_cut, "of", len(d), "| mean rank >", round(r_cut * 100, 2))
    print(power.round(3).to_string(index=False))

    # ---------------- sensitivity: one change at a time
    crash = (dates[d.d0.values] >= "2020-02-01") & (dates[d.d0.values] < "2020-05-01")
    sens_specs = [
        dict(label="Old window: days -10..-1", window="pre10"),
        dict(label="Random dates also 15+ days before any deal", strict=True),
        dict(label="Raw % (not scaled by the stock's noise)", scale=False),
        dict(label="Model M1 (minus SPY)", model="M1"),
        dict(label="Model M2 (market model)", model="M2"),
        dict(label="Match firm only (all dates)", match="firm"),
        dict(label="Match firm and year", match="fy"),
        dict(label="Match firm and calendar month", match="fm"),
        dict(label="Same-day deals moved together (dependence)", mode="date"),
        dict(label="Drop Feb-Apr 2020 deals", sub=~crash),
        dict(label="Top/bottom 10%", alpha=0.10),
        dict(label="Top/bottom 1%", alpha=0.01),
        dict(label="Contracts only", sub=d.types.str.contains("contract").values),
        dict(label="Arms sales only", sub=d.types.str.contains("arms").values),
        dict(label="Contracts: new awards", sub=(d.types.eq("contract") & d.all_mod.eq(False)).values),
        dict(label="Contracts: modifications", sub=(d.types.eq("contract") & d.all_mod.eq(True)).values),
        dict(label="Large deals (5%+ of revenue)", sub=(d.pct_rev >= 5).values),
        dict(label="Big four only", sub=d.tic.isin(fs.BIG4).values),
        dict(label="Mid-caps only", sub=~d.tic.isin(fs.BIG4).values),
        dict(label="2018 on", sub=(dates[d.d0.values] >= "2018-01-01")),
        dict(label="Volume (V2)", model="V2"),
    ]
    rows = [res]
    for spec in sens_specs:
        sub = spec.pop("sub", None)
        if sub is not None:
            spec["sub"] = np.asarray(sub)
        r = run(**spec)[0]
        rows.append(r)
        print(f"{r['label']:<42} n={r['n']:>3} top={r['k_up']:>3} (exp {r['expected']:.1f}) p_sim={r['p_up_sim']:.3f} "
              f"bottom={r['k_dn']:>3} p={r['p_dn_sim']:.3f} rank={r['mean_rank']:.1f} firm_adj={r['firm_min_p_adj']:.3f} chi2_p={r['p_chi2_sim']:.3f}")
    sens = pd.DataFrame(rows)
    sens.to_csv(DATA / "trace_sensitivity.csv", index=False)

    summary = dict(main=res, funnel=funnel, earnings_check=earn_check.to_dict("records"), flag_at=flag_at,
                   n_sims=S_MAIN, trace=TRACE, earn_screen=EARN_SCREEN, strict_gap=STRICT_GAP)
    (DATA / "trace_summary.json").write_text(json.dumps(summary, indent=1, default=float))


if __name__ == "__main__":
    main()
