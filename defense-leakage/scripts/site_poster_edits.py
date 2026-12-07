"""Hooks the one-screen poster (assets/defense-leakage/poster.*) into index.html.
Usage: python site_poster_edits.py <path to index.html>   (run on the working copy and on HEAD's copy)
Every replacement must match exactly once, or nothing is written."""
import sys

path = sys.argv[1]
s = open(path, encoding="utf8").read()
E = [
    ("</head>", """  <link rel="stylesheet" href="assets/defense-leakage/poster.css?v=20261207">
</head>"""),
    ("""<script src="assets/nyc-explorer/explorer.js?v=20261103"></script>""",
     """<script src="assets/nyc-explorer/explorer.js?v=20261103"></script>
<script src="assets/defense-leakage/poster_data.js?v=20261207"></script>
<script src="assets/defense-leakage/poster.js?v=20261207"></script>"""),
    ("""    id: 10,
    date: "Currently working on it",
    sortKey: 202611,""", """    id: 10,
    date: "Currently working on it",
    sortKey: 202611,
    poster: "dl",  // opens on the one-screen poster (assets/defense-leakage/poster.js)"""),
    ("""function renderProjectDetail(p) {
  const d = p.detail;""", """// id for each detail section, so a poster can link straight to it
window.dlSectionSlug = s => 'sec-' + String(s).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');

function renderProjectDetail(p) {
  const d = p.detail;"""),
    ("""    sectionsHTML += `<div class="detail-section">
      <div class="detail-section-label">${s.label}</div>""", """    sectionsHTML += `<div class="detail-section" id="${window.dlSectionSlug(s.label)}">
      <div class="detail-section-label">${s.label}</div>"""),
    ("""  document.getElementById('project-detail').classList.add('open');
  document.getElementById('main-site').classList.add('hidden');
  window.scrollTo(0, 0);
  lucide.createIcons();
}

// All full-page food overlays""", """  document.getElementById('project-detail').classList.add('open');
  document.getElementById('main-site').classList.add('hidden');
  window.scrollTo(0, 0);
  document.getElementById('project-detail').scrollTop = 0;
  if (window.DLPoster) { if (p.poster === 'dl') window.DLPoster.mount(); else window.DLPoster.unmount(); }
  lucide.createIcons();
}

// All full-page food overlays"""),
]
for old, new in E:
    c = s.count(old)
    if c != 1:
        raise SystemExit(f"match count {c} for: {old[:90]!r}")
    s = s.replace(old, new)
open(path, "w", encoding="utf8", newline="").write(s)
print("ok", len(E), "edits")
