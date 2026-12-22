# -*- coding: utf-8 -*-
"""Builds assets/bounty-board.svg from the public GitHub data of one user: the contributions of the last
twelve months, the current and the longest streak, the best day, the active days, and 52 weekly bars.

Runs every day in .github/workflows/bounty-board.yml with the GITHUB_TOKEN of the workflow.
Locally: GITHUB_TOKEN=<token> python tools/bounty_board.py
When the API cannot be read, the previous picture stays as it is and the script exits 0.
"""
import base64
import datetime as dt
import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, "tools", "fonts")
OUT = os.path.join(ROOT, "assets", "bounty-board.svg")
USER = os.environ.get("BOARD_USER", "NassBarbossa")
MINT, INK, SOFT, DIM, LINE, CARD = "#43E6B5", "#E6EDF3", "#9DA7B3", "#6E7681", "#30363D", "#161B22"

QUERY = """query($login:String!){ user(login:$login){ createdAt
  repositories(privacy:PUBLIC, ownerAffiliations:OWNER, isFork:false){ totalCount }
  contributionsCollection{ contributionCalendar{ totalContributions
    weeks{ contributionDays{ date contributionCount } } } } } }"""


def fetch():
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise RuntimeError("no GITHUB_TOKEN")
    body = json.dumps({"query": QUERY, "variables": {"login": USER}}).encode("utf-8")
    req = urllib.request.Request("https://api.github.com/graphql", data=body, headers={
        "Authorization": "bearer " + token, "Content-Type": "application/json", "User-Agent": "bounty-board"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read().decode("utf-8"))
    if data.get("errors") or not data.get("data", {}).get("user"):
        raise RuntimeError(str(data.get("errors"))[:200])
    return data["data"]["user"]


def numbers(user, today):
    cal = user["contributionsCollection"]["contributionCalendar"]
    days = [(dt.date.fromisoformat(d["date"]), d["contributionCount"])
            for w in cal["weeks"] for d in w["contributionDays"]]
    days = [x for x in days if x[0] <= today]
    longest = run = 0
    for _, n in days:
        run = run + 1 if n > 0 else 0
        longest = max(longest, run)
    current = 0
    tail = list(reversed(days))
    if tail and tail[0][1] == 0:            # today may still be empty: the streak counts up to yesterday
        tail = tail[1:]
    for _, n in tail:
        if n == 0:
            break
        current += 1
    best = max(days, key=lambda x: x[1]) if days else (today, 0)
    weeks = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in cal["weeks"]][-52:]
    return {
        "total": cal["totalContributions"], "current": current, "longest": longest,
        "best": best[1], "best_day": best[0], "active": sum(1 for _, n in days if n > 0), "span": len(days),
        "repos": user["repositories"]["totalCount"], "weeks": weeks,
    }


def font(name):
    with open(os.path.join(FONTS, name), "rb") as f:
        return "data:font/woff2;base64," + base64.b64encode(f.read()).decode("ascii")


def fmt(n):
    return "{:,}".format(n)


def svg(n, today):
    W, H = 1280, 362
    tiles = [
        ("CONTRIBUTIONS", fmt(n["total"]), "last 12 months"),
        ("CURRENT STREAK", fmt(n["current"]), "days in a row"),
        ("LONGEST STREAK", fmt(n["longest"]), "days in a row"),
        ("BEST DAY", fmt(n["best"]), n["best_day"].strftime("%d %b %Y")),
        ("ACTIVE DAYS", fmt(n["active"]), "of the last %d" % n["span"]),
        ("PUBLIC REPOS", fmt(n["repos"]), "more in private"),
    ]
    x0, y0, gap = 40, 92, 14
    tw = (W - 2 * x0 - gap * (len(tiles) - 1)) / len(tiles)
    parts = []
    for i, (label, value, note) in enumerate(tiles):
        x = x0 + i * (tw + gap)
        delay = 0.15 + i * 0.12
        parts.append(
            '<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="%.2fs" dur=".5s" fill="freeze"/>'
            '<rect x="%.1f" y="%d" width="%.1f" height="120" rx="12" fill="%s" stroke="%s"/>'
            '<text x="%.1f" y="%d" class="lab">%s</text>'
            '<text x="%.1f" y="%d" class="num">%s</text>'
            '<text x="%.1f" y="%d" class="note">%s</text></g>'
            % (delay, x, y0, tw, CARD, LINE, x + 18, y0 + 30, label, x + 18, y0 + 82, value, x + 18, y0 + 104, note))
    # 52 weekly bars
    weeks = n["weeks"] or [0]
    top = max(weeks) or 1
    bx, by, bw, bh = x0, 336, W - 2 * x0, 72
    step = bw / len(weeks)
    bars = []
    for i, v in enumerate(weeks):
        h = max(2.0, bh * v / top)
        bars.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="2" fill="%s" opacity="%.2f">'
                    '<animate attributeName="height" from="0" to="%.1f" begin="%.2fs" dur=".6s" fill="freeze"/>'
                    '<animate attributeName="y" from="%.1f" to="%.1f" begin="%.2fs" dur=".6s" fill="freeze"/></rect>'
                    % (bx + i * step + 1.5, by - h, step - 3, h, MINT, 0.35 + 0.65 * v / top,
                       h, 0.8 + i * 0.012, by, by - h, 0.8 + i * 0.012))
    return """<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" role="img" aria-labelledby="t">
<title id="t">Bounty board of %s, %s: %s contributions in the last 12 months, current streak %s days, longest streak %s days, best day %s contributions, %s active days, %s public repositories.</title>
<defs><style>
@font-face{font-family:"AF";src:url(%s) format("woff2");font-weight:100 900;font-stretch:62%% 125%%}
@font-face{font-family:"SM";src:url(%s) format("woff2");font-weight:500}
.h{font-family:"AF",Impact,sans-serif;font-weight:900;font-stretch:72%%;font-size:46px;fill:%s}
.h tspan{fill:%s}
.sub{font-family:"SM",ui-monospace,monospace;font-size:13px;fill:%s;letter-spacing:.06em}
.lab{font-family:"SM",ui-monospace,monospace;font-size:12px;fill:%s;letter-spacing:.14em}
.num{font-family:"AF",Impact,sans-serif;font-weight:900;font-stretch:74%%;font-size:50px;fill:%s}
.note{font-family:"SM",ui-monospace,monospace;font-size:12px;fill:%s}
</style></defs>
<rect width="%d" height="%d" rx="18" fill="#0D1117"/>
<text x="%d" y="62" class="h">BOUNTY <tspan>BOARD</tspan></text>
<text x="%d" y="62" class="sub" text-anchor="end">LIVE FROM GITHUB \u00b7 UPDATED %s</text>
%s
<text x="%d" y="250" class="lab">52 WEEKS OF CONTRIBUTIONS</text>
%s
</svg>
""" % (W, H + 0, W, H, USER, today.isoformat(), fmt(n["total"]), n["current"], n["longest"], n["best"], n["active"], n["repos"],
       font("af.woff2"), font("sm.woff2"), INK, MINT, DIM, MINT, INK, DIM, W, H, x0, W - x0, today.isoformat(),
       "\n".join(parts), x0, "\n".join(bars))


def main():
    today = dt.datetime.now(dt.timezone.utc).date()
    try:
        user = fetch()
    except Exception as e:  # the previous picture stays
        print("bounty board: GitHub API not read (%s); the previous picture stays." % e)
        return 0
    n = numbers(user, today)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(svg(n, today))
    print("bounty board: %s contributions, streak %d, longest %d, best %d, active %d, repos %d"
          % (fmt(n["total"]), n["current"], n["longest"], n["best"], n["active"], n["repos"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
