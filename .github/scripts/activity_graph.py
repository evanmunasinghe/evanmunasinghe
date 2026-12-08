"""Render a line graph of the last 31 days of GitHub contributions to an SVG.

Usage: GITHUB_TOKEN=... python activity_graph.py <user> <out.svg>
       python activity_graph.py --demo <out.svg>   (fake data, no network)
"""
import json, os, sys, urllib.request
from datetime import date, timedelta

DAYS = 31
W, H, PAD_L, PAD_R, PAD_T, PAD_B = 1000, 320, 50, 25, 50, 45
BG, GRID, TEXT, RED, GOLD = "#0d1117", "#30363d", "#c9d1d9", "#b91c1c", "#d4af37"


def fetch(user, token):
    to = date.today()
    frm = to - timedelta(days=DAYS - 1)
    q = """query($u:String!,$f:DateTime!,$t:DateTime!){user(login:$u){
      contributionsCollection(from:$f,to:$t){contributionCalendar{
      weeks{contributionDays{date contributionCount}}}}}}"""
    body = json.dumps({"query": q, "variables": {
        "u": user, "f": f"{frm}T00:00:00Z", "t": f"{to}T23:59:59Z"}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", body, {
        "Authorization": f"bearer {token}", "Content-Type": "application/json"})
    data = json.load(urllib.request.urlopen(req))
    if "errors" in data:
        sys.exit(f"GraphQL error: {data['errors']}")
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = [(d["date"], d["contributionCount"]) for w in weeks for d in w["contributionDays"]]
    return days[-DAYS:]


def render(user, days):
    counts = [c for _, c in days]
    top = max(max(counts), 4)
    step = -(-top // 4)  # ceil: 4 gridlines with whole-number labels
    top = step * 4
    pw, ph = W - PAD_L - PAD_R, H - PAD_T - PAD_B
    x = lambda i: PAD_L + pw * i / (len(days) - 1)
    y = lambda c: PAD_T + ph * (1 - c / top)
    pts = [(x(i), y(c)) for i, c in enumerate(counts)]
    line = " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
    area = f"{PAD_L},{PAD_T + ph} {line} {PAD_L + pw},{PAD_T + ph}"

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Segoe UI,Ubuntu,sans-serif">',
           '<defs><linearGradient id="a" x1="0" y1="0" x2="0" y2="1">'
           f'<stop offset="0" stop-color="{RED}" stop-opacity=".55"/>'
           f'<stop offset="1" stop-color="{RED}" stop-opacity="0"/></linearGradient></defs>',
           f'<rect width="{W}" height="{H}" rx="10" fill="{BG}"/>',
           f'<text x="{W / 2}" y="30" fill="{GOLD}" font-size="18" font-weight="600" text-anchor="middle">{user}\'s Contribution Graph</text>']
    for k in range(5):
        v = step * k
        gy = y(v)
        out.append(f'<line x1="{PAD_L}" y1="{gy:.1f}" x2="{PAD_L + pw}" y2="{gy:.1f}" stroke="{GRID}" stroke-dasharray="3 4"/>')
        out.append(f'<text x="{PAD_L - 10}" y="{gy + 4:.1f}" fill="{TEXT}" font-size="11" text-anchor="end">{v}</text>')
    for i, (d, _) in enumerate(days):
        out.append(f'<text x="{x(i):.1f}" y="{H - PAD_B + 20}" fill="{TEXT}" font-size="11" text-anchor="middle">{int(d[8:])}</text>')
    out.append(f'<text x="{W / 2}" y="{H - 6}" fill="{TEXT}" font-size="12" text-anchor="middle">Days</text>')
    out.append(f'<polygon points="{area}" fill="url(#a)"/>')
    out.append(f'<polyline points="{line}" fill="none" stroke="{RED}" stroke-width="2.5" stroke-linejoin="round"/>')
    for px, py in pts:
        out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.5" fill="{GOLD}"/>')
    out.append("</svg>")
    return "\n".join(out)


if __name__ == "__main__":
    user, path = sys.argv[1], sys.argv[2]
    if user == "--demo":
        start = date.today() - timedelta(days=DAYS - 1)
        days = [(str(start + timedelta(i)), (i * 7) % 11) for i in range(DAYS)]
        user = "demo"
    else:
        days = fetch(user, os.environ["GITHUB_TOKEN"])
    assert len(days) == DAYS, f"expected {DAYS} days, got {len(days)}"
    svg = render(user, days)
    assert svg.count("<circle") == DAYS
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    open(path, "w").write(svg)
