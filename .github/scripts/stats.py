"""Draws stats.svg from the GitHub API. Standard library only, so the workflow needs no installs."""
import json, os, sys, urllib.request
from datetime import date, timedelta

USER = os.environ.get("STATS_USER", "Kailasss2k05")
QUERY = """query($u:String!){user(login:$u){
  contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}
  repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){nodes{languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}}}"""


# GitHub gives Python and TypeScript almost the same blue, so the card uses its own colours
COLORS = ["#3fe6ff", "#1f6dff", "#ffd166", "#ff7a59", "#5fe0a4", "#c9a2ff"]


def fetch():
    body = json.dumps({"query": QUERY, "variables": {"u": USER}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", body, {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]})
    data = json.load(urllib.request.urlopen(req, timeout=30))
    if data.get("errors"):
        sys.exit(str(data["errors"]))
    user = data["data"]["user"]
    cal = user["contributionsCollection"]["contributionCalendar"]
    days = {d["date"]: d["contributionCount"] for w in cal["weeks"] for d in w["contributionDays"]}
    langs = {}
    for repo in user["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    return cal["totalContributions"], days, langs


def longest_streak(days):
    best = run = 0
    prev = None
    for d in sorted(k for k, v in days.items() if v):
        day = date.fromisoformat(d)
        run = run + 1 if prev and day - prev == timedelta(1) else 1
        best, prev = max(best, run), day
    return best


def draw(total, days, langs):
    esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;")
    font = "font-family=\"'Segoe UI',Ubuntu,'Helvetica Neue',Arial,sans-serif\""
    figures = [(total, "contributions", "in the last year"), (sum(1 for v in days.values() if v), "active days", "in the last year"), (longest_streak(days), "days in a row", "longest streak")]
    ranked = sorted(langs.items(), key=lambda x: -x[1])[:6]
    top = [(n, s, COLORS[i]) for i, (n, s) in enumerate(ranked)]
    whole = sum(s for _, s, _ in top) or 1
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="820" height="250" viewBox="0 0 820 250" role="img" {font}>',
           f'<title>{total} contributions in the last year. Top languages: {esc(", ".join(n for n, _, _ in top))}</title>',
           '<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#14284d"/><stop offset=".6" stop-color="#0b1424"/></linearGradient><clipPath id="b"><rect x="32" y="158" width="756" height="14" rx="7"/></clipPath></defs>',
           '<rect x="1.5" y="1.5" width="817" height="247" rx="18" fill="url(#g)" stroke="#24406e" stroke-width="1.5"/>']
    for i, (n, a, b) in enumerate(figures):
        x = 32 + i * 262
        out.append(f'<text x="{x}" y="78" font-size="50" font-weight="800" fill="#ffffff">{n:,}</text><text x="{x}" y="105" font-size="17" font-weight="600" fill="#5fc6ff">{a}</text><text x="{x}" y="126" font-size="14" fill="#9fb4d6">{b}</text>')
    x = 32.0
    out.append('<g clip-path="url(#b)">')
    for n, s, c in top:
        w = 756 * s / whole
        out.append(f'<rect x="{x:.1f}" y="158" width="{w + .5:.1f}" height="14" fill="{c}"/>')
        x += w
    out.append("</g>")
    for i, (n, s, c) in enumerate(top):
        x, y = 32 + (i % 3) * 262, 200 + (i // 3) * 26
        out.append(f'<circle cx="{x + 6}" cy="{y - 5}" r="6" fill="{c}"/><text x="{x + 20}" y="{y}" font-size="15" fill="#dce9ff">{esc(n)} <tspan fill="#9fb4d6">{100 * s / whole:.1f}%</tspan></text>')
    return "".join(out) + "</svg>"


if __name__ == "__main__":
    path = sys.argv[1]
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(draw(*fetch()))
