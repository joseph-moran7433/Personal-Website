"""Applies the random-date trace test edits to the defense-leakage card in index.html.
Usage: python site_trace_edits.py <path to index.html>   (run on the working copy and on HEAD's copy)
Every replacement must match exactly once, or nothing is written. Numbers come from
data/full/trace_summary.json, trace_sensitivity.csv, trace_power.csv, trace_deals.csv (trace_test.py)."""
import json
import sys
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parents[1] / "data" / "full"
M = json.loads((DATA / "trace_summary.json").read_text())
main = M["main"]
sens = pd.read_csv(DATA / "trace_sensitivity.csv")
pw = pd.read_csv(DATA / "trace_power.csv")
deals = pd.read_csv(DATA / "trace_deals.csv")
firms = pd.read_csv(DATA / "trace_firms.csv")
earn = {r["model"]: r["mean"] for r in M["earnings_check"]}
n = main["n"]
assert n == 323 and main["k_up"] == 11, "numbers in the text below were written for this run; re-check them"

path = sys.argv[1]
s = open(path, encoding="utf8").read()
E = []


def rep(old, new):
    E.append((old, new))


def f2(x):
    return f"{x:.2f}"


def pwr(kind, delta, frac, col):
    r = pw[(pw.kind == kind) & (pw.delta_pct == delta) & (pw.frac == frac)]
    assert len(r) == 1
    return f"{r[col].iloc[0] * 100:.0f}%"


# ---------------------------------------------------------------- card header
rep("""Tested three ways: on average, company by company, and deal by deal. Steps 1&ndash;6 done on 426 deals across 9 firms (2010&ndash;2026): no run-up found, and the verdict holds under 44 one-change sensitivity runs.",""",
    f"""Main test: each deal's 15 trading days before the news are ranked against 15-day stretches from random dates in the same company's own history. If deals were ordinary, 5% would land in the top 5%. Of {n} deals at 9 firms (2010&ndash;2026), {main['k_up']} do (16 by chance): no run-up on average, at any one company, or deal by deal.",""")

a = s.index("""summary: "<strong>Short answer: no run-up.</strong>""")
b = s.index('",', a)
E.append((s[a:b + 2], f"""summary: "<strong>Short answer: no run-up.</strong> Each deal's 15 trading days before the news are compared with thousands of random 15-day stretches from the same company's own history (2010&ndash;2026). If deals were ordinary, 5% of them would land in the top 5% of those stretches. Of {n} large DoD contracts and arms sales at 9 public defense firms, {main['k_up']} do, against 16 by chance (p = {f2(main['p_up_sim'])}). No company has more than chance, and trading volume is normal. If anything the deals sit slightly <em>below</em> the middle of the random stretches, the opposite of a leak. The page follows the study in order: the question (Step 1), the data (Step 2), how the news travels (Step 3), the models (Step 4), the main random-date test and the supporting tests (Step 5), and the stress test (Step 6). Every number comes from a script and a source I can point to.","""))

rep("""            <tr><td>2. Data</td><td>426 clean deals (588 before the earnings screen), 9 firms, 2010&ndash;2026</td></tr>""",
    f"""            <tr><td>2. Data</td><td>{n} deals with a clean 15-day trace for the main test; 426 for the supporting tests (588 before the earnings screen); 9 firms, 2010&ndash;2026</td></tr>""")
rep("""            <tr><td>4. Candidate models</td><td>Done: 5 normal-return models &times; 5 detection tests, each broken out below</td></tr>
            <tr><td>5. Scoring</td><td>Done: planted run-ups decide the models</td></tr>""",
    """            <tr><td>4. Candidate models</td><td>Done: 5 normal-return models; main test = rank each deal among its company's random dates; 5 supporting tests</td></tr>
            <tr><td>5. Scoring + results</td><td>Done: planted run-ups check every test; main test finds no run-up</td></tr>""")
rep("""            <tr><td>6. Sensitivity</td><td>Done: 44 one-change re-runs plus a press check on the standout deals; verdict holds</td></tr>""",
    f"""            <tr><td>6. Sensitivity</td><td>Done: {len(sens) - 1} one-change runs of the main test, 44 of the supporting tests, press check on the standout deals; verdict holds</td></tr>""")

rep("""            <div><b>Day 0.</b> The first trading day a deal is public. Days &minus;10 to &minus;1 are the two trading weeks before it, where a leak would show.</div>""",
    """            <div><b>Day 0.</b> The first trading day a deal is public. Days &minus;15 to &minus;1 are the three trading weeks before it, where a leak would show: the deal's <em>trace</em>.</div>""")
rep("""            <div><b>Abnormal return.</b> Actual minus expected. Positive = the stock beat its peers. Added up over days &minus;10 to &minus;1 it is the deal's <em>run-up</em>.</div>
            <div><b>Ordinary days.</b> Random dates for the same firm with no deal. They are the yardstick for &ldquo;normal&rdquo; in every test.</div>
            <div><b>p-value.</b> Share of ordinary days with a run-up at least this big. Under 0.05 = an unusual run-up; near 1 = an unusual drop.</div>
            <div><b>Drift-down.</b> The mirror image of a leak: more deals than chance falling into their firm's bottom 5% before the news.</div>""",
    """            <div><b>Abnormal return.</b> Actual minus expected. Positive = the stock beat its peers. Added up over the trace it is the deal's <em>run-up</em>.</div>
            <div><b>Random dates.</b> Every trading day in the same company's history (2010&ndash;2026) that passes the same screens as a deal. Their traces show what a normal 15-day stretch looks like for that stock.</div>
            <div><b>Percentile rank.</b> Where a deal's run-up falls among its company's random-date run-ups. 95 or more = top 5% (an unusual run-up); under 5 = bottom 5% (an unusual drop).</div>
            <div><b>Drift-down.</b> The mirror image of a leak: deals sitting lower than their company's random dates before the news.</div>""")

a = s.index("""            { num: "426", label: "clean deals, 9 firms, 2010&ndash;2026" },""")
b = s.index("          ]", a)
E.append((s[a:b], f"""            {{ num: "{n}", label: "deals with a clean 15-day trace, 9 firms, 2010&ndash;2026" }},
            {{ num: "{main['k_up']} vs. 16", label: "deals in their company's top 5% vs. chance (p = {f2(main['p_up_sim'])})" }},
            {{ num: "0 of 9", label: "firms with more top-5% deals than chance" }},
            {{ num: "0 of {len(sens) - 1}", label: "one-change runs of the main test that find a run-up" }}
"""))

# ---------------------------------------------------------------- Step 1
rep("""<p>Do abnormal returns or abnormal trading volume show up in days &minus;10 to &minus;1 before a major DoD contract or arms sale goes public?""",
    """<p>Do abnormal returns or abnormal trading volume show up in days &minus;15 to &minus;1 before a major DoD contract or arms sale goes public?""")
rep("""<p>Leakage doesn't have to show up everywhere, so the question is asked three ways.""",
    """<p><strong>The yardstick is the company's own history.</strong> Nothing is called &ldquo;anomalous&rdquo; in advance. Random dates from across each company's 2010&ndash;2026 history give thousands of 15-day stretches of ordinary trading. Each deal's stretch is ranked among them, and the test asks whether deals land in the extreme end more often than they should: if deals are ordinary, 5% land in the top 5%.</p>
          <p>Leakage doesn't have to show up everywhere, so the question is asked three ways.""")
rep("""and random ordinary days for the same firm.""", """and random dates for the same firm.""")
rep("""<h4>A5 &middot; Leakage shows up as an up move or extra volume in days &minus;10 to &minus;1</h4>""",
    """<h4>A5 &middot; Leakage shows up as an up move or extra volume in days &minus;15 to &minus;1</h4>""")
rep("""and Step 6 tries &minus;3, &minus;5, &minus;20 and &minus;40. Same answer.</div>""",
    """and the checks try &minus;3, &minus;5, &minus;10, &minus;20 and &minus;40. Same answer.</div>""")
rep("""            <div><b>A7 Independence.</b> Same-firm deals within 10 trading days are merged into one event, so no deal is counted twice.</div>""",
    """            <div><b>A7 Independence.</b> A deal counts only if no other deal of the same firm went public inside its 15-day trace, so no trace holds another deal's news. (The supporting tests merge same-firm deals within 10 trading days.)</div>""")

# ---------------------------------------------------------------- Step 4
rep("""<p><strong>Layer 2: how the abnormal moves become a verdict.</strong> Five tests, each built for a different shape of leakage.""",
    """<p><strong>Layer 2: how the abnormal moves become a verdict.</strong> The <strong>main test</strong> ranks each deal's 15-day run-up among random dates from its own company's history and counts how many deals land in the top 5% (next section). Five <strong>supporting tests</strong>, run on days &minus;10 to &minus;1, each look for a different shape of leakage.""")

# ---------------------------------------------------------------- new Step 5 main-test section
s_rows = []
names = {"Main: M4, days -15..-1, firm x quarter-end": "<strong>Main run</strong> (M4, days &minus;15 to &minus;1, same firm and quarter-end status)",
         "Old window: days -10..-1": "Days &minus;10 to &minus;1 instead",
         "Random dates also 15+ days before any deal": "Random dates also kept 15+ days before any deal",
         "Raw % (not scaled by the stock's noise)": "Raw % run-up (not scaled by the stock's noise)",
         "Model M1 (minus SPY)": "Model M1 (stock minus SPY)", "Model M2 (market model)": "Model M2 (market model)",
         "Match firm only (all dates)": "Compared with all of the firm's random dates",
         "Match firm and year": "Compared with the same firm and year only",
         "Match firm and calendar month": "Compared with the same firm and calendar month",
         "Same-day deals moved together (dependence)": "Same-day deals kept together in the simulations",
         "Drop Feb-Apr 2020 deals": "Without Feb&ndash;Apr 2020 (COVID crash)",
         "Top/bottom 10%": "Extreme = top / bottom 10%", "Top/bottom 1%": "Extreme = top / bottom 1%",
         "Contracts only": "Contracts only", "Arms sales only": "Arms sales only",
         "Contracts: new awards": "Contracts: new awards", "Contracts: modifications": "Contracts: modifications",
         "Large deals (5%+ of revenue)": "Large deals (5%+ of revenue)", "Big four only": "Big four only",
         "Mid-caps only": "Mid-caps only", "2018 on": "2018&ndash;2026 only", "Volume (V2)": "Trading volume (V2)"}
for _, r in sens.iterrows():
    win = ' class="dl-win"' if r.label.startswith("Main") else ""
    s_rows.append(f"""            <tr{win}><td>{names[r.label]}</td><td>{r.n:.0f}</td><td>{r.k_up:.0f} vs. {r.expected:.1f}</td><td>{f2(r.p_up_sim)}</td><td>{r.k_dn:.0f}, p {f2(r.p_dn_sim)}</td><td>{r.mean_rank:.1f}</td></tr>""")
min_up = sens.p_up_sim.min()
top = deals[deals.top5].sort_values("p_up")
notes = {("LMT", "2022-03-16"): "Trace Feb 23 &ndash; Mar 15, 2022: Russia invades Ukraine Feb 24",
         ("GD", "2025-03-12"): "Early-March 2025 defense rebound (Step 6 press check)",
         ("TXT", "2011-09-21"): "No coverage found (Step 6 press check)",
         ("HII", "2020-04-06"): "COVID crash and rebound"}
nm = {"LMT": "Lockheed", "RTX": "RTX", "NOC": "Northrop", "GD": "General Dynamics", "HII": "Huntington Ingalls",
      "LHX": "L3Harris", "LDOS": "Leidos", "BA": "Boeing", "TXT": "Textron"}
t_rows = []
for _, r in top.iterrows():
    kind = "Arms sale" if "arms" in r.types else "Contract"
    t_rows.append(f"""            <tr><td>{nm[r.tic]}</td><td style="white-space:nowrap">{r.day0}</td><td>{kind}, {r.pct_rev:.1f}% of revenue</td><td>{r.car_pct:+.1f}%</td><td>{r.pct_rank:.1f}</td><td>{notes.get((r.tic, r.day0), "Not press-checked")}</td></tr>""")
fr = firms.set_index("firm")
gd = fr.loc[main["firm_top"]]
mid_rank = sens.set_index("label").loc["Mid-caps only", "mean_rank"]
big_rank = sens.set_index("label").loc["Big four only", "mean_rank"]
arms_rank = sens.set_index("label").loc["Arms sales only", "mean_rank"]
con_rank = sens.set_index("label").loc["Contracts only", "mean_rank"]
low_firms = firms[firms.mean_rank < 41].sort_values("mean_rank")
low_txt = ", ".join(f"{nm[t]} {v:.0f}" for t, v in zip(low_firms.firm, low_firms.mean_rank))
vol = sens.set_index("label").loc["Volume (V2)"]
dep = sens.set_index("label").loc["Same-day deals moved together (dependence)"]
nrd = M["funnel"]["random_dates_per_firm"]
nrd_used = [nrd[f] for f in fr.index]
deals_nr = deals.n_random_dates

NEW = f"""        {{
          label: "Step 5: Main Test",
          heading: "Main test: does a deal's run-up stand out from its own company's random dates?",
          body: `<div class="dl-callout" style="--c:#2a78d6"><strong>REAL DATA: the main finding.</strong> Each of the {n} deals is ranked against 15-day stretches from random dates in its own company's history. Nothing is labeled anomalous ahead of time: &ldquo;extreme&rdquo; just means the top 5% of what that stock normally does over 15 days.</div>
          <div class="dl-steps">
            <div class="dl-step"><span class="n">Step 1</span><b>Pick random dates from the company's history</b>Every trading day of the same firm, 2010&ndash;2026, that passes the screens a deal passes: no deal of that firm goes public inside its trace, no earnings release in days &minus;15 to +5. That gives {min(nrd_used):,}&ndash;{max(nrd_used):,} dates per firm, spread over every year the firm is in the study.</div>
            <div class="dl-step"><span class="n">Step 2</span><b>Build a 15-day trace for each date</b>Abnormal return (M4) added up over days &minus;15 to &minus;1, scaled by the stock's own noise in the year before, so a calm year and 2020 compare fairly. Each deal gets the same trace.</div>
            <div class="dl-step"><span class="n">Step 3</span><b>Rank each deal, count the extremes</b>Its percentile among that firm's random traces with the same quarter-end status (58% of these deals fall in Mar/Jun/Sep/Dec). Each deal is ranked against {deals_nr.min():,}&ndash;{deals_nr.max():,} random dates (median {deals_nr.median():,.0f}). If deals are ordinary, 5% land in the top 5% (16 of {n}) and ranks spread evenly from 0 to 100. A leak piles deals up at the top.</div>
          </div>
          <div class="dl-fig"><img src="assets/defense-leakage/trace_fan.png" alt="Cumulative abnormal return over days -15 to -1: grey bands for random dates, blue lines for the real deals' median and percentiles"><div class="dl-notes"><h4>How to read it</h4><div class="dl-key"><i class="" style="background:#d3d2cc"></i><span><b>Grey bands:</b> 15-day traces from random dates, same firms and quarter-end mix: middle 50% (dark) and 90% (light). Dashed = median.</span></div><div class="dl-key"><i class="line" style="background:#2a78d6"></i><span><b>Thick blue:</b> the median real deal. <b>Thin blue:</b> real deals' 5th, 25th, 75th and 95th percentiles.</span></div><div class="dl-take"><b>What it tells us:</b> The deals' traces fill the same fan as ordinary trading. A leak would push the top blue line above the grey band; instead the deals' 95th percentile ends at +5.6% against +6.2% for random dates. The bottom line runs a little lower (&minus;8.5% vs. &minus;6.4%).</div></div></div>
          <div class="dl-fig"><img src="assets/defense-leakage/trace_ranks.png" alt="Histogram of the deals' percentile ranks in 20 bins with the chance level and chance range"><div class="dl-notes"><h4>How to read it</h4><div class="dl-key"><i class="" style="background:#2a78d6"></i><span><b>Bars:</b> deals per 5-point slice of percentile rank (0 = lowest of the firm's random dates, 100 = highest).</span></div><div class="dl-key"><i class="" style="background:#eb6834"></i><span><b>Orange:</b> top 5%, where a leak would pile up. <b>Purple:</b> bottom 5%.</span></div><div class="dl-key"><i class="" style="background:#d3d2cc"></i><span><b>Grey band:</b> 90% chance range for any one bar. Dashed = 16.1, the chance count.</span></div><div class="dl-take"><b>What it tells us:</b> The top-5% bar holds {main['k_up']} deals, below the chance level of 16. The bottom bar holds {main['k_dn']}, inside the range. Ranks are close to even overall (chi-square p = {f2(main['p_chi2_sim'])}), with a slight lean to the left half.</div></div></div>
          <div class="dl-fig"><img src="assets/defense-leakage/trace_counts.png" alt="Distribution of top-5% and bottom-5% counts in 10,000 studies of random dates, with the real counts marked"><div class="dl-notes"><h4>The test itself</h4><div class="dl-key"><i class="" style="background:#d3d2cc"></i><span><b>Grey bars:</b> 10,000 studies where every deal is swapped for a random date of the same firm. How many land in the 5% tail by chance.</span></div><div class="dl-key"><i class="line" style="background:#eb6834"></i><span><b>Orange (left):</b> real deals in the top 5%. <b>Purple (right):</b> in the bottom 5%.</span></div><div class="dl-take"><b>What it tells us:</b> A leak would put the orange line far right of the grey hill. It sits left of center: {main['k_up']} deals, p = {f2(main['p_up_sim'])} (exact binomial {f2(main['p_up_binom'])}). Chance alone gives 10&ndash;23 deals 90% of the time.</div></div></div>
          <table class="dl-table">
            <tr><th>Test (days &minus;15 to &minus;1)</th><th>Chance gives</th><th>Real deals</th><th>p</th></tr>
            <tr class="dl-win"><td><strong>Top-5% count</strong> (a few deals leak)</td><td>16.2 (90% range 10&ndash;23)</td><td>{main['k_up']}</td><td>{f2(main['p_up_sim'])}</td></tr>
            <tr><td>Mean rank (every deal leaks a little)</td><td>50</td><td>{main['mean_rank']:.1f}</td><td>{f2(main['p_rank_up'])}; lower than normal: {main['p_rank_dn']:.3f}</td></tr>
            <tr><td>By company (one firm leaks)</td><td>5% of each firm's deals</td><td>Top: {nm[main['firm_top']]}, {gd.k_up:.0f} of {gd.n:.0f}</td><td>{f2(gd.p_up)}; across 9 firms {f2(main['firm_min_p_adj'])}</td></tr>
            <tr><td>Bottom-5% count (drops)</td><td>16.2</td><td>{main['k_dn']}</td><td>{f2(main['p_dn_sim'])}</td></tr>
            <tr><td>Trading volume, top-5% count</td><td>16.2</td><td>{vol.k_up:.0f}</td><td>{f2(vol.p_up_sim)}</td></tr>
          </table>
          <p style="font-size:0.85rem">p = share of the 10,000 random-date studies at least as extreme as the real deals. The by-company line pays for looking at 9 firms: the smallest firm p is judged against the smallest of 9 in random-date studies.</p>
          <div class="dl-fig"><img src="assets/defense-leakage/trace_firms.png" alt="Per firm: deals in the firm's top 5%, the chance level and the 90% chance range"><div class="dl-notes"><h4>By company</h4><div class="dl-key"><i class="dot" style="background:#2a78d6"></i><span><b>Dot:</b> that firm's deals in its own top 5%.</span></div><div class="dl-key"><i class="line" style="background:#0b0b0b"></i><span><b>Black tick:</b> chance, 5% of the firm's deals.</span></div><div class="dl-key"><i class="" style="background:#d3d2cc"></i><span><b>Grey bar:</b> 90% chance range. Right: count and firm p.</span></div><div class="dl-take"><b>What it tells us:</b> Every firm sits inside its chance range. The highest, {nm[main['firm_top']]} ({gd.k_up:.0f} of {gd.n:.0f}), has p = {f2(gd.p_up)}, and {f2(main['firm_min_p_adj'])} once the 9 firms are paid for.</div></div></div>
          <p><strong>The {main['k_up']} deals in the top 5%.</strong> Chance alone puts about 16 here, so these are what ordinary trading produces. They're listed so none is hidden:</p>
          <table class="dl-table">
            <tr><th>Firm</th><th>Day 0</th><th>Deal</th><th>Run-up</th><th>Rank</th><th>Public news in the trace</th></tr>
{chr(10).join(t_rows)}
          </table>
          <p style="font-size:0.72rem;letter-spacing:0.1em;text-transform:uppercase;color:var(--faint);margin:1.2rem 0 0.3rem">Method check</p>
          <p><strong>A known event:</strong> run the same ranking on day 0 of {int(M['earnings_check'][0]['size'])} earnings releases (a public announcement the market reacts to). {earn['M4'] * 100:.0f}% of their price moves and {earn['V2'] * 100:.0f}% of their volume land in the top 5% of the firm's random days, against 5% by chance. The ranking sees a real reaction when there is one.</p>
          <div class="dl-fig"><img src="assets/defense-leakage/trace_power.png" alt="Detection rate of the top-5% count and mean rank as the share of deals given a planted run-up grows"><div class="dl-notes"><h4>Planted run-ups</h4><div class="dl-key"><i class="line" style="background:#eb6834"></i><span><b>Orange:</b> top-5% count.</span></div><div class="dl-key"><i class="line" style="background:#2a78d6"></i><span><b>Blue:</b> mean rank. Solid = +5% planted, dashed = +3%.</span></div><div class="dl-key"><i class="dash" style="background:#52514e"></i><span><b>Dashed 80%:</b> the usual target. Dotted 5% = false alarms.</span></div><div class="dl-take"><b>What it tells us:</b> Random-date studies, with a run-up of known size added to a share of the deals and scored by the same rules. The top-5% count passes 80% once about 9% of deals (about 30) run up 5%. A 3% run-up needs about 20% of deals. With nothing planted, each test flags {pwr('share', 5.0, 0.0, 'top5_count')}&ndash;{pwr('share', 5.0, 0.0, 'mean_rank')} of studies, at or under the 5% target.</div></div></div>
          <table class="dl-table">
            <tr><th>Planted leak</th><th>Top-5% count</th><th>Mean rank</th><th>By company</th></tr>
            <tr><td>10% of deals +5%</td><td class="dl-win">{pwr('share', 5.0, 0.10, 'top5_count')}</td><td>{pwr('share', 5.0, 0.10, 'mean_rank')}</td><td>{pwr('share', 5.0, 0.10, 'firm_by_firm')}</td></tr>
            <tr><td>Every deal +0.5%</td><td>{pwr('all', 0.5, 1.0, 'top5_count')}</td><td class="dl-win">{pwr('all', 0.5, 1.0, 'mean_rank')}</td><td>{pwr('all', 0.5, 1.0, 'firm_by_firm')}</td></tr>
            <tr><td>Every deal +1%</td><td>{pwr('all', 1.0, 1.0, 'top5_count')}</td><td class="dl-win">{pwr('all', 1.0, 1.0, 'mean_rank')}</td><td>{pwr('all', 1.0, 1.0, 'firm_by_firm')}</td></tr>
            <tr><td>One firm, every deal +4%</td><td>{pwr('firm', 4.0, 1.0, 'top5_count')}</td><td>{pwr('firm', 4.0, 1.0, 'mean_rank')}</td><td class="dl-win">{pwr('firm', 4.0, 1.0, 'firm_by_firm')}</td></tr>
            <tr><td>No leak (false alarms; 5% is right)</td><td>{pwr('share', 5.0, 0.0, 'top5_count')}</td><td>{pwr('share', 5.0, 0.0, 'mean_rank')}</td><td>{pwr('share', 5.0, 0.0, 'firm_by_firm')}</td></tr>
          </table>
          <p style="font-size:0.85rem">Share of 5,000 planted studies flagged at the 5% level; cut-offs set on 5,000 other studies with nothing planted. Highlighted = the test built for that shape.</p>
          <p style="font-size:0.72rem;letter-spacing:0.1em;text-transform:uppercase;color:var(--faint);margin:1.2rem 0 0.3rem">One change at a time</p>
          <table class="dl-table">
            <tr><th>Run</th><th>Deals</th><th>Top 5% vs. chance</th><th>p</th><th>Bottom 5%, p</th><th>Mean rank</th></tr>
{chr(10).join(s_rows)}
          </table>
          <p style="font-size:0.85rem">Each row changes one thing from the main run; 4,000 random-date studies each (10,000 for the main run). Rows with fewer deals drop deals whose comparison group has under 50 random dates.</p>
          <p><strong>What the main test shows:</strong></p>
          <p>(1) <strong>No run-up.</strong> {main['k_up']} of {n} deals land in their company's top 5%, against 16 by chance (p = {f2(main['p_up_sim'])}). No firm has more than chance, volume is normal, and none of the {len(sens) - 1} one-change runs finds a run-up (lowest p {f2(min_up)}). The test would catch a 5% run-up on about 9% of deals, a 0.5% run-up on every deal (mean rank, {pwr('all', 0.5, 1.0, 'mean_rank')}), or a 4% run-up on one company's deals (by company, {pwr('firm', 4.0, 1.0, 'firm_by_firm')}). One or two leaked deals can't be ruled out with public price data.</p>
          <p>(2) <strong>Deals sit slightly below normal, in the middle, not the tail.</strong> The average deal ranks at {main['mean_rank']:.1f} instead of 50 (p = {main['p_rank_dn']:.3f}), while the bottom-5% count is not significant ({main['k_dn']} vs. 16, p = {f2(main['p_dn_sim'])}). It sits in the mid-caps ({low_txt}; mid-caps overall {mid_rank:.1f}) and in contracts ({con_rank:.1f}); the big four ({big_rank:.1f}) and arms sales ({arms_rank:.1f}) are normal. This is the drift-down the supporting tests also find. It is the wrong direction for a leak, and its cause is not confirmed (A1: contract dates are USAspending action dates).</p>
          <p>(3) <strong>Every deal's trace is clean.</strong> A deal counts only if no other deal of the same company went public in its 15-day trace and no earnings release falls in days &minus;15 to +5, which leaves {n} of {M['funnel']['in_study_period']} deals. Random dates pass the same screens, so the only difference between a deal and a random date is the deal. Keeping random dates 15 days clear of upcoming deals as well gives the same answer.</p>
          <p>(4) <strong>Deals on the same day.</strong> Some deals at different firms share a day 0, and firms' leftover moves are correlated (from &minus;0.68 to +0.38, about 0 on average). Keeping same-day deals together in the simulations leaves the answer unchanged (p = {f2(dep.p_up_sim)}).</p>
          <p style="font-size:0.85rem">Script: <code>defense-leakage/scripts/trace_test.py</code> (outputs <code>data/full/trace_*.csv</code>); figures: <code>scripts/trace_figures.py</code>.</p>`
        }},
"""
rep("""        {
          label: "Step 5: Scoring (method check)",""", NEW + """        {
          label: "Step 5: Supporting Tests (method check)",""")
rep("""<div class="dl-callout" style="--c:#8a8984"><strong>METHOD CHECK, not the findings.</strong> Test studies built from real trading days with no deal.""",
    """<div class="dl-callout" style="--c:#8a8984"><strong>SUPPORTING TESTS: METHOD CHECK.</strong> Five more tests on days &minus;10 to &minus;1, run on 426 deals (same-firm deals within 10 trading days merged; earnings screen &minus;10 to +5). Test studies built from real trading days with no deal.""")
rep("""          label: "Step 5: Results (real deals)",""", """          label: "Step 5: Supporting Tests (results)",""")
rep("""<div class="dl-callout" style="--c:#2a78d6"><strong>REAL DATA: the findings.</strong> Everything in this section is the 426 actual deals, run through the models picked in the method check.</div>""",
    """<div class="dl-callout" style="--c:#2a78d6"><strong>REAL DATA: supporting tests.</strong> The 426 actual deals over days &minus;10 to &minus;1, run through the five supporting tests. They agree with the main test.</div>""")

# ---------------------------------------------------------------- Step 6 + reflection
rep("""<div class="dl-callout" style="--c:#2a78d6"><strong>REAL DATA.</strong> The verdict being tested: <em>no run-up before the news on average, at any one firm, or in a group of deals</em> (M4, days &minus;10 to &minus;1).""",
    """<div class="dl-callout" style="--c:#2a78d6"><strong>REAL DATA.</strong> The main test's one-change runs are in Step 5. This section stress-tests the supporting tests. The verdict being tested: <em>no run-up before the news on average, at any one firm, or in a group of deals</em> (M4, days &minus;10 to &minus;1).""")
a = s.index("""reflection: `Progress snapshot as of""")
b = s.index("`", a + len("reflection: `"))
E.append((s[a:b + 1], f"""reflection: `Progress snapshot as of Dec. 7, 2026. The main test now ranks each deal's 15-day run-up among random dates from its own company's history and counts the deals in the top 5%: {main['k_up']} of {n}, against 16 by chance. Next, Step 7 (present and defend): state the answer, walk through the evidence in order (deal by deal, by company, on average), and list what public price data can and can't rule out. Open items to carry there: the slight below-normal lean in mid-cap contracts, the USAspending dating limit, and the losing bidders on competitive awards.`"""))

for old, new in E:
    c = s.count(old)
    if c != 1:
        raise SystemExit(f"match count {c} for: {old[:90]!r}")
    s = s.replace(old, new)
open(path, "w", encoding="utf8", newline="").write(s)
print("ok", len(E), "edits")
