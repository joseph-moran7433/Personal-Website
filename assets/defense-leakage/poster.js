/* One-screen poster for "Do Defense Stocks Move Before the Deal?".
   Mounted by renderProjectDetail() when a project has poster: "dl". Data: poster_data.js (generated from
   trace_test.py outputs by defense-leakage/scripts/poster_data.py). Links jump to the detailed sections. */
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
    ["all", "All 323", () => true], ["big", "Big four", d => d.b], ["mid", "Mid-size firms", d => !d.b],
    ["con", "Contracts", d => d.k === "contract"], ["arms", "Arms sales", d => d.k === "arms"], ["large", "Large (5%+ of revenue)", d => d.s >= 5]
  ];
  let state = { filter: "all", firm: null };
  let D, root, tip;

  // ---------------------------------------------------------------- binomial helpers (exact)
  function logChoose(n, k) { let s = 0; for (let i = 1; i <= k; i++) s += Math.log((n - k + i) / i); return s; }
  function pmf(k, n, p) { return Math.exp(logChoose(n, k) + k * Math.log(p) + (n - k) * Math.log(1 - p)); }
  function tailUp(k, n, p) { let s = 0; for (let i = k; i <= n; i++) s += pmf(i, n, p); return Math.min(1, s); }
  function quant(n, p, q) { let c = 0; for (let k = 0; k <= n; k++) { c += pmf(k, n, p); if (c >= q) return k; } return n; }
  const f2 = x => (x < 0.001 ? "<0.001" : x.toFixed(x < 0.01 ? 3 : 2));

  // ---------------------------------------------------------------- navigation
  function sectionId(label) { return window.dlSectionSlug ? window.dlSectionSlug(label) : ""; }
  function go(key) {
    const det = document.getElementById("project-detail");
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

  // ---------------------------------------------------------------- layout sizing (fit one screen)
  function sizeAndDraw() {
    if (!root || !document.getElementById("project-detail").classList.contains("dlp-mode")) return;
    const nav = document.querySelector("#project-detail .detail-nav");
    const navH = nav ? nav.getBoundingClientRect().height : 72;
    root.style.setProperty("--dlp-nav", navH + "px");
    const h = window.innerHeight - navH, w = window.innerWidth;
    const fs = Math.max(10.5, Math.min(17, h / 54, w / 92));
    root.style.setProperty("--dlp-fs", fs.toFixed(2) + "px");
    draw();
  }

  // ---------------------------------------------------------------- the chart
  function selected() {
    const f = FILTERS.find(x => x[0] === state.filter)[2];
    return D.deals.map(d => f(d) && (!state.firm || d.t === state.firm));
  }

  function draw() {
    const wrap = root.querySelector(".dlp-svgwrap");
    const svg = wrap.querySelector("svg");
    const W = wrap.clientWidth, H = wrap.clientHeight;
    if (W < 50 || H < 50) return;
    const sel = selected();
    const deals = D.deals;
    const n = sel.filter(Boolean).length;
    const padL = 30, padR = 6, padT = 18, padB = 34;
    const pw = W - padL - padR, ph = H - padT - padB;
    const bw = pw / 20;
    const bins = Array.from({ length: 20 }, () => []);
    deals.forEach((d, i) => { if (sel[i]) bins[Math.min(19, Math.floor(d.r / 5))].push(i); });
    bins.forEach(b => b.sort((a, c) => deals[a].r - deals[c].r));
    const maxBin = Math.max(quant(n, 0.05, 0.95) + 1, ...bins.map(b => b.length), 1);
    let best = { s: 0, c: 1 };
    for (let c = 1; c <= 6; c++) {
      const s = Math.min((bw - 2) / c, ph / Math.ceil(maxBin / c));
      if (s > best.s) best = { s, c };
    }
    const s = Math.min(best.s, 26), cols = best.c, rad = Math.max(1.6, s / 2 - 0.6);
    const yOf = rowsUp => padT + ph - rowsUp * s;
    const exp = n * 0.05, lo = quant(n, 0.05, 0.05), hi = quant(n, 0.05, 0.95);

    // static layers (rebuilt each draw); dots are persistent so they animate between filters
    let g0 = svg.querySelector("g.bg");
    if (!g0) {
      svg.innerHTML = '<g class="bg"></g><g class="dots"></g><g class="fg dlp-axis"></g>';
      g0 = svg.querySelector("g.bg");
      const gd = svg.querySelector("g.dots");
      deals.forEach((d, i) => {
        const c = document.createElementNS("http://www.w3.org/2000/svg", "circle");
        c.setAttribute("class", "dlp-dot");
        c.setAttribute("cx", 0); c.setAttribute("cy", 0);
        c.style.transform = `translate(${padL + pw / 2}px, ${padT + ph}px)`;
        c.setAttribute("fill", d.r >= 95 ? COL.o : d.r < 5 ? COL.pu : COL.b);
        c.dataset.i = i;
        c.addEventListener("mouseenter", ev => showTip(ev, d));
        c.addEventListener("mousemove", moveTip);
        c.addEventListener("mouseleave", hideTip);
        gd.appendChild(c);
      });
    }
    const rowsExp = exp / cols, rowsLo = lo / cols, rowsHi = hi / cols;
    g0.innerHTML = `
      <rect x="${padL + 19 * bw}" y="${padT - 14}" width="${bw}" height="${ph + 14}" fill="${COL.o}" opacity="0.08" rx="4"></rect>
      <rect x="${padL}" y="${padT - 14}" width="${bw}" height="${ph + 14}" fill="${COL.pu}" opacity="0.07" rx="4"></rect>
      <rect x="${padL}" y="${yOf(rowsHi)}" width="${pw}" height="${Math.max(0, yOf(rowsLo) - yOf(rowsHi))}" fill="#dcdad3" opacity="0.55"></rect>
      <line x1="${padL}" x2="${padL + pw}" y1="${yOf(rowsExp)}" y2="${yOf(rowsExp)}" stroke="#1b1e24" stroke-dasharray="5 4" stroke-width="1.3"></line>`;
    const fg = svg.querySelector("g.fg");
    const ticks = [0, 25, 50, 75, 100].map(t => `<text x="${padL + pw * t / 100}" y="${padT + ph + 14}" text-anchor="middle">${t}</text>`).join("");
    fg.innerHTML = `<line x1="${padL}" x2="${padL + pw}" y1="${padT + ph + 1}" y2="${padT + ph + 1}" stroke="#5c6470"></line>${ticks}
      <text x="${padL + pw / 2}" y="${padT + ph + 29}" text-anchor="middle">percentile rank among the company's own random dates &#8594;</text>
      <text x="${padL + 19.5 * bw}" y="${padT - 4}" text-anchor="middle" style="fill:${COL.o};font-weight:700">top 5%</text>
      <text x="${padL + 0.5 * bw}" y="${padT - 4}" text-anchor="middle" style="fill:${COL.pu};font-weight:700">bottom</text>
      <text x="${padL - 6}" y="${yOf(rowsExp) + 4}" text-anchor="end" style="font-weight:700;fill:#1b1e24">${exp.toFixed(0)}</text>

      <text x="${padL - 6}" y="${yOf(rowsHi) + 4}" text-anchor="end">${hi}</text>
      <text x="${padL - 6}" y="${yOf(rowsLo) + 4}" text-anchor="end">${lo}</text>`;

    // place dots
    const pos = {};
    bins.forEach((b, bi) => b.forEach((i, j) => {
      const col = j % cols, row = Math.floor(j / cols);
      const x0 = padL + bi * bw + (bw - cols * s) / 2;
      pos[i] = [x0 + col * s + s / 2, padT + ph - row * s - s / 2];
    }));
    svg.querySelectorAll("circle.dlp-dot").forEach(c => {
      const i = +c.dataset.i;
      c.setAttribute("r", rad);
      if (pos[i]) {
        c.style.transform = `translate(${pos[i][0]}px, ${pos[i][1]}px)`;
        c.style.opacity = 1; c.style.pointerEvents = "auto";
      } else { c.style.opacity = 0; c.style.pointerEvents = "none"; }
    });

    // readout
    const ks = deals.filter((d, i) => sel[i]);
    const kUp = ks.filter(d => d.r >= 95).length, kDn = ks.filter(d => d.r < 5).length;
    const mr = ks.reduce((a, d) => a + d.r, 0) / Math.max(1, n);
    const pUp = tailUp(kUp, n, 0.05);
    const label = (state.firm ? NAMES[state.firm] + " · " : "") + FILTERS.find(x => x[0] === state.filter)[1].replace("All 323", state.firm ? "all deals" : "all 323 deals");
    root.querySelector(".dlp-read").innerHTML = `
      <div class="up"><b>${kUp} <small>of ${n}</small></b>in the top 5% &middot; chance ${exp.toFixed(1)} (90%: ${lo}&ndash;${hi})</div>
      <div class="dn"><b>${kDn}</b>in the bottom 5% &middot; chance ${exp.toFixed(1)}</div>
      <div><b>${mr.toFixed(1)}</b>average rank &middot; 50 = ordinary</div>`;
    const v = root.querySelector(".dlp-verdict-line");
    v.innerHTML = n < 8 ? `<b>${label}:</b> too few deals to test.`
      : `<b>${label}:</b> ${pUp < 0.05 ? `<span style="color:${COL.o}">more run-ups than chance</span>` : "no more run-ups than chance"} (exact binomial p = ${f2(pUp)}).`;
    root.querySelectorAll(".dlp-chip").forEach(b => b.classList.toggle("on", b.dataset.f === state.filter));
    root.querySelectorAll(".dlp-firm").forEach(b => b.classList.toggle("on", b.dataset.t === state.firm));
  }

  // ---------------------------------------------------------------- tooltip
  function showTip(ev, d) {
    const top = d.r >= 95, bot = d.r < 5;
    tip.innerHTML = `<b>${NAMES[d.t]}</b> &middot; ${d.k === "arms" ? "arms sale" : "contract"} &middot; public ${d.d}<br>
      <span style="color:#c9ccd1">${d.x}</span><br>
      15-day run-up vs. expected: <b>${d.c > 0 ? "+" : ""}${d.c.toFixed(1)}%</b><br>
      Rank among ${NAMES[d.t]}'s random dates: <b class="${top ? "r" : ""}">${d.r.toFixed(0)}</b>${top ? " (top 5%)" : bot ? " (bottom 5%)" : ""}<br>
      Size: ${d.s.toFixed(1)}% of a year's revenue`;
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
      <div>
        <div class="dlp-kicker">MA491 &middot; Project 3 &middot; Event study &middot; 2010&ndash;2026</div>
        <h1 class="dlp-title">Do defense stocks move <em>before</em> the deal is public?</h1>
        <p class="dlp-dek">If word of a big Pentagon contract or arms sale got out early, people in the know could buy first, and the stock would climb <em>before</em> the announcement. I tested ${m.n} large deals at 9 public defense companies against each company's own ordinary trading.</p>
      </div>
      <div class="dlp-verdict">
        <small>The answer</small>
        <b>No sign of leakage.</b>
        <span><strong>${m.k_up} of ${m.n}</strong> deals ran up like the top 5% of ordinary trading. Chance alone gives ${(m.n * 0.05).toFixed(0)}. No company stands out.</span>
      </div>
    </div>
    <div class="dlp-body">
      <div class="dlp-col">
        <div class="dlp-card">
          <h3>How it works <button class="dlp-link" data-go="main">Full method &#8594;</button></h3>
          <div class="dlp-steps">
            <div class="dlp-step"><i>1</i><div><b>Pick random dates</b><span>${D.random_dates.toLocaleString()} ordinary days from the same 9 companies, every year 2010&ndash;2026. No deal news, no earnings nearby.</span></div></div>
            <div class="dlp-step"><i>2</i><div><b>Trace 15 trading days</b><span>How much the stock beat what the market and rival primes predicted, over the 15 days before each date and each deal.</span></div></div>
            <div class="dlp-step"><i>3</i><div><b>Rank every deal</b><span>Where each deal falls among its own company's random dates. Ordinary deals spread evenly; leaked deals pile up at the top.</span></div></div>
          </div>
          <p class="dlp-mini" style="margin-top:0.45em">No cut-off for &ldquo;suspicious&rdquo; is picked in advance: &ldquo;extreme&rdquo; just means the top 5% of what that stock normally does.</p>
        </div>
        <div class="dlp-card dlp-grow">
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
      <div class="dlp-card dlp-chart">
        <div class="dlp-chart-title">Every deal, ranked against its own company's ordinary days</div>
        <div class="dlp-chart-sub">Each dot is one deal. Hover for the deal; filter to re-run the count. A leak would stack dots in the <b style="color:#eb6834">orange</b> zone. Dashed line = what chance gives per bar; grey band = its 90% range.</div>
        <div class="dlp-chips">${FILTERS.map(f => `<button class="dlp-chip" data-f="${f[0]}">${f[1]}</button>`).join("")}</div>
        <div class="dlp-svgwrap"><svg role="img" aria-label="Dot histogram of every deal's percentile rank"></svg></div>
        <div class="dlp-read"></div>
        <div class="dlp-verdict-line"></div>
      </div>
      <div class="dlp-col">
        <div class="dlp-card">
          <h3>By company <button class="dlp-link" data-go="main">Detail &#8594;</button></h3>
          <div class="dlp-firms">${firmStrip()}</div>
          <p class="dlp-mini"><b style="color:#1b1e24">${firmsAbove} of 9</b> firms above chance (dot past the grey range); adjusted p = ${m.firm_adj.toFixed(2)}. Click a firm to filter the chart.</p>
        </div>
        <div class="dlp-card">
          <h3>Could it catch a leak? <button class="dlp-link" data-go="main">Method check &#8594;</button></h3>
          <div class="dlp-checks">
            <div class="dlp-check"><b>${D.earnings}%</b><span>of ${D.n_earn} earnings days land in the top 5% (vs. 5%): it sees real news</span></div>
            <div class="dlp-check"><b>${Math.round(P.share10_5 * 100)}%</b><span>caught when 10% of deals get a planted +5% run-up</span></div>
            <div class="dlp-check"><b>${Math.round(P.all05 * 100)}%</b><span>caught when every deal gets +0.5%</span></div>
            <div class="dlp-check"><b>${Math.round(P.firm4 * 100)}%</b><span>caught when one company's deals get +4%</span></div>
          </div>
        </div>
        <div class="dlp-card dlp-grow">
          <h3>Does it hold up? <button class="dlp-link" data-go="sens">Stress test &#8594;</button></h3>
          <p><span class="dlp-big">${D.sens.flagged} of ${D.sens.runs}</span> one-change re-runs find a run-up (window, model, matching, COVID crash, deal type, volume).</p>
          <p class="dlp-mini">Volume: ${D.volume.k} deals in the top 5% (chance 16). One surprise: deals sit slightly <em>below</em> normal (average rank ${m.mean_rank}), mostly mid-size firms. That's the wrong direction for a leak; the cause is still open.</p>
        </div>
      </div>
    </div>
    <div class="dlp-foot">
      <div class="dlp-bottom"><b>Bottom line:</b> <span>public price data shows no trading ahead of large defense deals. It can't rule out one or two leaked deals, or trading in options.</span></div>
      <div class="dlp-nav">
        <button data-go="question">Question</button><button data-go="deals">Data</button><button data-go="research">Research</button>
        <button data-go="models">Models</button><button data-go="main">Main test</button><button data-go="support">Supporting tests</button>
        <button data-go="sens">Stress test</button><button class="full" data-go="top">Full study &#8595;</button>
      </div>
    </div>`;
  }

  function mount() {
    D = window.DL_POSTER_DATA;
    const det = document.getElementById("project-detail");
    const content = document.getElementById("detail-content");
    if (!D || !det || !content) return;
    state = { filter: "all", firm: null };
    root = document.createElement("div");
    root.id = "dlp-poster";
    root.className = "dlp";
    root.innerHTML = build();
    content.prepend(root);
    if (!tip) { tip = document.createElement("div"); tip.className = "dlp-tip"; document.body.appendChild(tip); }
    if (!document.getElementById("dlp-back")) {
      const b = document.createElement("button");
      b.id = "dlp-back";
      b.innerHTML = "&#9638; Back to poster";
      b.addEventListener("click", showPoster);
      // lives on <body>: #project-detail is transformed, which would make position:fixed scroll with the page
      document.body.appendChild(b);
      const sync = () => {
        const on = det.classList.contains("open") && det.classList.contains("dlp-has") && !det.classList.contains("dlp-mode");
        b.style.display = on ? "flex" : "none";
      };
      new MutationObserver(sync).observe(det, { attributes: true, attributeFilter: ["class"] });
      sync();
    }
    det.classList.add("dlp-has", "dlp-mode");
    root.addEventListener("click", e => {
      const g = e.target.closest("[data-go]");
      if (g) { go(g.dataset.go); return; }
      const c = e.target.closest(".dlp-chip");
      if (c) { state.filter = c.dataset.f; if (c.dataset.f === "all") state.firm = null; draw(); return; }
      const f = e.target.closest(".dlp-firm");
      if (f) { state.firm = state.firm === f.dataset.t ? null : f.dataset.t; state.filter = "all"; draw(); }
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
