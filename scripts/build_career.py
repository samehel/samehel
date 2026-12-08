"""Build the animated career chart (career-{dark,light}.svg).

Usage: python scripts/build_career.py <out_dir>

Rebuilt daily by the profile workflow so the "now" marker and ongoing bars stay current.
A playhead sweeps the time axis and every bar grows in lockstep with it.
"""
import datetime as dt
import sys
from pathlib import Path

from theme import MONO, SANS, THEMES, REDUCED

NOW = None  # filled in main(); (year, month) of today

# Lanes top to bottom. Each segment: (start (y, m), end (y, m) or None for present, label, level)
# level 0..3 = increasing seniority / emphasis; "hi" = current role highlight.
LANES = [
    ("Sequencr AI", "Senior AI Architect", [
        ((2026, 6), (2026, 7), "", 0),
        ((2026, 7), (2026, 9), "", 1),
        ((2026, 9), (2026, 10), "", 2),
        ((2026, 10), None, "", "hi"),
    ], "Full Stack Eng → Fullstack AI Eng → Senior AI Architect"),
    ("Misr Technology Services", "Nafeza.gov.eg", [
        ((2022, 10), (2024, 10), "Jr. Fullstack SE", 1),
        ((2024, 10), (2026, 7), "Fullstack SE", 2),
    ], None),
    ("Freelance", "13+ clients · 7 countries", [
        ((2019, 3), None, "Fullstack Software Engineer · 20+ projects", 1),
    ], None),
]
START = (2019, 1)
FREELANCE_START = (2019, 3)
CORPORATE = [((2022, 10), (2026, 7)), ((2026, 6), None)]


def months(ym):
    return (ym[0] - START[0]) * 12 + ym[1] - START[1]


def career(t):
    W, H = 1200, 410
    x0, x1 = 340, 1132
    now_m = months(NOW) + 1          # end of the current month
    span_m = now_m + 3               # a little room after "now"
    sx = lambda m: x0 + (x1 - x0) * m / span_m
    T = 2.6                          # playhead duration (s)
    t0 = 0.3
    at = lambda x: t0 + T * (x - x0) / (sx(now_m) - x0)

    # summary figures
    free_years = (now_m - months(FREELANCE_START)) // 12
    corp = set()
    for a, b in CORPORATE:
        corp.update(range(months(a), months(b) if b else now_m))
    corp_years = len(corp) // 12

    b = []
    top, lane_h, bar_h = 112, 88, 36
    axis_y = top + lane_h * len(LANES) - 14
    # year grid
    for y in range(START[0], NOW[0] + 1):
        x = sx(months((y, 1)))
        b.append(f'<line x1="{x:.1f}" y1="{top - 30}" x2="{x:.1f}" y2="{axis_y}" stroke="{t["edge"]}" stroke-width="1.5"/>')
        b.append(f'<text x="{x:.1f}" y="{axis_y + 28}" text-anchor="middle" style="font:600 15px {MONO};fill:{t["muted"]}">{y}</text>')
    b.append(f'<line x1="{x0}" y1="{axis_y}" x2="{x1}" y2="{axis_y}" stroke="{t["border"]}" stroke-width="1.5"/>')

    fills = {0: .14, 1: .22, 2: .36}
    for li, (name, sub, segs, note) in enumerate(LANES):
        cy = top + li * lane_h + bar_h / 2
        current = li == 0
        b.append(f'<g class="fade" style="animation-delay:{0.1 + li * 0.12:.2f}s">'
                 f'<text x="48" y="{cy - 2:.1f}" style="font:700 19px {SANS};fill:{t["fg"]}">{name}</text>'
                 f'<text x="48" y="{cy + 21:.1f}" style="font:500 15px {MONO};fill:{t["accent"] if current else t["muted"]}">{sub}</text></g>')
        # one rounded bar per lane: phases are clipped to it and split by hairlines
        la = sx(months(segs[0][0]))
        lb = sx(months(segs[-1][1]) if segs[-1][1] else now_m)
        cid = f"lane{li}"
        y0 = cy - bar_h / 2
        b.append(f'<clipPath id="{cid}"><rect x="{la:.1f}" y="{y0:.1f}" width="{lb - la:.1f}" height="{bar_h}" rx="8"/></clipPath>')
        b.append(f'<g clip-path="url(#{cid})">')
        for si, (a, e, label, level) in enumerate(segs):
            xa, xb = sx(months(a)), sx(months(e) if e else now_m)
            fill = (f'fill="{t["accent_hi"]}"' if level == "hi" else
                    f'fill="{t["accent"]}" fill-opacity="{fills[level]}"')
            b.append(f'<rect class="seg" x="{xa:.1f}" y="{y0:.1f}" width="{xb - xa:.1f}" height="{bar_h}" {fill} '
                     f'style="animation-delay:{at(xa):.2f}s;animation-duration:{max(.05, at(xb) - at(xa)):.2f}s"/>')
            if si:
                b.append(f'<line x1="{xa:.1f}" y1="{y0:.1f}" x2="{xa:.1f}" y2="{y0 + bar_h:.1f}" stroke="{t["panel"]}" stroke-width="2"/>')
        b.append('</g>')
        b.append(f'<rect class="fade" x="{la + .75:.1f}" y="{y0 + .75:.1f}" width="{lb - la - 1.5:.1f}" height="{bar_h - 1.5}" rx="7.5" fill="none" '
                 f'stroke="{t["accent"]}" stroke-opacity=".55" stroke-width="1.5" style="animation-delay:{at(lb):.2f}s"/>')
        for (a, e, label, level) in segs:
            xa, xb = sx(months(a)), sx(months(e) if e else now_m)
            if label:
                b.append(f'<text class="fade" x="{xa + 14:.1f}" y="{cy + 5.5:.1f}" style="animation-delay:{at(xb):.2f}s;'
                         f'font:600 15px {SANS};fill:{t["fg"]}">{label}</text>')
        if note:
            xa = sx(months(segs[0][0]))
            b.append(f'<text class="fade" x="{xa - 14:.1f}" y="{cy + 5.5:.1f}" text-anchor="end" style="animation-delay:{at(xa) + .4:.2f}s;'
                     f'font:500 15px {MONO};fill:{t["muted"]}">{note}</text>')
        if current:
            xe = sx(now_m)
            b.append(f'<circle cx="{xe - 2:.1f}" cy="{cy:.1f}" r="9" class="ring" style="animation-delay:{at(xe) + .2:.2f}s"/>')

    # now marker + playhead
    xn = sx(now_m)
    b.append(f'<g class="fade" style="animation-delay:{t0 + T:.2f}s"><line x1="{xn:.1f}" y1="{top - 30}" x2="{xn:.1f}" y2="{axis_y}" '
             f'stroke="{t["accent"]}" stroke-width="1.5" stroke-dasharray="4 5"/>'
             f'<text x="{xn:.1f}" y="{top - 38}" text-anchor="middle" style="font:700 14px {MONO};fill:{t["accent"]};letter-spacing:1px">NOW</text></g>')
    b.append(f'<line class="head" x1="{x0}" y1="{top - 30}" x2="{x0}" y2="{axis_y}" stroke="{t["accent"]}" stroke-width="2"/>')

    css = f"""
.seg{{transform-box:fill-box;transform-origin:0 50%;animation-name:grow;animation-timing-function:linear;animation-fill-mode:both}}
@keyframes grow{{from{{transform:scaleX(0)}}}}
.fade{{animation:fade .6s ease-out both}}
@keyframes fade{{from{{opacity:0}}}}
.head{{opacity:0;animation:play {T}s linear {t0}s backwards}}
@keyframes play{{from{{opacity:1;transform:translateX(0)}}to{{opacity:1;transform:translateX({xn - x0:.1f}px)}}}}
.ring{{fill:none;stroke:{t["accent_hi"]};stroke-width:2;opacity:0;transform-box:fill-box;transform-origin:center;animation:ring 2.2s ease-out infinite}}
@keyframes ring{{0%{{opacity:.8;transform:scale(.5)}}80%,100%{{opacity:0;transform:scale(1.8)}}}}
{REDUCED}"""
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">
<title id="t">Career timeline</title>
<desc id="d">Freelance Fullstack Software Engineer since March 2019. Misr Technology Services (Nafeza.gov.eg): Jr. Fullstack Software Engineer October 2022 to October 2024, Fullstack Software Engineer October 2024 to July 2026. Sequencr AI since June 2026: Full Stack Engineer, Fullstack AI Engineer, now Senior AI Architect.</desc>
<style>{css}</style>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="{t["panel"]}" stroke="{t["border"]}" stroke-width="2"/>
<text x="48" y="50" style="font:700 16px {MONO};fill:{t["muted"]};letter-spacing:1.5px">CAREER · {dt.date(*FREELANCE_START, 1).strftime("%b %Y").upper()} — NOW</text>
<text x="{W - 48}" y="50" text-anchor="end" style="font:700 16px {MONO};fill:{t["muted"]};letter-spacing:1.5px">{free_years}+ YRS FREELANCE · {corp_years}+ YRS CORPORATE</text>
{"".join(b)}
</svg>
'''


def main():
    global NOW
    today = dt.date.today()
    NOW = (today.year, today.month)
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for name, t in THEMES.items():
        (out / f"career-{name}.svg").write_text(career(t), encoding="utf-8", newline="\n")
        print(f"career-{name}.svg")


if __name__ == "__main__":
    main()
