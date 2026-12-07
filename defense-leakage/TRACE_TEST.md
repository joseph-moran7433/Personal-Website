# Main test: random-date traces (2026-12-07)

Script: `scripts/trace_test.py` (about 1 minute), figures `scripts/trace_figures.py`, site edits
`scripts/site_trace_edits.py`. Outputs: `data/full/trace_*.csv`, `trace_summary.json`, `trace_log.txt`.

## The design (instructor feedback)
Do not pick a cut-off for "anomalous" in advance. Build the distribution of ordinary 15-day stretches from
random dates in each company's own history (all years), rank each deal's stretch in it, and test whether
deals land in the extreme end more often than they should (5% in the top 5%).

| Piece | Rule |
|---|---|
| Trace | days −15..−1 (day 0 excluded, so the public reaction can't count) |
| Value | M4 cumulative abnormal return / (estimation sd × √15); raw % as a check |
| Deals | ≥1% of revenue; one per firm per trading day; no other same-firm deal with day 0 in −15..−1; no earnings in −15..+5 → **323** (968 → 505 clean traces → 332 no earnings → 323 with price history) |
| Random dates | **every** trading day of the firm (2010–2026) passing the same screens: no same-firm deal with day 0 in −15..0, no earnings in −15..+5. 457–2,724 per firm; every year covered |
| Comparison set | same firm and quarter-end status, all years pooled (209–1,726 dates per deal) |
| Null | 10,000 studies: each deal swapped for a random date of its own comparison set (that date left out of its own set) |

## Problems found and fixed while building it
1. **Old merge rule could leave another deal's news inside the window.** Supporting tests merge same-firm
   deals ≤10 days apart and keep the largest; the kept deal's −10..−1 window can hold the smaller deal's day 0.
   The trace test keeps only deals whose trace holds no other same-firm deal.
2. **Old random-date pool was a sample** (≤40 per firm-year-quarter-end, deal exclusion only around kept
   deals, RTX from 2021). Now every eligible day, excluded around every ≥1% deal.
3. **First random-date rule was stricter than the deal rule** (±15 days from any deal): Lockheed kept 297
   dates, none in 2023–24. Now random dates pass exactly the deal screens (Lockheed 803); the strict rule is a check.
4. **First null chained deals within 15 days into blocks** to keep overlap; with 323 deals that made 100 long
   blocks that could only land on a few dates, and the null was biased (11.1 expected top-5% deals instead of
   15.95). Replaced by independent draws (mean 15.9 = exact expectation). Dependence check: firms' residual
   15-day moves correlate −0.68..+0.38 (mean ≈ 0); moving same-day deals together gives sd 3.83 vs 3.90.
5. The rolling computation is checked against `full_study.series` on random firm-days (max diff 4e-11).

## Results (M4)
| Test | Chance | Real | p |
|---|---|---|---|
| Top-5% count | 16.2 (90%: 10–23) | 11 | 0.93 (binomial 0.93) |
| Bottom-5% count | 16.2 | 21 | 0.12 |
| Mean rank | 50 | 45.6 | 1.00 up; 0.003 lower than normal |
| By firm (min p, 9 firms) | | GD 3 of 43, p 0.35 | 0.92 adjusted |
| Volume V2 top-5% | 16.2 | 14 | 0.72 |
| Rank uniformity (χ², 20 bins) | | 29.8 | 0.054 |

Method checks: earnings day 0 lands in the firm's top 5% of random day 0s 61% of the time (|price|), 50%
(volume). Planted run-ups (cut-offs from 5,000 unplanted studies, power on 5,000 others): top-5% count
86% for 10% of deals +5%, 81% at 20% of deals +3%; mean rank 90% for every deal +0.5%; by-firm 84% for one firm +4%;
false alarms 4.3–4.9%.

21 one-change runs (window −10..−1, strict random dates, raw %, M1, M2, firm-only / firm-year /
firm-month matching, same-day dependence, no Feb–Apr 2020, 10% / 1% tails, contracts, arms, new awards,
modifications, large, big four, mid-caps, 2018+, volume): no run-up in any (lowest top-5% p 0.45).
Below-normal lean: mean rank 43–47 in most runs; mid-caps 40.8 (BA, HII, TXT, LDOS 39–40), contracts 44.4,
big four 50.4 and arms sales 50.1 normal. Wrong sign for a leak; cause open (A1 dating).
