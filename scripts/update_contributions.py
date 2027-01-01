import re
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

USERNAME = "yogeshbamane16"
URL = f"https://github.com/users/{USERNAME}/contributions"
OUT = Path(__file__).resolve().parent.parent / "contribution-graph.svg"


def fetch_contributions(username: str):
    req = urllib.request.Request(
        f"https://github.com/users/{username}/contributions",
        headers={"User-Agent": "Mozilla/5.0"},
    )
    html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore")

    # Map cell id -> ISO date
    id_to_date = {}
    for m in re.finditer(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*id="(contribution-day-component-\d+-\d+)"', html):
        id_to_date[m.group(2)] = m.group(1)
    if not id_to_date:
        for m in re.finditer(r'id="(contribution-day-component-\d+-\d+)"[^>]*data-date="(\d{4}-\d{2}-\d{2})"', html):
            id_to_date[m.group(1)] = m.group(2)

    # Map cell id -> contribution count from tooltip text
    date_counts = {}
    for m in re.finditer(r'<tool-tip[^>]*for="(contribution-day-component-\d+-\d+)"[^>]*>([^<]+)</tool-tip>', html):
        cid, text = m.group(1), m.group(2).strip()
        if cid not in id_to_date:
            continue
        if text.lower().startswith("no contribution"):
            cnt = 0
        else:
            cm = re.match(r"([\d,]+)\s+contribution", text)
            cnt = int(cm.group(1).replace(",", "")) if cm else 0
        date_counts[id_to_date[cid]] = cnt

    if not date_counts:
        raise RuntimeError("Could not parse contribution days from GitHub HTML")

    days = [{"date": d, "count": date_counts[d]} for d in sorted(date_counts.keys())]

    header_m = re.search(r"([\d,]+)\s+contributions?\s+in the last year", html)
    total = int(header_m.group(1).replace(",", "")) if header_m else sum(d["count"] for d in days)
    return total, days


def render_svg(username: str, total: int, days: list):
    active_days = sum(1 for d in days if d["count"] > 0)
    weeks = [sum(d["count"] for d in days[i : i + 7]) for i in range(0, len(days), 7)]
    best_week = max(weeks) if weeks else 0
    n_weeks = len(weeks)

    W, H = 860, 210
    BG = "#0d1117"
    gx0, gx1 = 56, 804
    gy_top, gy_bot = 132, 192
    gw = gx1 - gx0
    gh = gy_bot - gy_top

    max_v = max(best_week, 1)
    pts = [
        (gx0 + (gw * i / max(n_weeks - 1, 1)), gy_bot - (v / max_v) * gh)
        for i, v in enumerate(weeks)
    ]

    line_d = "M " + " L ".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    area_d = f"{line_d} L {gx1:.1f} {gy_bot:.1f} L {gx0:.1f} {gy_bot:.1f} Z"
    last_x, last_y = pts[-1]

    svg = f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{total:,} contributions in the last year">
  <title>{username} contributions in the last year</title>
  <defs>
    <linearGradient id="areaGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#8b949e" stop-opacity="0.34" />
      <stop offset="100%" stop-color="#8b949e" stop-opacity="0.06" />
    </linearGradient>
    <radialGradient id="dotGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.72" />
      <stop offset="100%" stop-color="#ffffff" stop-opacity="0" />
    </radialGradient>
  </defs>

  <rect width="{W}" height="{H}" rx="8" fill="{BG}" />

  <!-- Left: Total contributions -->
  <text x="56" y="76" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="60" font-weight="700" fill="#e6edf3">{total:,}</text>
  <text x="56" y="108" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="16" fill="#8b949e">contributions in the last year</text>

  <!-- Right: Active days & Best week -->
  <text x="804" y="48" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="24" font-weight="700" fill="#e6edf3">{active_days:,}</text>
  <text x="804" y="68" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="14" fill="#8b949e">active days</text>

  <text x="804" y="96" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="24" font-weight="700" fill="#e6edf3">{best_week:,}</text>
  <text x="804" y="116" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="14" fill="#8b949e">best week</text>

  <!-- Weekly sparkline area chart -->
  <path d="{area_d}" fill="url(#areaGrad)" />
  <path d="{line_d}" fill="none" stroke="#c9d1d9" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" />

  <!-- Glowing live endpoint dot -->
  <circle cx="{last_x:.1f}" cy="{last_y:.1f}" r="9" fill="url(#dotGlow)" />
  <circle cx="{last_x:.1f}" cy="{last_y:.1f}" r="3.8" fill="#ffffff" />
</svg>
'''
    ET.fromstring(svg)
    return svg, active_days, best_week, n_weeks


def main():
    total, days = fetch_contributions(USERNAME)
    svg, active_days, best_week, n_weeks = render_svg(USERNAME, total, days)
    OUT.write_text(svg, encoding="utf-8")
    print(f"Updated {OUT}: total={total:,}, active_days={active_days}, best_week={best_week}, weeks={n_weeks}")


if __name__ == "__main__":
    main()
