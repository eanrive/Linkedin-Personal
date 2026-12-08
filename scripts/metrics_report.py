#!/usr/bin/env python3
"""Build a self-contained HTML performance report from metrics/posts.csv.

Usage: python3 scripts/metrics_report.py metrics/posts.csv metrics/report.html
Standard library only.
"""
import csv
import html
import sys
from collections import defaultdict
from datetime import datetime

NUM = ["impressions", "members_reached", "reactions", "comments", "reshares", "saves", "profile_views"]
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def to_int(v):
    try:
        return int(float(str(v).replace(",", "").strip()))
    except (ValueError, TypeError):
        return None


def load(path):
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            for k in NUM:
                r[k] = to_int(r.get(k))
            imp = r["impressions"]
            eng = sum((r[k] or 0) for k in ("reactions", "comments", "reshares"))
            r["engagements"] = eng
            r["eng_rate"] = (eng / imp * 100) if imp else None
            try:
                r["_date"] = datetime.fromisoformat(r["post_date"].strip()[:16])
            except (ValueError, AttributeError):
                r["_date"] = None
            rows.append(r)
    return rows


def group(rows, key):
    g = defaultdict(list)
    for r in rows:
        if r["impressions"] is not None:
            g[key(r) or "unknown"].append(r)
    out = []
    for k, rs in g.items():
        imps = [r["impressions"] for r in rs]
        rates = [r["eng_rate"] for r in rs if r["eng_rate"] is not None]
        out.append((k, len(rs), sum(imps) / len(imps), (sum(rates) / len(rates)) if rates else 0))
    return sorted(out, key=lambda x: -x[2])


def bar_svg(items, label, fmt="{:,.0f}", w=560):
    """items: list of (name, value). Horizontal bars, single hue."""
    if not items:
        return "<p class='muted'>No data yet.</p>"
    bh, gap, lw = 22, 8, 150
    h = len(items) * (bh + gap)
    mx = max(v for _, v in items) or 1
    parts = [f"<svg viewBox='0 0 {w} {h}' role='img' aria-label='{html.escape(label)}'>"]
    for i, (name, v) in enumerate(items):
        y = i * (bh + gap)
        bw = max(2, (w - lw - 80) * v / mx)
        parts.append(f"<text x='{lw-8}' y='{y+15}' text-anchor='end' class='lbl'>{html.escape(str(name))[:22]}</text>")
        parts.append(f"<rect x='{lw}' y='{y}' width='{bw:.1f}' height='{bh}' rx='3' class='bar'/>")
        parts.append(f"<text x='{lw+bw+6:.1f}' y='{y+15}' class='val'>{fmt.format(v)}</text>")
    parts.append("</svg>")
    return "".join(parts)


def line_svg(rows, w=560, h=200):
    pts = [(r["_date"], r["impressions"]) for r in rows if r["_date"] and r["impressions"] is not None]
    pts.sort()
    if len(pts) < 2:
        return "<p class='muted'>Need at least 2 posts with impressions.</p>"
    pad = 40
    t0, t1 = pts[0][0].timestamp(), pts[-1][0].timestamp()
    mx = max(v for _, v in pts) or 1
    def xy(d, v):
        x = pad + (w - 2 * pad) * ((d.timestamp() - t0) / ((t1 - t0) or 1))
        y = h - pad + 10 - (h - pad - 10) * v / mx
        return x, y
    coords = [xy(d, v) for d, v in pts]
    path = " ".join(f"{'M' if i == 0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y) in enumerate(coords))
    dots = "".join(f"<circle cx='{x:.1f}' cy='{y:.1f}' r='3.5' class='dot'><title>{d:%Y-%m-%d}: {v:,}</title></circle>"
                   for (x, y), (d, v) in zip(coords, pts))
    return (f"<svg viewBox='0 0 {w} {h}' role='img' aria-label='Impressions over time'>"
            f"<line x1='{pad}' y1='{h-pad+10}' x2='{w-pad}' y2='{h-pad+10}' class='axis'/>"
            f"<text x='{pad}' y='{h-8}' class='lbl'>{pts[0][0]:%d %b}</text>"
            f"<text x='{w-pad}' y='{h-8}' text-anchor='end' class='lbl'>{pts[-1][0]:%d %b}</text>"
            f"<text x='{pad}' y='14' class='lbl'>max {mx:,}</text>"
            f"<path d='{path}' class='line'/>{dots}</svg>")


def main(src, dst):
    rows = load(src)
    measured = [r for r in rows if r["impressions"] is not None]
    tot_imp = sum(r["impressions"] for r in measured)
    tot_eng = sum(r["engagements"] for r in measured)
    rate = (tot_eng / tot_imp * 100) if tot_imp else 0
    tiles = [("Posts tracked", f"{len(rows)}"), ("Impressions", f"{tot_imp:,}"),
             ("Engagements", f"{tot_eng:,}"), ("Avg engagement rate", f"{rate:.1f}%")]

    top = sorted(measured, key=lambda r: -r["impressions"])[:10]
    by_pillar = group(rows, lambda r: r.get("pillar"))
    by_lang = group(rows, lambda r: r.get("language"))
    by_day = group(rows, lambda r: WEEKDAYS[r["_date"].weekday()] if r["_date"] else None)
    by_hour = group(rows, lambda r: f"{r['_date']:%H}:00" if r["_date"] and len(r["post_date"].strip()) > 10 else None)

    def table(rs):
        head = "<tr><th>Date</th><th>Post</th><th>Pillar</th><th>Lang</th><th>Impr.</th><th>Eng.</th><th>Rate</th></tr>"
        body = "".join(
            f"<tr><td>{html.escape(r['post_date'][:10])}</td><td>{html.escape(r.get('draft_file') or r.get('post_urn') or '')}</td>"
            f"<td>{html.escape(r.get('pillar') or '')}</td><td>{html.escape(r.get('language') or '')}</td>"
            f"<td class='n'>{r['impressions']:,}</td><td class='n'>{r['engagements']:,}</td>"
            f"<td class='n'>{(r['eng_rate'] or 0):.1f}%</td></tr>" for r in rs)
        return f"<table>{head}{body}</table>" if rs else "<p class='muted'>No measured posts yet.</p>"

    css = """
:root{--bg:#fff;--fg:#1f2328;--muted:#6b7280;--line:#e5e7eb;--accent:#0a66c2}
@media (prefers-color-scheme:dark){:root{--bg:#0f1115;--fg:#e6e8eb;--muted:#9aa3ad;--line:#2a2f37;--accent:#5aa9ff}}
body{font:15px/1.5 system-ui,-apple-system,Segoe UI,sans-serif;background:var(--bg);color:var(--fg);max-width:980px;margin:32px auto;padding:0 20px}
h1{font-size:22px;margin:0 0 4px}h2{font-size:16px;margin:28px 0 10px}.muted{color:var(--muted)}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin-top:18px}
.tile{border:1px solid var(--line);border-radius:10px;padding:14px}.tile b{display:block;font-size:24px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:20px}
svg{width:100%;height:auto}.bar{fill:var(--accent)}.line{fill:none;stroke:var(--accent);stroke-width:2}
.dot{fill:var(--accent)}.axis{stroke:var(--line)}.lbl,.val{font-size:12px;fill:var(--muted)}
table{width:100%;border-collapse:collapse;font-size:14px}th,td{text-align:left;padding:6px 8px;border-bottom:1px solid var(--line)}
th{color:var(--muted);font-weight:600}.n{text-align:right;font-variant-numeric:tabular-nums}
"""
    out = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>LinkedIn performance</title><style>{css}</style></head><body>
<h1>LinkedIn performance</h1><div class="muted">Generated {datetime.now():%Y-%m-%d %H:%M} from {html.escape(src)}</div>
<div class="tiles">{''.join(f"<div class='tile'><span class='muted'>{k}</span><b>{v}</b></div>" for k, v in tiles)}</div>
<h2>Impressions over time</h2>{line_svg(rows)}
<div class="grid">
<div><h2>Avg impressions by pillar</h2>{bar_svg([(k, a) for k, n, a, e in by_pillar], 'By pillar')}</div>
<div><h2>Avg engagement rate by pillar</h2>{bar_svg([(k, e) for k, n, a, e in by_pillar], 'Rate by pillar', '{:.1f}%')}</div>
<div><h2>Avg impressions by language</h2>{bar_svg([(k, a) for k, n, a, e in by_lang], 'By language')}</div>
<div><h2>Avg impressions by weekday</h2>{bar_svg([(k, a) for k, n, a, e in by_day], 'By weekday')}</div>
<div><h2>Avg impressions by posting hour</h2>{bar_svg([(k, a) for k, n, a, e in by_hour], 'By hour')}</div>
</div>
<h2>Top posts</h2>{table(top)}
</body></html>"""
    with open(dst, "w", encoding="utf-8") as f:
        f.write(out)
    print(f"Report written to {dst} ({len(rows)} posts, {len(measured)} with metrics)")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
