/* One-screen poster for "Do Defense Stocks Move Before the Deal?".
   Mounted by renderProjectDetail() when a project has poster: "dl". Data: poster_data.js (generated from
   trace_test.py outputs by defense-leakage/scripts/poster_data.py). Links jump to the detailed sections.

   Chart modes
     real    every deal at its real percentile rank among its company's random dates
     chance  a study built from random dates: under "no leak" each rank is uniform 0-100, so each roll
             draws fresh uniform ranks (what pure chance looks like)
     plant   a chosen share of the (filtered) deals gets an extra +X% run-up; the new value is ranked
             against the same company's random-date distribution (401 exported quantiles), exactly the
             way the real test ranks a trace. Counts and the exact binomial p update live.

   "Present" runs a guided walkthrough: one part of the poster in focus at a time, the chart building
   from chance -> a planted leak -> the real deals. Arrow keys, space or a clicker (PageUp/PageDown). */
(function () {
  const NAMES = { LMT: "Lockheed", RTX: "RTX", NOC: "Northrop", GD: "Gen. Dynamics", HII: "Huntington Ingalls",
                  LHX: "L3Harris", LDOS: "Leidos", BA: "Boeing", TXT: "Textron" };
  const ORDER = ["LMT", "RTX", "NOC", "GD", "HII", "LHX", "LDOS", "BA", "TXT"];
  const COL = { b: "#2a78d6", o: "#eb6834", pu: "#6250d6" };
  const SECTIONS = {
    question: "Step 1: Question", sources: "Step 2: Sources", deals: "Step 2: The Deals", research: "Step 3: Research",
    models: "Step 4: Models", main: "Step 5: Main Test", support: "Step 5: Supporting Tests (results)",
    sens: "Step 6: Sensitivity", status: "Where This Stands"
  };
  const FILTERS = [
    ["all", "All", () => true], ["big", "Big four", d => d.b], ["mid", "Mid-size", d => !d.b],
    ["con", "Contracts", d => d.k === "contract"], ["arms", "Arms sales", d => d.k === "arms"], ["large", "Large 5%+", d => d.s >= 5]
  ];
  // guided walkthrough: what is in focus, what the chart shows, and the line to say
  const TOUR = [
    { f: ["head"], mode: "chance", t: "The question.", x: "If news of a big Pentagon contract or arms sale leaks early, insiders can buy first, and the stock climbs <i>before</i> the public hears." },
    { f: ["how", "deals"], mode: "chance", t: "The test.", x: "For {n} large deals, measure the stock's extra move over the 15 trading days before. Compare it with {rd} ordinary 15-day stretches from the same company." },
    { f: ["chart"], mode: "chance", t: "What normal looks like.", x: "Random dates, ranked the same way: they spread out flat, and about {e} land in the top 5% by luck. Roll again and it stays near {e}." },
    { f: ["chart"], mode: "plant", share: 10, size: 5, t: "What a leak would look like.", x: "Give 1 deal in 10 a +5% run-up before the announcement: they pile into the top 5% and the test fires." },
    { f: ["chart"], mode: "real", t: "The real deals.", x: "{n} real deals: only {k} in the top 5%, where chance alone gives {e}. No pile-up." },
    { f: ["firms"], mode: "real", t: "Company by company.", x: "No company sits above its chance range, big primes or mid-size. Click one to see its deals." },
    { f: ["power", "hold"], mode: "real", t: "Could we have missed it?", x: "The same test flags {earn}% of earnings announcements and catches planted leaks {plo}–{phi}% of the time. {runs} alternative versions agree." },
    { f: ["verdict"], mode: "real", t: "Bottom line.", x: "Public prices show no trading ahead of large defense deals. It can't rule out one or two leaked deals, or trading in options." }
  ];
  let state, D, root, tip, first = true, shown = {};

  // ---------------------------------------------------------------- helpers
  function logChoose(n, k) { let s = 0; for (let i = 1; i <= k; i++) s += Math.log((n - k + i) / i); return s; }
  function pmf(k, n, p) { return Math.exp(logChoose(n, k) + k * Math.log(p) + (n - k) * Math.log(1 - p)); }
  function tailUp(k, n, p) { let s = 0; for (let i = k; i <= n; i++) s += pmf(i, n, p); return Math.min(1, s); }
  function quant(n, p, q) { let c = 0; for (let k = 0; k <= n; k++) { c += pmf(k, n, p); if (c >= q) return k; } return n; }
  const f2 = x => (x < 0.001 ? "< 0.001" : "= " + x.toFixed(x < 0.01 ? 3 : 2));
  function rng(seed) { return () => { seed |= 0; seed = (seed + 0x6D2B79F5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  // rank (0-100) of a scaled trace value within its group's random-date quantiles
  function rankIn(q, v) {
    if (v <= q[0]) return 0;
    if (v >= q[q.length - 1]) return 100;
    let lo = 0, hi = q.length - 1;
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (q[m] <= v) lo = m; else hi = m; }
    const frac = q[hi] > q[lo] ? (v - q[lo]) / (q[hi] - q[lo]) : 0;
    return 100 * (lo + frac) / (q.length - 1);
  }
  function tween(el, to, fmt, ms) {
    const key = el.dataset.k || (el.dataset.k = Math.random().toString(36).slice(2));
    const from = shown[key] ?? 0;
    shown[key] = to;
    const t0 = performance.now();
    const step = t => {
      const a = Math.min(1, (t - t0) / ms), e = 1 - Math.pow(1 - a, 3);
      el.textContent = fmt(from + (to - from) * e);
      if (a < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }

  // ---------------------------------------------------------------- navigation
  function sectionId(label) { return window.dlSectionSlug ? window.dlSectionSlug(label) : ""; }
  function go(key) {
    const det = document.getElementById("project-detail");
    endTour();
    det.classList.remove("dlp-mode");
    hideTip();
    const el = key === "top" ? null : document.getElementById(sectionId(SECTIONS[key]));
    requestAnimationFrame(() => {
      if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
      else det.scrollTo({ top: 0, behavior: "smooth" });
    });
  }
  function showPoster() {
    const det = document.getElementById("project-detail");
    det.scrollTo({ top: 0 });
    det.classList.add("dlp-mode");
    sizeAndDraw();
  }

  // ---------------------------------------------------------------- walkthrough
  function setSliders() {
    root.querySelector(".dlp-share").value = state.share;
    root.querySelector(".dlp-size").value = state.size;
    root.querySelector(".dlp-share-v").textContent = state.share + "%";
    root.querySelector(".dlp-size-v").textContent = "+" + state.size + "%";
  }
  function tourTo(i) {
    if (i < 0) return;
    if (i >= TOUR.length) { endTour(); return; }
    const s = TOUR[i], wasMode = state.mode;
    state.tour = i;
    state.mode = s.mode; state.filter = "all"; state.firm = null;
    if (s.mode === "chance" && wasMode !== "chance") state.roll++;
    if (s.share != null) { state.share = s.share; state.size = s.size; setSliders(); }
    root.classList.add("touring");
    root.querySelectorAll("[data-tour]").forEach(el => el.classList.toggle("dlp-focus", s.f.includes(el.dataset.tour)));
    root.querySelector(".dlp-tour-n").innerHTML = `${i + 1}<small>/ ${TOUR.length}</small>`;
    const tx = root.querySelector(".dlp-tour-t");
    const P = D.power, pw = [P.share10_5, P.all05, P.firm4].map(x => Math.round(x * 100));
    const fill = { n: D.main.n, k: D.main.k_up, e: Math.round(D.main.n * 0.05), rd: D.random_dates.toLocaleString(),
                   earn: D.earnings, plo: Math.min(...pw), phi: Math.max(...pw), runs: D.sens.runs };
    tx.innerHTML = `<b>${s.t}</b>` + s.x.replace(/\{(\w+)\}/g, (_, key) => fill[key]);
    tx.style.animation = "none"; void tx.offsetWidth; tx.style.animation = "";
    root.querySelector(".dlp-tour-dots").innerHTML = TOUR.map((_, j) => `<i class="${j <= i ? "on" : ""}"></i>`).join("");
    root.querySelector(".dlp-tour-btns .prev").disabled = i === 0;
    root.querySelector(".dlp-tour-btns .next").textContent = i === TOUR.length - 1 ? "Finish" : "Next →";
    draw();
  }
  function endTour() {
    if (!root || state.tour < 0) return;
    state.tour = -1; state.mode = "real";
    root.classList.remove("touring");
    root.querySelectorAll(".dlp-focus").forEach(el => el.classList.remove("dlp-focus"));
    draw();
  }
  function onKey(e) {
    const det = document.getElementById("project-detail");
    if (!root || !det || !det.classList.contains("open") || !det.classList.contains("dlp-mode")) return;
    if (e.target && /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) return;
    const next = ["ArrowRight", "ArrowDown", "PageDown", " "].includes(e.key);
    const prev = ["ArrowLeft", "ArrowUp", "PageUp"].includes(e.key);
    if (state.tour < 0) {
      if (next || e.key === "p" || e.key === "P") { e.preventDefault(); tourTo(0); }
      return;
    }
    if (next) { e.preventDefault(); tourTo(state.tour + 1); }
    else if (prev) { e.preventDefault(); tourTo(state.tour - 1); }
    else if (e.key === "Escape") { e.preventDefault(); endTour(); }
  }

  // ---------------------------------------------------------------- fit one screen
  function sizeAndDraw() {
    if (!root || !document.getElementById("project-detail").classList.contains("dlp-mode")) return;
    const nav = document.querySelector("#project-detail .detail-nav");
    const navH = nav ? nav.getBoundingClientRect().height : 72;
    root.style.setProperty("--dlp-nav", navH + "px");
    const h = window.innerHeight - navH, w = window.innerWidth;
    root.style.setProperty("--dlp-fs", Math.max(10.5, Math.min(17, h / 54, w / 92)).toFixed(2) + "px");
    draw();
  }

  // ---------------------------------------------------------------- ranks shown in each mode
  function selected() {
    const f = FILTERS.find(x => x[0] === state.filter)[2];
    return D.deals.map(d => f(d) && (!state.firm || d.t === state.firm));
  }
  function ranks(sel) {
    const deals = D.deals, out = deals.map(d => d.r), planted = new Set();
    if (state.mode === "chance") {
      const r = rng(1000 + state.roll * 7919);
      deals.forEach((d, i) => { out[i] = r() * 100; });
    } else if (state.mode === "plant") {
      const idx = deals.map((d, i) => i).filter(i => sel[i]);
      const r = rng(4242);
      const order = idx.map(i => [r(), i]).sort((a, b) => a[0] - b[0]).map(x => x[1]);
      const k = Math.round(state.share / 100 * idx.length);
      order.slice(0, k).forEach(i => {
        const d = deals[i];
        out[i] = rankIn(D.groups[d.g], d.v + state.size / d.n);
        planted.add(i);
      });
    }
    return { r: out, planted };
  }

  // ---------------------------------------------------------------- the chart
  function draw() {
    const wrap = root.querySelector(".dlp-svgwrap");
    const svg = wrap.querySelector("svg");
    const W = wrap.clientWidth, H = wrap.clientHeight;
    if (W < 50 || H < 50) return;
    const sel = selected();
    const deals = D.deals;
    const { r: R, planted } = ranks(sel);
    const n = sel.filter(Boolean).length;
    const padL = 30, padR = 6, padT = 18, padB = 34;
    const pw = W - padL - padR, ph = H - padT - padB;
    const bw = pw / 20;
    const bins = Array.from({ length: 20 }, () => []);
    deals.forEach((d, i) => { if (sel[i]) bins[Math.min(19, Math.floor(R[i] / 5))].push(i); });
    bins.forEach(b => b.sort((a, c) => R[a] - R[c]));
    const hiQ = quant(n, 0.05, 0.95);
    const maxBin = Math.max(hiQ + 1, ...bins.map(b => b.length), 1);
    let best = { s: 0, c: 1 };
    for (let c = 1; c <= 8; c++) {
      const s = Math.min((bw - 2) / c, ph / Math.ceil(maxBin / c));
      if (s > best.s) best = { s, c };
    }
    const s = Math.min(best.s, 26), cols = best.c, rad = Math.max(1.5, s / 2 - 0.6);
    const yOf = rowsUp => padT + ph - rowsUp * s;
    const exp = n * 0.05, lo = quant(n, 0.05, 0.05), hi = hiQ;

    if (!svg.querySelector("g.bg")) {
      svg.innerHTML = `<g class="bg"></g><g class="dots"></g><g class="fg dlp-axis"></g>`;
      const gd = svg.querySelector("g.dots");
      deals.forEach((d, i) => {
        const c = document.createElementNS("http://www.w3.org/2000/svg", "circle");
        c.setAttribute("class", "dlp-dot");
        c.setAttribute("cx", 0); c.setAttribute("cy", 0);
        c.style.opacity = 0;
        c.dataset.i = i;
        c.addEventListener("mouseenter", ev => showTip(ev, i));
        c.addEventListener("mousemove", moveTip);
        c.addEventListener("mouseleave", hideTip);
        gd.appendChild(c);
      });
    }
    svg.querySelector("g.bg").innerHTML = `
      <rect x="${padL + 19 * bw}" y="${padT - 14}" width="${bw}" height="${ph + 14}" fill="${COL.o}" opacity="0.12" rx="4"></rect>
      <rect x="${padL}" y="${padT - 14}" width="${bw}" height="${ph + 14}" fill="${COL.pu}" opacity="0.08" rx="4"></rect>
      <rect x="${padL}" y="${yOf(hi / cols)}" width="${pw}" height="${Math.max(0, yOf(lo / cols) - yOf(hi / cols))}" fill="#1b1e24" opacity="0.06"></rect>
      <line x1="${padL}" x2="${padL + pw}" y1="${yOf(exp / cols)}" y2="${yOf(exp / cols)}" stroke="#1b1e24" stroke-opacity="0.7" stroke-dasharray="5 4" stroke-width="1.2"></line>`;
    const ticks = [0, 25, 50, 75, 100].map(t => `<text x="${padL + pw * t / 100}" y="${padT + ph + 14}" text-anchor="middle">${t}</text>`).join("");
    svg.querySelector("g.fg").innerHTML = `<line x1="${padL}" x2="${padL + pw}" y1="${padT + ph + 1}" y2="${padT + ph + 1}" stroke="#9aa1ab"></line>${ticks}
      <text x="${padL + pw / 2}" y="${padT + ph + 29}" text-anchor="middle">percentile rank among the company's own random dates &#8594;</text>
      <text x="${padL + 19.5 * bw}" y="${padT - 4}" text-anchor="middle" style="fill:${COL.o};font-weight:600">top 5%</text>
      <text x="${padL + 0.5 * bw}" y="${padT - 4}" text-anchor="middle" style="fill:${COL.pu};font-weight:600">bottom</text>
      <text x="${padL - 6}" y="${yOf(exp / cols) + 4}" text-anchor="end" style="fill:#1b1e24;font-weight:600">${exp.toFixed(0)}</text>
      <text x="${padL - 6}" y="${yOf(hi / cols) + 4}" text-anchor="end">${hi}</text>
      <text x="${padL - 6}" y="${yOf(lo / cols) + 4}" text-anchor="end">${lo}</text>`;

    const pos = {};
    bins.forEach((b, bi) => b.forEach((i, j) => {
      const col = j % cols, row = Math.floor(j / cols);
      const x0 = padL + bi * bw + (bw - cols * s) / 2;
      pos[i] = [x0 + col * s + s / 2, padT + ph - row * s - s / 2];
    }));
    const dots = [...svg.querySelectorAll("circle.dlp-dot")];
    if (first) {
      // entrance: every dot starts on the baseline under its bar and stacks up, left to right
      dots.forEach(c => {
        const p = pos[+c.dataset.i];
        if (!p) return;
        c.style.transition = "none";
        c.style.transform = `translate(${p[0]}px, ${padT + ph + s}px)`;
      });
      svg.getBoundingClientRect();
      dots.forEach(c => { c.style.transition = ""; });
    }
    dots.forEach(c => {
      const i = +c.dataset.i;
      c.setAttribute("r", rad);
      const rr = R[i];
      c.setAttribute("fill", rr >= 95 ? COL.o : rr < 5 ? COL.pu : COL.b);
      c.classList.toggle("planted", planted.has(i));
      c.style.transitionDelay = first ? `${(R[i] * 7 + Math.random() * 80).toFixed(0)}ms` : "0ms";
      if (pos[i]) {
        c.style.transform = `translate(${pos[i][0]}px, ${pos[i][1]}px)`;
        c.style.opacity = 1; c.style.pointerEvents = "auto";
      } else { c.style.opacity = 0; c.style.pointerEvents = "none"; }
    });
    first = false;

    // readout
    let kUp = 0, kDn = 0, sum = 0;
    deals.forEach((d, i) => { if (sel[i]) { if (R[i] >= 95) kUp++; if (R[i] < 5) kDn++; sum += R[i]; } });
    const mr = sum / Math.max(1, n), pUp = tailUp(kUp, n, 0.05);
    tween(root.querySelector(".dlp-k-up"), kUp, v => Math.round(v), 700);
    root.querySelector(".dlp-k-n").textContent = `of ${n}`;
    root.querySelector(".dlp-k-up-c").innerHTML = `in the top 5% &middot; chance ${exp.toFixed(1)} (90%: ${lo}&ndash;${hi})`;
    tween(root.querySelector(".dlp-k-dn"), kDn, v => Math.round(v), 700);
    root.querySelector(".dlp-k-dn-c").innerHTML = `in the bottom 5% &middot; chance ${exp.toFixed(1)}`;
    tween(root.querySelector(".dlp-mr"), mr, v => v.toFixed(1), 700);
    const who = (state.firm ? NAMES[state.firm] : FILTERS.find(x => x[0] === state.filter)[1]).replace(/^All$/, "All deals");
    const v = root.querySelector(".dlp-verdict-line");
    const chart = root.querySelector(".dlp-chart");
    const leak = n >= 8 && pUp < 0.05;
    chart.classList.toggle("alarm", leak && state.mode === "plant");
    const badge = root.querySelector(".dlp-badge");
    if (state.mode === "real") {
      badge.className = "dlp-badge"; badge.textContent = "Real data";
      v.innerHTML = n < 8 ? `<b>${who}:</b> too few deals to test.`
        : `<b>${who}:</b> ${leak ? `<span class="alarm">more run-ups than chance</span>` : `no more run-ups than chance`} (exact binomial p ${f2(pUp)}).`;
    } else if (state.mode === "chance") {
      badge.className = "dlp-badge chance"; badge.textContent = `Chance study #${state.roll}`;
      v.innerHTML = `Random dates in place of ${n} deals: <b>${kUp}</b> land in the top 5% by luck alone. Roll again: it moves around ${exp.toFixed(0)}.`;
    } else {
      badge.className = "dlp-badge sim"; badge.textContent = "Simulated leak";
      const k = planted.size;
      v.innerHTML = k === 0 ? `Nothing planted: this is the real data. Raise the sliders.`
        : `${k} deals given +${state.size}%: <b>${kUp}</b> in the top 5% (chance ${exp.toFixed(0)}) &rarr; ${leak ? `<span class="alarm">leak detected</span>` : `<span>not detected</span>`} (p ${f2(pUp)}).`;
    }
    root.querySelectorAll(".dlp-chip").forEach(b => b.classList.toggle("on", b.dataset.f === state.filter && !state.firm));
    root.querySelectorAll(".dlp-firm").forEach(b => b.classList.toggle("on", b.dataset.t === state.firm));
    root.querySelectorAll(".dlp-seg button").forEach(b => b.classList.toggle("on", b.dataset.m === state.mode));
    chart.classList.toggle("planting", state.mode === "plant");
    chart.classList.toggle("chance", state.mode === "chance");
  }

  // ---------------------------------------------------------------- tooltip
  function showTip(ev, i) {
    const d = D.deals[i];
    const { r: R, planted } = ranks(selected());
    const rr = R[i];
    let html;
    if (state.mode === "chance") {
      html = `A random date standing in for a <b>${NAMES[d.t]}</b> deal<br>Rank: <b>${rr.toFixed(0)}</b>${rr >= 95 ? ' <span class="r">(top 5%, by luck)</span>' : ""}`;
    } else {
      const top = rr >= 95, bot = rr < 5;
      html = `<b>${NAMES[d.t]}</b> &middot; ${d.k === "arms" ? "arms sale" : "DoD contract"} &middot; public ${d.d}<br>
        <span style="color:#b9bec6">${d.x}</span><br>
        15-day run-up vs. expected: <b>${d.c > 0 ? "+" : ""}${d.c.toFixed(1)}%</b>${planted.has(i) ? ` <span class="r">+ ${state.size}% planted</span>` : ""}<br>
        Rank among ${NAMES[d.t]}'s random dates: <b class="${top ? "r" : ""}">${rr.toFixed(0)}</b>${planted.has(i) ? ` (was ${d.r.toFixed(0)})` : ""}${top ? " (top 5%)" : bot ? " (bottom 5%)" : ""}<br>
        Size: ${d.s.toFixed(1)}% of a year's revenue`;
    }
    tip.innerHTML = html;
    tip.classList.add("on");
    moveTip(ev);
  }
  function moveTip(ev) {
    const r = tip.getBoundingClientRect();
    let x = ev.clientX + 14, y = ev.clientY + 14;
    if (x + r.width > window.innerWidth - 8) x = ev.clientX - r.width - 14;
    if (y + r.height > window.innerHeight - 8) y = ev.clientY - r.height - 14;
    tip.style.left = x + "px"; tip.style.top = y + "px";
  }
  function hideTip() { if (tip) tip.classList.remove("on"); }

  // ---------------------------------------------------------------- build
  function firmStrip() {
    const max = Math.max(...D.firms.map(f => Math.max(f.hi, f.k))) + 0.5;
    const pct = x => (100 * x / max).toFixed(1) + "%";
    return ORDER.map(t => D.firms.find(f => f.t === t)).filter(Boolean).map(f => `
      <div class="dlp-firm" data-t="${f.t}" title="${NAMES[f.t]}: ${f.k} of ${f.n} deals in its top 5%, chance ${f.e.toFixed(1)}, p = ${f.p.toFixed(2)}. Click to show only ${NAMES[f.t]} in the chart.">
        <span>${NAMES[f.t]}</span>
        <span class="track"><span class="rng" style="left:${pct(f.lo)};width:calc(${pct(f.hi - f.lo)} + 2px)"></span><span class="exp" style="left:${pct(f.e)}"></span><span class="dot" style="left:${pct(f.k)}"></span></span>
        <em>${f.k}/${f.n}</em>
      </div>`).join("");
  }

  function build() {
    const m = D.main, P = D.power;
    const nCon = D.deals.filter(d => d.k === "contract").length, nArms = D.deals.length - nCon;
    const firmsAbove = D.firms.filter(f => f.p < 0.05).length;
    return `
    <div class="dlp-head">
      <div data-tour="head">
        <div class="dlp-kicker">MA491 &middot; Project 3 &middot; Event study &middot; 2010&ndash;2026</div>
        <h1 class="dlp-title">Do defense stocks move <em>before</em> the deal is public?</h1>
        <p class="dlp-dek">If word of a big Pentagon contract or arms sale got out early, people in the know could buy first, and the stock would climb <em>before</em> the announcement. I tested ${m.n} large deals at 9 public defense companies against each company's own ordinary trading.</p>
      </div>
      <div class="dlp-verdict" data-tour="verdict">
        <small>The answer</small>
        <b>No sign of leakage.</b>
        <span><strong>${m.k_up} of ${m.n}</strong> deals ran up like the top 5% of ordinary trading. Chance alone gives ${(m.n * 0.05).toFixed(0)}. No company stands out.</span>
      </div>
    </div>
    <div class="dlp-body">
      <div class="dlp-col">
        <div class="dlp-card" data-tour="how">
          <h3>How it works <button class="dlp-link" data-go="main">Full method &#8594;</button></h3>
          <div class="dlp-steps">
            <div class="dlp-step"><i>1</i><div><b>Pick random dates</b><span>${D.random_dates.toLocaleString()} ordinary days from the same 9 companies, every year 2010&ndash;2026. No deal news, no earnings nearby.</span></div></div>
            <div class="dlp-step"><i>2</i><div><b>Trace 15 trading days</b><span>How much the stock beat what the market and rival primes predicted, over the 15 days before each date and each deal.</span></div></div>
            <div class="dlp-step"><i>3</i><div><b>Rank every deal</b><span>Where each deal falls among its own company's random dates. Ordinary deals spread evenly; leaked deals pile up at the top.</span></div></div>
          </div>
          <p class="dlp-mini" style="margin-top:0.45em">No cut-off for &ldquo;suspicious&rdquo; is picked in advance: &ldquo;extreme&rdquo; just means the top 5% of what that stock normally does.</p>
        </div>
        <div class="dlp-card dlp-grow" data-tour="deals">
          <h3>The deals <button class="dlp-link" data-go="deals">Data &#8594;</button></h3>
          <div class="dlp-facts">
            <div><b>${m.n}</b>deals, each &ge;1% of the firm's yearly revenue</div>
            <div><b>9</b>public firms: big four primes + 5 mid-size</div>
            <div><b>${nCon}</b>DoD contracts (USAspending)</div>
            <div><b>${nArms}</b>arms sales (Federal Register)</div>
          </div>
          <p class="dlp-mini">Prices: Yahoo Finance. Weeks with an earnings release are screened out, as is any deal with another deal inside its 15 days.</p>
          <p style="margin-top:auto"><button class="dlp-link" data-go="question">The question &amp; assumptions &#8594;</button><br><button class="dlp-link" data-go="research">How the news travels &#8594;</button></p>
        </div>
      </div>
      <div class="dlp-card dlp-chart" data-tour="chart">
        <div class="dlp-chart-top">
          <div>
            <div class="dlp-chart-title">Every deal, ranked against its own company's ordinary days</div>
            <div class="dlp-chart-sub">Each dot is one deal; hover for it. A leak would stack dots in the <b style="color:#eb6834">orange</b> zone. Dashed line = what chance gives per bar; grey band = its 90% range.</div>
          </div>
          <span class="dlp-badge">Real data</span>
        </div>
        <div class="dlp-controls">
          <div class="dlp-seg"><button data-m="real">Real deals</button><button data-m="chance">Chance only</button><button data-m="plant">Plant a leak</button></div>
          <button class="dlp-roll">Roll again</button>
          <div class="dlp-chips">${FILTERS.map(f => `<button class="dlp-chip" data-f="${f[0]}">${f[1]}</button>`).join("")}</div>
        </div>
        <div class="dlp-sliders">
          <label>Deals leaking <input type="range" class="dlp-share" min="0" max="30" step="1" value="10"> <b class="dlp-share-v">10%</b></label>
          <label>Extra run-up <input type="range" class="dlp-size" min="1" max="10" step="0.5" value="5"> <b class="dlp-size-v">+5%</b></label>
        </div>
        <div class="dlp-svgwrap"><svg role="img" aria-label="Dot histogram of every deal's percentile rank"></svg></div>
        <div class="dlp-read">
          <div class="up"><b><span class="dlp-k-up">0</span> <small class="dlp-k-n"></small></b><span class="dlp-k-up-c"></span></div>
          <div class="dn"><b class="dlp-k-dn">0</b><span class="dlp-k-dn-c"></span></div>
          <div><b class="dlp-mr">0</b>average rank &middot; 50 = ordinary</div>
        </div>
        <div class="dlp-verdict-line"></div>
      </div>
      <div class="dlp-col">
        <div class="dlp-card" data-tour="firms">
          <h3>By company <button class="dlp-link" data-go="main">Detail &#8594;</button></h3>
          <div class="dlp-firms">${firmStrip()}</div>
          <p class="dlp-mini"><b>${firmsAbove} of 9</b> firms above chance (dot past the grey range); adjusted p = ${m.firm_adj.toFixed(2)}. Click a firm to filter the chart.</p>
        </div>
        <div class="dlp-card" data-tour="power">
          <h3>Could it catch a leak? <button class="dlp-link" data-go="main">Method check &#8594;</button></h3>
          <div class="dlp-checks">
            <div class="dlp-check"><b>${D.earnings}%</b><span>of ${D.n_earn} earnings days land in the top 5% (vs. 5%): it sees real news</span></div>
            <div class="dlp-check"><b>${Math.round(P.share10_5 * 100)}%</b><span>caught when 10% of deals get a planted +5% run-up</span></div>
            <div class="dlp-check"><b>${Math.round(P.all05 * 100)}%</b><span>caught when every deal gets +0.5%</span></div>
            <div class="dlp-check"><b>${Math.round(P.firm4 * 100)}%</b><span>caught when one company's deals get +4%</span></div>
          </div>
        </div>
        <div class="dlp-card dlp-grow" data-tour="hold">
          <h3>Does it hold up? <button class="dlp-link" data-go="sens">Stress test &#8594;</button></h3>
          <p><span class="dlp-big">${D.sens.flagged} of ${D.sens.runs}</span> one-change re-runs find a run-up (window, model, matching, COVID crash, deal type, volume).</p>
          <p class="dlp-mini">Volume: ${D.volume.k} deals in the top 5% (chance 16). One surprise: deals sit slightly <em>below</em> normal (average rank ${m.mean_rank}), mostly mid-size firms. That's the wrong direction for a leak; the cause is still open.</p>
        </div>
      </div>
    </div>
    <div class="dlp-foot">
      <div class="dlp-bottom"><b>Bottom line:</b> <span>public price data shows no trading ahead of large defense deals. It can't rule out one or two leaked deals, or trading in options.</span></div>
      <div class="dlp-nav">
        <button class="present" data-tourstart>&#9654; Present</button>
        <button data-go="question">Question</button><button data-go="deals">Data</button><button data-go="research">Research</button>
        <button data-go="models">Models</button><button data-go="main">Main test</button><button data-go="support">Supporting tests</button>
        <button data-go="sens">Stress test</button><button class="full" data-go="top">Full study &#8595;</button>
      </div>
      <div class="dlp-tour">
        <div class="dlp-tour-n"></div>
        <div class="dlp-tour-t"></div>
        <div class="dlp-tour-btns"><span class="dlp-tour-dots"></span><span class="dlp-keys">&larr; &rarr; keys &middot; Esc</span><button class="prev">&larr; Back</button><button class="next">Next &rarr;</button><button class="end" title="Exit walkthrough">&#10005;</button></div>
      </div>
    </div>`;
  }

  function mount() {
    D = window.DL_POSTER_DATA;
    const det = document.getElementById("project-detail");
    const content = document.getElementById("detail-content");
    if (!D || !det || !content) return;
    state = { filter: "all", firm: null, mode: "real", roll: 0, share: 10, size: 5, tour: -1 };
    first = true; shown = {};
    root = document.createElement("div");
    root.id = "dlp-poster";
    root.className = "dlp";
    root.innerHTML = build();
    content.prepend(root);
    if (!tip) { tip = document.createElement("div"); tip.className = "dlp-tip"; document.body.appendChild(tip); }
    if (!document.getElementById("dlp-back")) {
      const b = document.createElement("button");
      b.id = "dlp-back";
      b.innerHTML = "&#8593; Back to poster";
      b.addEventListener("click", showPoster);
      // lives on <body>: #project-detail is transformed, which would make position:fixed scroll with the page
      document.body.appendChild(b);
      const sync = () => {
        const on = det.classList.contains("open") && det.classList.contains("dlp-has") && !det.classList.contains("dlp-mode");
        b.style.display = on ? "flex" : "none";
      };
      new MutationObserver(sync).observe(det, { attributes: true, attributeFilter: ["class"] });
      sync();
      document.addEventListener("keydown", e => onKey(e));
    }
    det.classList.add("dlp-has", "dlp-mode");
    root.addEventListener("click", e => {
      const g = e.target.closest("[data-go]");
      if (g) { go(g.dataset.go); return; }
      if (e.target.closest("[data-tourstart]")) { tourTo(0); return; }
      if (e.target.closest(".dlp-tour-btns .next")) { tourTo(state.tour + 1); return; }
      if (e.target.closest(".dlp-tour-btns .prev")) { tourTo(state.tour - 1); return; }
      if (e.target.closest(".dlp-tour-btns .end")) { endTour(); return; }
      const sg = e.target.closest(".dlp-seg button");
      if (sg) { if (sg.dataset.m === "chance" && state.mode !== "chance") state.roll++; state.mode = sg.dataset.m; draw(); return; }
      if (e.target.closest(".dlp-roll")) { state.roll++; draw(); return; }
      const c = e.target.closest(".dlp-chip");
      if (c) { state.filter = c.dataset.f; state.firm = null; draw(); return; }
      const f = e.target.closest(".dlp-firm");
      if (f) { state.firm = state.firm === f.dataset.t ? null : f.dataset.t; state.filter = "all"; draw(); }
    });
    root.addEventListener("input", e => {
      if (e.target.classList.contains("dlp-share")) { state.share = +e.target.value; root.querySelector(".dlp-share-v").textContent = state.share + "%"; }
      else if (e.target.classList.contains("dlp-size")) { state.size = +e.target.value; root.querySelector(".dlp-size-v").textContent = "+" + state.size + "%"; }
      else return;
      draw();
    });
    requestAnimationFrame(() => requestAnimationFrame(sizeAndDraw));
    // redraw whenever the chart's box changes (web fonts loading, window resize, zoom)
    if (window.ResizeObserver) {
      let last = "";
      new ResizeObserver(() => {
        const w = root && root.querySelector(".dlp-svgwrap");
        if (!w) return;
        const k = w.clientWidth + "x" + w.clientHeight;
        if (k !== last) { last = k; draw(); }
      }).observe(root.querySelector(".dlp-svgwrap"));
    }
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => root && sizeAndDraw());
  }

  function unmount() {
    const det = document.getElementById("project-detail");
    if (det) det.classList.remove("dlp-has", "dlp-mode");
    hideTip();
    root = null;
  }

  window.addEventListener("resize", () => { if (root) sizeAndDraw(); });
  window.DLPoster = { mount, unmount, showPoster };
})();
