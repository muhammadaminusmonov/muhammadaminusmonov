#!/usr/bin/env python3
"""Draw a 31-day contribution line chart as SVG (replaces github-readme-activity-graph).

Usage: GITHUB_TOKEN=... activity_graph.py <username> <output.svg>
"""
import datetime as dt
import json
import os
import sys
import urllib.request

DAYS = 31
W, H = 1200, 360
PAD_L, PAD_R, PAD_T, PAD_B = 60, 30, 60, 50
BG, TEXT, GRID = "#0d1117", "#38bdf8", "#1f2937"
LINE, POINT, AREA = "#00e5a0", "#a78bfa", "#00e5a0"

QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar { weeks { contributionDays { date contributionCount } } }
    }
  }
}"""


def fetch(login, token):
    to = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    frm = to - dt.timedelta(days=DAYS)
    body = json.dumps({"query": QUERY, "variables": {
        "login": login, "from": frm.isoformat(), "to": to.isoformat()}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", data=body, headers={
        "Authorization": f"bearer {token}", "Content-Type": "application/json",
        "User-Agent": "activity-graph"})
    data = json.load(urllib.request.urlopen(req, timeout=30))
    if "errors" in data:
        sys.exit(f"GraphQL error: {data['errors']}")
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    days.sort(key=lambda d: d["date"])
    return days[-DAYS:]


def render(login, days):
    counts = [d["contributionCount"] for d in days]
    top = max(max(counts), 4)
    step = max(1, -(-top // 4))          # ceil(top/4): 4 grid bands
    top = step * 4
    cw, ch = W - PAD_L - PAD_R, H - PAD_T - PAD_B
    n = len(days)
    xs = [PAD_L + cw * i / (n - 1) for i in range(n)]
    ys = [PAD_T + ch * (1 - c / top) for c in counts]
    base = PAD_T + ch

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
           f'font-family="Segoe UI, Ubuntu, sans-serif">',
           f'<rect width="{W}" height="{H}" rx="6" fill="{BG}"/>',
           f'<text x="{W/2}" y="34" text-anchor="middle" font-size="20" font-weight="600" fill="{TEXT}">'
           f'{login}\'s Contribution Graph</text>']
    for k in range(5):
        v = step * k
        y = PAD_T + ch * (1 - v / top)
        out.append(f'<line x1="{PAD_L}" y1="{y:.1f}" x2="{W-PAD_R}" y2="{y:.1f}" stroke="{GRID}" stroke-dasharray="4 4"/>')
        out.append(f'<text x="{PAD_L-12}" y="{y+4:.1f}" text-anchor="end" font-size="12" fill="{TEXT}">{v}</text>')
    for i, d in enumerate(days):
        out.append(f'<text x="{xs[i]:.1f}" y="{base+22}" text-anchor="middle" font-size="12" fill="{TEXT}">'
                   f'{int(d["date"][8:])}</text>')
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))
    out.append(f'<polygon points="{xs[0]:.1f},{base} {pts} {xs[-1]:.1f},{base}" fill="{AREA}" fill-opacity="0.15"/>')
    out.append(f'<polyline points="{pts}" fill="none" stroke="{LINE}" stroke-width="3" stroke-linejoin="round"/>')
    for (x, y), d, c in zip(zip(xs, ys), days, counts):
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{POINT}">'
                   f'<title>{d["date"]}: {c} contributions</title></circle>')
    out.append(f'<text x="{W/2}" y="{H-6}" text-anchor="middle" font-size="12" fill="{TEXT}">Last {n} days</text>')
    out.append("</svg>")
    return "\n".join(out)


if __name__ == "__main__":
    login, path = sys.argv[1], sys.argv[2]
    days = fetch(login, os.environ["GITHUB_TOKEN"])
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w") as f:
        f.write(render(login, days))
    print(f"wrote {path}: {sum(d['contributionCount'] for d in days)} contributions over {len(days)} days")
