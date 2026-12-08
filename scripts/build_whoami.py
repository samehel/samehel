"""Build the animated `whoami` terminal (whoami-{dark,light}.svg).

Usage: python scripts/build_whoami.py <out_dir>

Neofetch-style: a monogram panel with colour swatches and a live uptime on the left,
`cat ~/.config/whoami.yaml` streaming in with YAML syntax colours on the right.
Rebuilt daily by the profile workflow so years of experience and uptime stay current.
"""
import datetime as dt
import json
import re
import sys
from pathlib import Path

from theme import MONO, SANS, THEMES, REDUCED
from build_career import CORPORATE, FREELANCE_START, START

CW = 9.6      # monospace advance at 16px, enforced with textLength
AVATAR = "dots_logo"   # ascii_logo | dots_logo | dots_memoji
ART = json.loads((Path(__file__).parent / "avatar_art.json").read_text(encoding="utf-8"))
FS = 16


def months_between(a, b):
    return (b[0] - a[0]) * 12 + b[1] - a[1]


def facts(today):
    """Whole years freelance and corporate (overlaps counted once), plus neofetch uptime."""
    idx = lambda ym: months_between(START, ym)
    now_next = idx((today.year, today.month)) + 1
    free_m = now_next - idx(FREELANCE_START)
    corp = set()
    for a, b in CORPORATE:
        corp.update(range(idx(a), idx(b) if b else now_next))
    return free_m // 12, len(corp) // 12, f"{free_m // 12}y {free_m % 12}m"


def yaml_lines(free, corp):
    """Each line is raw text; tokenised for colour later. Comments start with '#'."""
    return [
        "# ~/.config/whoami.yaml",
        "name: Sameh Elwakeel",
        "role: Senior AI Architect              # since Oct 2026",
        "current: { company: Sequencr AI, since: Jun 2026, mode: remote }",
        f"experience: {{ freelance: {free}+ yrs, corporate: {corp}+ yrs }}",
        "location: Cairo, Egypt                 # citizenship: Canadian",
        "stack_focus: [LLMs & agents, C#/.NET/ASP.NET Core,",
        "              TypeScript/React/Next.js, Node.js/Express,",
        "              Python/FastAPI/Django, MySQL/Postgres/Mongo/Redis,",
        "              Docker/Nginx/PM2/GitHub Actions]",
        "ai_tooling: [Claude Code, Antigravity, Gemini, Perplexity, Windsurf]",
        "education:",
        "  msc: Software Engineering @ Cairo University   # in progress",
        "  thesis: \"Quantifying Non-Determinism and the Cost of",
        "           Reproducibility in CNN and GNN Training\"",
        "  bsc: Software Engineering, First-Class Honours @ LSBU / BUE",
    ]


TOKEN = re.compile(r'((?:(?<=\s)|^)#.*$)|("[^"]*"?)|([A-Za-z_]+(?=:))|(\d+\+?)|([{}\[\],:])|(\s+|[^\s#{}\[\],:"]+|.)')


def tokens(line, t):
    """Split a YAML-ish line into (text, colour, italic) parts."""
    if line.startswith("           Reproducibility"):          # tail of the quoted thesis title
        return [(line, t["accent_hi"], False)]
    parts = []
    for m in TOKEN.finditer(line):
        com, string, key, num, punct, text = m.groups()
        if com is not None:
            parts.append((com, t["muted"], True))
        elif string is not None:
            parts.append((string, t["accent_hi"], False))
        elif key is not None:
            parts.append((key, t["accent"], False))
        elif num is not None:
            parts.append((num, t["accent_hi"], False))
        elif punct is not None:
            parts.append((punct, t["muted"], False))
        else:
            parts.append((text, t["fg"], False))
    assert "".join(p[0] for p in parts) == line, (line, parts)
    merged = []
    for p in parts:   # whitespace joins its neighbour; same-colour runs become one <text>
        if merged and (merged[-1][1:] == p[1:] or not p[0].strip()):
            merged[-1] = (merged[-1][0] + p[0],) + merged[-1][1:]
        else:
            merged.append(p)
    return merged


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def avatar(t, mode, x, y, size, start):
    """Neofetch-style logo from scripts/avatar_art.json, on a dark circular plate.

    The plate is dark in both themes so the art never renders as a negative."""
    d = THEMES["dark"]
    col = {"hi": d["fg"], "ac": d["accent"], "lo": d["accent"]}
    op = {"hi": 1, "ac": 1, "lo": .45}
    cx, cy, r = x + size / 2, y + size / 2, size / 2
    out = [f'<defs><clipPath id="av"><circle cx="{cx}" cy="{cy}" r="{r - 1}"/></clipPath>'
           f'<linearGradient id="scan" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{d["accent"]}" stop-opacity="0"/>'
           f'<stop offset=".5" stop-color="{d["accent"]}" stop-opacity=".28"/><stop offset="1" stop-color="{d["accent"]}" stop-opacity="0"/></linearGradient></defs>',
           f'<g class="pop" style="animation-delay:{start:.2f}s"><circle cx="{cx}" cy="{cy}" r="{r}" fill="#0C0C0F" '
           f'stroke="{t["accent"]}" stroke-opacity=".55" stroke-width="2"/></g>',
           f'<g clip-path="url(#av)">']
    if mode == "ascii_logo":
        rows = ART[mode]
        R, C = len(rows), len(rows[0])
        lh, cw = size / R, size / C
        fs = cw / 0.6
        for i, row in enumerate(rows):
            runs, cur = [], None
            for ch, cls in row:
                if cur and cur[1] == cls:
                    cur[0] += ch
                else:
                    cur = [ch, cls]
                    runs.append(cur)
            spans = "".join(f'<tspan style="fill:{col[c]};fill-opacity:{op[c]}">{esc(txt)}</tspan>' for txt, c in runs)
            out.append(f'<text class="fade" x="{x:.1f}" y="{y + (i + 0.8) * lh:.1f}" textLength="{size:.1f}" '
                       f'lengthAdjust="spacing" xml:space="preserve" style="animation-delay:{start + 0.1 + i * 0.045:.2f}s;'
                       f'font:700 {fs:.2f}px {MONO}">{spans}</text>')
        out.append(f'<rect class="scanl" x="{x}" y="{y - 60}" width="{size}" height="60" fill="url(#scan)"/>')
    else:
        art = ART[mode]
        n = art["n"]
        pitch = size / n
        rings = {}
        for gx, gy, rv, cls in art["dots"]:
            dist = ((gx - (n - 1) / 2) ** 2 + (gy - (n - 1) / 2) ** 2) ** .5
            rings.setdefault(int(dist / 1.5), []).append(
                f'<circle cx="{x + (gx + .5) * pitch:.1f}" cy="{y + (gy + .5) * pitch:.1f}" r="{rv * pitch * .5:.2f}" '
                f'fill="{col[cls]}" fill-opacity="{op[cls]}"/>')
        for k in sorted(rings):
            out.append(f'<g class="ring" style="animation-delay:{start + 0.15 + k * 0.06:.2f}s">{"".join(rings[k])}</g>')
    out.append("</g>")
    return "".join(out)


def whoami(t, today, avatar_mode=AVATAR):
    free, corp, uptime = facts(today)
    lines = yaml_lines(free, corp)
    W = 1200
    lh = 27
    top = 140
    H = top + lh * len(lines) + 84
    b = []
    # chrome
    b.append(f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="{t["panel"]}" stroke="{t["border"]}" stroke-width="2"/>')
    b.append(f'<path d="M1 17 a16 16 0 0 1 16 -16 H{W - 17} a16 16 0 0 1 16 16 V44 H1 Z" fill="{t["bar"]}"/>')
    b.append(f'<line x1="1" y1="44" x2="{W - 1}" y2="44" stroke="{t["border"]}" stroke-width="1.5"/>')
    b.append("".join(f'<circle cx="{cx}" cy="23" r="6.5" fill="{t["dots"]}"/>' for cx in (28, 50, 72)))
    b.append(f'<text x="{W / 2}" y="28" text-anchor="middle" style="font:500 14px {MONO};fill:{t["muted"]}">whoami.yaml</text>')

    # prompt + typed command
    px, py = 48, 86
    cmd = "cat ~/.config/whoami.yaml"
    cx0 = px + 9 * 10.2 + 32
    b.append(f'<text x="{px}" y="{py}" style="font:600 17px {MONO};fill:{t["accent"]}">~/samehel</text>')
    b.append(f'<text x="{px + 9 * 10.2 + 10:.1f}" y="{py}" style="font:700 17px {MONO};fill:{t["fg"]}">❯</text>')
    b.append(f'<text x="{cx0:.1f}" y="{py}" textLength="{len(cmd) * 10.2:.1f}" style="font:500 17px {MONO};fill:{t["fg"]}">{cmd}</text>')
    type_d = len(cmd) / 30
    b.append(f'<rect x="{cx0 - 1:.1f}" y="{py - 17}" width="{len(cmd) * 10.2 + 4:.1f}" height="24" class="cover" '
             f'style="animation:wipe {type_d:.2f}s steps({len(cmd)},end) .3s both"/>')
    out_at = 0.3 + type_d + 0.25
    b.append(f'<g class="fade" style="animation-delay:{out_at:.2f}s"><line x1="32" y1="108" x2="{W - 32}" y2="108" '
             f'stroke="{t["edge"]}" stroke-width="1.5"/></g>')

    # ---- left: neofetch logo (avatar art)
    lx, ly, ls = 48, top - 12, 236
    b.append(avatar(t, avatar_mode, lx, ly, ls, out_at))
    # host line + uptime, neofetch style
    hy = ly + ls + 40
    b.append(f'<g class="fade" style="animation-delay:{out_at + .5:.2f}s">'
             f'<text x="{lx}" y="{hy}" style="font:700 16px {MONO};fill:{t["accent"]}">sameh<tspan style="fill:{t["muted"]}">@</tspan>samehel</text>'
             f'<line x1="{lx}" y1="{hy + 12}" x2="{lx + ls}" y2="{hy + 12}" stroke="{t["border"]}" stroke-width="1.5"/>'
             f'<text x="{lx}" y="{hy + 40}" style="font:700 15px {MONO};fill:{t["accent"]}">uptime <tspan style="font-weight:500;fill:{t["fg"]}">{uptime}</tspan></text>'
             f'<text x="{lx}" y="{hy + 66}" style="font:700 15px {MONO};fill:{t["accent"]}">focus  <tspan style="font-weight:500;fill:{t["fg"]}">LLMs &amp; agents</tspan></text></g>')
    # colour swatches
    sw = (ls - 7 * 6) / 8
    sy = hy + 90
    sw_cols = t["cats"] + [t["other"], t["fg"]]
    for i, c in enumerate(sw_cols[:8]):
        b.append(f'<rect class="pop" style="animation-delay:{out_at + .7 + i * .06:.2f}s" x="{lx + i * (sw + 6):.1f}" y="{sy}" '
                 f'width="{sw:.1f}" height="{sw:.1f}" rx="5" fill="{c}"/>')

    # ---- right: YAML stream
    gx, cx = 352, 380
    for i, line in enumerate(lines):
        y = top + i * lh
        at = out_at + 0.15 + i * 0.11
        b.append(f'<text x="{gx}" y="{y}" text-anchor="end" class="fade" style="animation-delay:{at:.2f}s;'
                 f'font:500 14px {MONO};fill:{t["muted"]};opacity:.5">{i + 1}</text>')
        x = cx
        for text, col, italic in tokens(line, t):
            w = len(text) * CW
            if text.strip():
                st = "italic " if italic else ""
                b.append(f'<text x="{x:.1f}" y="{y}" textLength="{w:.1f}" xml:space="preserve" '
                         f'style="font:{st}500 {FS}px {MONO};fill:{col}">{esc(text)}</text>')
            x += w
        b.append(f'<rect x="{cx - 2}" y="{y - 18}" width="{len(line) * CW + 6:.1f}" height="25" class="cover" '
                 f'style="animation:wipe .32s cubic-bezier(.4,0,.2,1) {at:.2f}s both"/>')
    end_at = out_at + 0.15 + len(lines) * 0.11 + 0.3

    # final prompt with blinking cursor
    fy = top + len(lines) * lh + 34
    b.append(f'<g class="fade" style="animation-delay:{end_at:.2f}s">'
             f'<text x="{px}" y="{fy}" style="font:600 17px {MONO};fill:{t["accent"]}">~/samehel</text>'
             f'<text x="{px + 9 * 10.2 + 10:.1f}" y="{fy}" style="font:700 17px {MONO};fill:{t["fg"]}">❯</text></g>')
    b.append(f'<rect x="{cx0:.1f}" y="{fy - 17}" width="10" height="22" class="cur" style="animation-delay:{end_at:.2f}s,{end_at:.2f}s"/>')

    css = f"""
.cover{{fill:{t["panel"]};transform-box:fill-box;transform-origin:100% 50%;transform:scaleX(0)}}
@keyframes wipe{{from{{transform:scaleX(1)}}to{{transform:scaleX(0)}}}}
.fade{{animation:fade .5s ease-out both}}
@keyframes fade{{from{{opacity:0}}}}
.pop{{transform-box:fill-box;transform-origin:50% 50%;animation:pop .6s cubic-bezier(.2,1.3,.4,1) both}}
@keyframes pop{{from{{opacity:0;transform:scale(.9)}}}}
.scanl{{opacity:0;animation:scanl 4.5s linear {out_at + 2.2:.2f}s infinite}}
@keyframes scanl{{0%{{opacity:1;transform:translateY(0)}}100%{{opacity:1;transform:translateY({ls + 60}px)}}}}
.ring{{transform-box:fill-box;transform-origin:50% 50%;animation:ringin .7s cubic-bezier(.2,1.2,.4,1) both}}
@keyframes ringin{{from{{opacity:0;transform:scale(.6)}}}}
.trace{{stroke-dasharray:100;stroke-dashoffset:100;opacity:0;animation:trace 1.4s cubic-bezier(.4,0,.2,1) both}}
@keyframes trace{{0%{{stroke-dashoffset:100;opacity:1}}85%{{stroke-dashoffset:0;opacity:1}}100%{{stroke-dashoffset:0;opacity:0}}}}
.cur{{fill:{t["accent"]};animation-name:hide,blink;animation-duration:.01s,1.1s;animation-timing-function:step-end;animation-iteration-count:1,infinite;animation-fill-mode:backwards,none}}
@keyframes hide{{from,to{{opacity:0}}}}
@keyframes blink{{50%{{opacity:0}}}}
{REDUCED}"""
    desc = " ".join(l.strip() for l in lines[1:])
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">
<title id="t">whoami.yaml</title>
<desc id="d">{esc(desc)}</desc>
<style>{css}</style>
{"".join(b)}
</svg>
'''


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    today = dt.date.today()
    modes = sys.argv[2:] or [AVATAR]          # extra args: render alternative avatars for previews
    for mode in modes:
        suffix = "" if len(modes) == 1 else f"-{mode}"
        for name, t in THEMES.items():
            (out / f"whoami{suffix}-{name}.svg").write_text(whoami(t, today, mode), encoding="utf-8", newline="\n")
            print(f"whoami{suffix}-{name}.svg")


if __name__ == "__main__":
    main()
