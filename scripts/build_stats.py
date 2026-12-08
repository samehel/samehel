"""Build the animated stats cards for the profile README from live GitHub data.

Usage:  GH_TOKEN=... python scripts/build_stats.py <out_dir>

Writes stats-overview-*.svg, stats-activity-*.svg and stats-languages-*.svg in
dark and light variants. Standard library only, so the workflow needs no installs.

Method notes (also printed in the README):
- Activity numbers come from the contribution calendar. It is the only source that
  counts private contributions, which are most of this account's activity. The
  commit / PR / issue breakdown leaves those out, so it is not shown.
- Languages cover owned, non-fork repos visible to the token. Each language scores
  sqrt(bytes) * sqrt(repos using it), so one huge repo cannot drown out the rest.
  Build-tooling languages are excluded.
"""
import datetime as dt
import json
import math
import os
import statistics
import sys
import time
import urllib.request
from pathlib import Path

from theme import MONO, SANS, THEMES, REDUCED

LOGIN = os.environ.get("GH_LOGIN", "samehel")
API = "https://api.github.com/graphql"
EXCLUDED_LANGS = {"Makefile", "CMake", "Dockerfile", "Batchfile", "Procfile", "Nix", "Meson"}
TOP_LANGS = 6
WEEKS = 52


# --------------------------------------------------------------------------- data
def gql(query, **variables):
    body = json.dumps({"query": query, "variables": variables}).encode()
    req = urllib.request.Request(API, data=body, headers={
        "Authorization": f"bearer {os.environ['GH_TOKEN']}",
        "Content-Type": "application/json",
        "User-Agent": "profile-stats-builder",
    })
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.load(r)
            if "errors" in data:
                raise RuntimeError(data["errors"])
            return data["data"]
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt * 3)


def fetch():
    user = gql("""query($login:String!){user(login:$login){
        createdAt contributionsCollection{contributionYears}}}""", login=LOGIN)["user"]

    days = {}
    for year in user["contributionsCollection"]["contributionYears"]:
        cal = gql("""query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){
            contributionsCollection(from:$from,to:$to){contributionCalendar{
            weeks{contributionDays{date contributionCount}}}}}}""",
                  login=LOGIN, **{"from": f"{year}-01-01T00:00:00Z", "to": f"{year}-12-31T23:59:59Z"})
        for w in cal["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]:
            for d in w["contributionDays"]:
                days[dt.date.fromisoformat(d["date"])] = d["contributionCount"]

    repos, cursor = [], None
    while True:
        page = gql("""query($login:String!,$cursor:String){user(login:$login){
            repositories(ownerAffiliations:OWNER,isFork:false,first:100,after:$cursor){
            pageInfo{hasNextPage endCursor}
            nodes{languages(first:25){edges{size node{name color}}}}}}}""",
                   login=LOGIN, cursor=cursor)["user"]["repositories"]
        repos += page["nodes"]
        if not page["pageInfo"]["hasNextPage"]:
            break
        cursor = page["pageInfo"]["endCursor"]
    return dt.datetime.fromisoformat(user["createdAt"].replace("Z", "+00:00")), days, repos


def analyse(created, days, repos):
    # The current year's calendar runs to Dec 31, so drop future (always zero) days.
    today = min(max(days), dt.datetime.now(dt.timezone.utc).date())
    days = {d: v for d, v in days.items() if d <= today}
    s = {"today": today, "since": created.strftime("%b %Y")}
    s["all_time"] = sum(days.values())

    def window(end, n):
        return [days.get(end - dt.timedelta(i), 0) for i in range(n)]

    last = window(today, 365)
    prev = window(today - dt.timedelta(365), 365)
    s["last365"], s["prev365"] = sum(last), sum(prev)
    s["yoy"] = (s["last365"] - s["prev365"]) / s["prev365"] if s["prev365"] else None
    s["active_days"] = sum(1 for v in last if v)
    s["best_day"] = max(last)

    # streaks (a zero today does not break the current streak yet)
    d = today if days.get(today) else today - dt.timedelta(1)
    cur = 0
    while days.get(d, 0) > 0:
        cur += 1
        d -= dt.timedelta(1)
    s["current_streak"] = cur
    longest = run = 0
    for day in sorted(days):
        run = run + 1 if days[day] else 0
        longest = max(longest, run)
    s["longest_streak"] = longest

    # weekly buckets ending today, oldest first
    weeks = []
    for i in range(WEEKS - 1, -1, -1):
        end = today - dt.timedelta(7 * i)
        weeks.append((end - dt.timedelta(6), sum(window(end, 7))))
    s["weeks"] = weeks
    totals = [v for _, v in weeks]
    s["week_mean"] = statistics.mean(totals)
    s["week_median"] = statistics.median(totals)
    s["active_weeks"] = sum(1 for v in totals if v)
    q_now, q_prev = sum(totals[-13:]), sum(totals[-26:-13])
    s["qoq"] = (q_now - q_prev) / q_prev if q_prev else None
    s["ma4"] = [statistics.mean(totals[max(0, i - 3):i + 1]) for i in range(len(totals))]

    # weekday rhythm: mean per weekday over the last 52 weeks (Mon..Sun)
    by_wd = [[] for _ in range(7)]
    for i in range(WEEKS * 7):
        day = today - dt.timedelta(i)
        by_wd[day.weekday()].append(days.get(day, 0))
    s["weekday"] = [statistics.mean(v) if v else 0 for v in by_wd]

    # yearly totals
    years = {}
    for day, v in days.items():
        years[day.year] = years.get(day.year, 0) + v
    s["years"] = sorted(years.items())

    # languages: sqrt(bytes) * sqrt(repo count)
    agg = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            name = e["node"]["name"]
            if name in EXCLUDED_LANGS:
                continue
            a = agg.setdefault(name, {"bytes": 0, "repos": 0, "color": e["node"]["color"] or "#8B949E"})
            a["bytes"] += e["size"]
            a["repos"] += 1
    scored = sorted(((math.sqrt(a["bytes"]) * math.sqrt(a["repos"]), n, a["color"]) for n, a in agg.items()),
                    reverse=True)
    total = sum(sc for sc, _, _ in scored) or 1
    top = [(n, c, sc / total) for sc, n, c in scored[:TOP_LANGS]]
    rest = sum(sc for sc, _, _ in scored[TOP_LANGS:]) / total
    if rest > 0:
        top.append(("Other", None, rest))
    s["langs"] = top
    s["repo_count"] = sum(1 for r in repos if r["languages"]["edges"])
    return s


# ------------------------------------------------------------------- svg helpers
def esc(t):
    return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Ids:
    def __init__(self, prefix):
        self.prefix, self.n = prefix, 0

    def __call__(self):
        self.n += 1
        return f"{self.prefix}{self.n}"


def roll(ids, x, y, text, size, fill, anchor="start", delay=0.0, weight=700):
    """Odometer-style number: every digit rolls up from 0 to its value."""
    cw = size * 0.62
    lh = size * 1.2
    width = len(text) * cw
    x0 = x - width if anchor == "end" else x - width / 2 if anchor == "middle" else x
    cid = ids()
    out = [f'<clipPath id="{cid}"><rect x="{x0 - 3:.1f}" y="{y - size * 0.92:.1f}" '
           f'width="{width + 6:.1f}" height="{size * 1.16:.1f}"/></clipPath>',
           f'<g clip-path="url(#{cid})" style="font:{weight} {size}px {MONO};fill:{fill}">']
    n = len(text)
    for i, ch in enumerate(text):
        cx = x0 + i * cw + cw / 2
        if ch.isdigit():
            d = int(ch)
            strip = "".join(f'<text x="{cx:.1f}" y="{y + k * lh:.1f}" text-anchor="middle">{k}</text>'
                            for k in range(10))
            out.append(f'<g class="roll" style="transform:translateY(-{d * lh:.1f}px);'
                       f'animation-delay:{delay + (n - i) * 0.07:.2f}s">{strip}</g>')
        else:
            out.append(f'<text x="{cx:.1f}" y="{y:.1f}" text-anchor="middle">{esc(ch)}</text>')
    out.append("</g>")
    return "".join(out)


def pct(v, signed=False):
    if v is None:
        return "n/a"
    p = round(v * 100)
    return f"{'+' if signed and p >= 0 else ''}{p}%"


def base_css(t):
    return f"""
.roll{{animation:roll 1.4s cubic-bezier(.16,1,.3,1) both}}
@keyframes roll{{from{{transform:translateY(0)}}}}
.grow{{transform-box:fill-box;transform-origin:50% 100%;animation:grow .7s cubic-bezier(.2,.8,.2,1) both}}
@keyframes grow{{from{{transform:scaleY(0)}}}}
.fade{{animation:fade .6s ease-out both}}
@keyframes fade{{from{{opacity:0}}}}
.draw{{stroke-dasharray:100;animation:draw 1.6s cubic-bezier(.45,0,.2,1) both}}
@keyframes draw{{from{{stroke-dashoffset:100}}}}
.h{{font:700 16px {MONO};fill:{t["muted"]};letter-spacing:1.5px}}
.lab{{font:600 15px {MONO};fill:{t["muted"]};letter-spacing:1px}}
.txt{{font:500 17px {SANS};fill:{t["fg"]}}}
.sm{{font:500 16px {SANS};fill:{t["muted"]}}}
{REDUCED}"""


def frame(t, w, h, title, desc, css, body, left, right):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="t d">
<title id="t">{esc(title)}</title>
<desc id="d">{esc(desc)}</desc>
<style>{base_css(t)}{css}</style>
<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="16" fill="{t["panel"]}" stroke="{t["border"]}" stroke-width="2"/>
<text x="48" y="50" class="h">{esc(left)}</text>
<text x="{w - 48}" y="50" text-anchor="end" class="h">{esc(right)}</text>
{body}
</svg>
'''


def nice_step(maxv, ticks=3):
    raw = max(maxv, 1) / ticks
    mag = 10 ** math.floor(math.log10(raw))
    for m in (1, 2, 2.5, 5, 10):
        if raw <= m * mag:
            return m * mag
    return 10 * mag


# ------------------------------------------------------------------------ cards
def overview(s, t):
    ids = Ids("o")
    W, H = 1200, 340
    b = []
    # hero number
    b.append('<text x="48" y="110" class="lab">ALL-TIME CONTRIBUTIONS</text>')
    b.append(roll(ids, 48, 196, f"{s['all_time']:,}", 80, t["fg"], delay=0.2, weight=800))
    b.append(f'<text x="48" y="236" class="sm">since {s["since"]} · public + private</text>')
    if s["yoy"] is not None:
        col = t["ok"] if s["yoy"] >= 0 else t["bad"]
        arrow = "▲" if s["yoy"] >= 0 else "▼"
        b.append(f'<g class="fade" style="animation-delay:1.4s"><rect x="48" y="258" width="300" height="40" rx="20" '
                 f'fill="{col}" fill-opacity=".12" stroke="{col}" stroke-opacity=".5"/>'
                 f'<text x="66" y="284" style="font:700 17px {MONO};fill:{col}">{arrow} {pct(s["yoy"], True)}'
                 f'</text><text x="{66 + (len(pct(s["yoy"], True)) + 2) * 10.6:.0f}" y="284" class="sm">vs prior 12 months</text></g>')

    # KPI grid 3 x 2
    kpis = [
        ("LAST 12 MONTHS", f"{s['last365']:,}", "contributions"),
        ("ACTIVE DAYS", f"{s['active_days']}", f"of 365 · {pct(s['active_days'] / 365)}"),
        ("BEST DAY", f"{s['best_day']}", "contributions"),
        ("CURRENT STREAK", f"{s['current_streak']}", "days"),
        ("LONGEST STREAK", f"{s['longest_streak']}", "days"),
        ("WEEKLY MEDIAN", f"{round(s['week_median'])}", f"mean {s['week_mean']:.1f}"),
    ]
    gx, gy, cw, rh = 420, 110, 160, 108
    for i, (lab, val, sub) in enumerate(kpis):
        x = gx + (i % 3) * cw
        y = gy + (i // 3) * rh
        b.append(f'<text x="{x}" y="{y}" class="lab">{lab}</text>')
        b.append(roll(ids, x, y + 44, val, 38, t["accent"], delay=0.4 + i * 0.12))
        b.append(f'<text x="{x}" y="{y + 70}" class="sm">{esc(sub)}</text>')

    # yearly bars
    yrs = s["years"][-6:]
    x0, x1, base, top = 920, 1152, 284, 112
    pitch = (x1 - x0) / len(yrs)
    bw = min(30, pitch * 0.62)
    mx = max(v for _, v in yrs) or 1
    for i, (yr, v) in enumerate(yrs):
        cx = x0 + pitch * (i + .5)
        h = max(3, (base - top - 26) * v / mx)
        last = i == len(yrs) - 1
        col = t["accent_hi"] if last else t["accent"]
        b.append(f'<rect class="grow" style="animation-delay:{0.5 + i * 0.12:.2f}s" x="{cx - bw / 2:.1f}" '
                 f'y="{base - h:.1f}" width="{bw:.1f}" height="{h:.1f}" rx="4" fill="{col}" '
                 f'fill-opacity="{1 if last else .35 + .65 * i / len(yrs):.2f}"/>')
        b.append(f'<text class="fade" style="animation-delay:{1.1 + i * 0.12:.2f}s;font:600 15px {MONO};fill:{t["fg"]}" '
                 f'x="{cx:.1f}" y="{base - h - 8:.1f}" text-anchor="middle">{v:,}</text>')
        b.append(f'<text x="{cx:.1f}" y="{base + 24}" text-anchor="middle" class="lab">\'{str(yr)[2:]}</text>')
    b.append(f'<text x="{x1}" y="{base + 46}" text-anchor="end" class="sm">per year · \'{str(yrs[-1][0])[2:]} to date</text>')
    b.append(f'<line x1="{x0 - 30}" y1="100" x2="{x0 - 30}" y2="300" stroke="{t["edge"]}" stroke-width="1.5"/>')
    b.append(f'<line x1="{gx - 30}" y1="100" x2="{gx - 30}" y2="300" stroke="{t["edge"]}" stroke-width="1.5"/>')

    return frame(t, W, H, "GitHub contribution overview",
                 f"{s['all_time']:,} contributions since {s['since']}; {s['last365']:,} in the last 12 months "
                 f"({pct(s['yoy'], True)} year over year); longest streak {s['longest_streak']} days.",
                 "", "".join(b), "$ cat ./stats/overview", f"UPDATED {s['today']:%d %b %Y}".upper())


def activity(s, t):
    ids = Ids("a")
    W, H = 1200, 440
    weeks = s["weeks"]
    vals = [v for _, v in weeks]
    x0, x1, top, base = 96, 1152, 96, 300
    step = nice_step(max(vals) * 1.08)
    ymax = step * math.ceil(max(max(vals), 1) * 1.08 / step)
    sy = lambda v: base - (base - top) * v / ymax
    pitch = (x1 - x0) / len(vals)
    bw = pitch * 0.62
    b = []
    # grid
    v = 0
    while v <= ymax + 1e-9:
        b.append(f'<line x1="{x0}" y1="{sy(v):.1f}" x2="{x1}" y2="{sy(v):.1f}" stroke="{t["edge"]}" stroke-width="1"/>')
        b.append(f'<text x="{x0 - 14}" y="{sy(v) + 5:.1f}" text-anchor="end" class="lab">{v:g}</text>')
        v += step
    # bars
    peak_i = max(range(len(vals)), key=lambda i: vals[i])
    for i, v in enumerate(vals):
        x = x0 + i * pitch + (pitch - bw) / 2
        h = max(0, base - sy(v))
        col = t["accent_hi"] if i == peak_i else t["accent"]
        op = 1 if i == peak_i else .55
        if h > 0:
            b.append(f'<rect class="grow" style="animation-delay:{0.2 + i * 0.022:.3f}s" x="{x:.1f}" y="{base - h:.1f}" '
                     f'width="{bw:.1f}" height="{h:.1f}" rx="2.5" fill="{col}" fill-opacity="{op}"/>')
    # median line
    my = sy(s["week_median"])
    b.append(f'<g class="fade" style="animation-delay:1.6s"><line x1="{x0}" y1="{my:.1f}" x2="{x1}" y2="{my:.1f}" '
             f'stroke="{t["fg"]}" stroke-opacity=".55" stroke-width="1.5" stroke-dasharray="6 6"/></g>')
    # moving average
    pts = " L".join(f"{x0 + (i + .5) * pitch:.1f} {sy(v):.1f}" for i, v in enumerate(s["ma4"]))
    b.append(f'<path class="draw" style="animation-delay:1.3s" pathLength="100" d="M{pts}" fill="none" '
             f'stroke="{t["fg"]}" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>')
    # peak annotation
    px = x0 + (peak_i + .5) * pitch
    anchor = "end" if peak_i > len(vals) * .8 else "start"
    dx = -10 if anchor == "end" else 10
    b.append(f'<g class="fade" style="animation-delay:2s"><text x="{px + dx:.1f}" y="{sy(vals[peak_i]) - 10:.1f}" '
             f'text-anchor="{anchor}" style="font:700 15px {MONO};fill:{t["accent_hi"]}">peak {vals[peak_i]} · '
             f'wk of {weeks[peak_i][0]:%d %b}</text></g>')
    # month labels
    prev = None
    for i, (ws, _) in enumerate(weeks):
        if ws.month != prev and i < len(weeks) - 2:
            b.append(f'<text x="{x0 + i * pitch:.1f}" y="{base + 26}" class="lab">{ws:%b}</text>')
        prev = ws.month
    b.append(f'<line x1="{x0}" y1="{base}" x2="{x1}" y2="{base}" stroke="{t["muted"]}" stroke-opacity=".6" stroke-width="1.5"/>')
    # legend (header row, right of title)
    lg = 470
    b.append(f'<rect x="{lg}" y="38" width="12" height="14" rx="2" fill="{t["accent"]}" fill-opacity=".55"/>'
             f'<text x="{lg + 20}" y="50" class="sm">weekly total</text>'
             f'<line x1="{lg + 140}" y1="45" x2="{lg + 166}" y2="45" stroke="{t["fg"]}" stroke-width="2.5"/>'
             f'<text x="{lg + 174}" y="50" class="sm">4-week average</text>'
             f'<line x1="{lg + 318}" y1="45" x2="{lg + 344}" y2="45" stroke="{t["fg"]}" stroke-opacity=".55" '
             f'stroke-width="1.5" stroke-dasharray="6 4"/><text x="{lg + 352}" y="50" class="sm">median</text>')
    # footer stats
    b.append(f'<line x1="48" y1="340" x2="{W - 48}" y2="340" stroke="{t["edge"]}" stroke-width="1.5"/>')
    foot = [
        ("MEAN / WEEK", f"{s['week_mean']:.1f}", None),
        ("MEDIAN / WEEK", f"{round(s['week_median'])}", None),
        ("ACTIVE WEEKS", f"{s['active_weeks']}/{len(vals)}", None),
        ("LAST 13 WKS VS PRIOR 13", pct(s["qoq"], True),
         t["ok"] if (s["qoq"] or 0) >= 0 else t["bad"]),
    ]
    for i, (lab, val, col) in enumerate(foot):
        x = 48 + i * 280
        b.append(f'<text x="{x}" y="372" class="lab">{lab}</text>')
        b.append(roll(ids, x, 412, val, 30, col or t["fg"], delay=0.6 + i * 0.15))
    return frame(t, W, H, "Weekly contributions, last 52 weeks",
                 f"Weekly contributions over the last 52 weeks. Mean {s['week_mean']:.1f} per week, median "
                 f"{round(s['week_median'])}, peak {vals[peak_i]} in the week of {weeks[peak_i][0]:%d %b %Y}.",
                 "", "".join(b), "$ cat ./stats/activity", "LAST 52 WEEKS")


def lang_color(t, i, name):
    """Ranked brand palette: GitHub's own language colours collide (C/Other grey, C#/CSS purple)."""
    return t["other"] if name == "Other" else t["cats"][i % len(t["cats"])]


def languages(s, t):
    W, H = 1200, 380
    b = []
    # ---- donut
    cx, cy, r, sw = 168, 222, 92, 30
    b.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{t["edge"]}" stroke-width="{sw}"/>')
    acc = 0.0
    segs = []
    for i, (name, color, share) in enumerate(s["langs"]):
        p = share * 100
        col = lang_color(t, i, name)
        gap = 0.8 if p > 1.6 else 0
        segs.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" pathLength="100" fill="none" stroke="{col}" '
                     f'stroke-width="{sw}" class="seg" style="stroke-dasharray:{p - gap:.2f} {100 - p + gap:.2f};'
                     f'stroke-dashoffset:{-acc:.2f};animation-delay:{0.3 + acc / 100 * 1.2:.2f}s"/>')
        acc += p
    b.append(f'<g transform="rotate(-90 {cx} {cy})">{"".join(segs)}</g>')
    tn, _, tshare = s["langs"][0]
    b.append(f'<g class="fade" style="animation-delay:1.4s"><text x="{cx}" y="{cy + 4}" text-anchor="middle" '
             f'style="font:800 34px {MONO};fill:{t["fg"]}">{pct(tshare)}</text>'
             f'<text x="{cx}" y="{cy + 30}" text-anchor="middle" class="sm">{esc(tn)}</text></g>')
    # legend
    lx, ly, rowh = 300, 112, 34
    for i, (name, color, share) in enumerate(s["langs"]):
        y = ly + i * rowh
        col = lang_color(t, i, name)
        b.append(f'<g class="fade" style="animation-delay:{0.4 + i * 0.1:.2f}s">'
                 f'<circle cx="{lx + 6}" cy="{y - 6}" r="7" fill="{col}"/>'
                 f'<text x="{lx + 24}" y="{y}" class="txt">{esc(name)}</text>'
                 f'<text x="560" y="{y}" text-anchor="end" style="font:600 16px {MONO};fill:{t["muted"]}">{pct(share)}</text></g>')
    b.append(f'<text x="48" y="{H - 30}" class="sm">√bytes × √repos · {s["repo_count"]} owned repos · forks and build files excluded</text>')
    b.append(f'<line x1="600" y1="80" x2="600" y2="{H - 24}" stroke="{t["edge"]}" stroke-width="1.5"/>')

    # ---- weekday rhythm
    wd = s["weekday"]
    names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    bx0, bx1, base, top = 652, 1152, 300, 120
    pitch = (bx1 - bx0) / 7
    bw = pitch * 0.56
    mx = max(wd) or 1
    best = max(range(7), key=lambda i: wd[i])
    b.append(f'<text x="652" y="94" class="lab">AVG CONTRIBUTIONS PER WEEKDAY</text>')
    for i, v in enumerate(wd):
        bxc = bx0 + pitch * (i + .5)
        h = max(3, (base - top) * v / mx)
        col = t["accent_hi"] if i == best else t["accent"]
        b.append(f'<rect class="grow" style="animation-delay:{0.5 + i * 0.09:.2f}s" x="{bxc - bw / 2:.1f}" y="{base - h:.1f}" '
                 f'width="{bw:.1f}" height="{h:.1f}" rx="5" fill="{col}" fill-opacity="{1 if i == best else .5}"/>')
        b.append(f'<text class="fade" style="animation-delay:{1.1 + i * 0.09:.2f}s;font:600 15px {MONO};fill:{t["fg"]}" '
                 f'x="{bxc:.1f}" y="{base - h - 9:.1f}" text-anchor="middle">{v:.1f}</text>')
        day_style = f' style="fill:{col}"' if i == best else ""
        b.append(f'<text x="{bxc:.1f}" y="{base + 26}" text-anchor="middle" class="lab"{day_style}>{names[i]}</text>')
    b.append(f'<text x="652" y="{H - 30}" class="sm">most active on {names[best]}s · last 52 weeks</text>')
    langs_desc = ", ".join(f"{n} {pct(sh)}" for n, _, sh in s["langs"])
    return frame(t, W, H, "Languages and weekly rhythm",
                 f"Languages: {langs_desc}. Most active weekday: {names[best]}.",
                 ".seg{animation:seg 1s cubic-bezier(.4,0,.2,1) both}@keyframes seg{from{stroke-dasharray:0 100}}",
                 "".join(b), "$ cat ./stats/languages", "WEEKLY RHYTHM")


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    s = analyse(*fetch())
    for theme, t in THEMES.items():
        for name, fn in (("overview", overview), ("activity", activity), ("languages", languages)):
            svg = fn(s, t)
            (out / f"stats-{name}-{theme}.svg").write_text(svg, encoding="utf-8", newline="\n")
    print(json.dumps({k: v for k, v in s.items() if k not in ("weeks", "ma4")}, default=str, indent=1))


if __name__ == "__main__":
    main()
