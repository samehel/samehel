"""Build the animated skills card (assets/skills-{dark,light}.svg).

Usage: python scripts/build_skills.py assets

Icons: Simple Icons (CC0), vendored in scripts/icons/. Simple Icons dropped OpenAI and
C#, so those two use generic hand-drawn glyphs instead of brand marks.
"""
import re
import sys
from pathlib import Path

from theme import MONO, SANS, THEMES, REDUCED

ICONS = Path(__file__).parent / "icons"

SPARKLE = ("M12 1.5c.6 4.8 2.7 6.9 7.5 7.5-4.8.6-6.9 2.7-7.5 7.5-.6-4.8-2.7-6.9-7.5-7.5"
           " 4.8-.6 6.9-2.7 7.5-7.5Z M19.5 15c.25 2 1.1 2.85 3 3.1-1.9.25-2.75 1.1-3 3.1"
           "-.25-2-1.1-2.85-3-3.1 1.9-.25 2.75-1.1 3-3.1Z")

GROUPS = [
    ("AI & ML", True, [
        ("LLMs & Agents", "sparkle"), ("FastAPI", "fastapi"), ("PyTorch", "pytorch"),
        ("Scikit-learn", "scikitlearn"), ("Hugging Face", "huggingface"), ("Claude Code", "claude"),
    ]),
    ("BACKEND", False, [
        ("C#", "csharp"), (".NET", "dotnet"), ("Node.js", "nodedotjs"), ("Express", "express"),
        ("Python", "python"), ("Django", "django"), ("Redis", "redis"),
    ]),
    ("FRONTEND", False, [
        ("TypeScript", "typescript"), ("React", "react"), ("Next.js", "nextdotjs"),
        ("Tailwind", "tailwindcss"), ("Vite", "vite"), ("HTML5", "html5"), ("CSS", "css"),
    ]),
    ("DATA & DEVOPS", False, [
        ("MySQL", "mysql"), ("PostgreSQL", "postgresql"), ("MongoDB", "mongodb"), ("Docker", "docker"),
        ("GitHub Actions", "githubactions"), ("Nginx", "nginx"), ("Linux", "linux"),
    ]),
]


def icon(slug, color):
    """24x24 icon markup in `color`."""
    if slug == "sparkle":
        return f'<path d="{SPARKLE}" fill="{color}"/>'
    if slug == "csharp":
        return (f'<path d="M12 1.6 21 6.8v10.4L12 22.4 3 17.2V6.8Z" fill="none" stroke="{color}" '
                f'stroke-width="1.8" stroke-linejoin="round"/>'
                f'<text x="12" y="15.6" text-anchor="middle" style="font:800 9.5px {MONO};fill:{color}">C#</text>')
    d = re.search(r'<path d="([^"]+)"', (ICONS / f"{slug}.svg").read_text(encoding="utf-8")).group(1)
    return f'<path d="{d}" fill="{color}"/>'


def skills(t):
    W, X0, X1 = 1200, 48, 1152
    gap, th, isz = 12, 104, 36
    group_h = 168
    top0 = 100
    H = top0 + group_h * len(GROUPS) - 22
    total = sum(len(items) for _, _, items in GROUPS)

    body, ai_clip = [], []
    for gi, (label, focus, items) in enumerate(GROUPS):
        gy = top0 + gi * group_h
        n = len(items)
        tw = (X1 - X0 - gap * (n - 1)) / n
        lcol = t["accent"] if focus else t["muted"]
        lw = len(label) * 9.6 + 14
        body.append(f'<g class="rise" style="animation-delay:{0.15 + gi * 0.22:.2f}s">'
                    f'<text x="{X0}" y="{gy}" style="font:700 15px {MONO};fill:{lcol};letter-spacing:1.5px">{label.replace("&", "&amp;")}</text>'
                    f'<line x1="{X0 + lw:.0f}" y1="{gy - 5}" x2="{X1 - 40}" y2="{gy - 5}" stroke="{t["edge"]}" stroke-width="1.5"/>'
                    f'<text x="{X1}" y="{gy}" text-anchor="end" style="font:600 15px {MONO};fill:{t["muted"]}">{n:02d}</text></g>')
        ty = gy + 18
        for i, (name, slug) in enumerate(items):
            x = X0 + i * (tw + gap)
            cx = x + tw / 2
            delay = 0.3 + gi * 0.22 + i * 0.06
            stroke = f'stroke="{t["accent"]}" stroke-opacity=".45"' if focus else f'stroke="{t["border"]}"'
            tint = (f'<rect x="{x:.1f}" y="{ty}" width="{tw:.1f}" height="{th}" rx="12" fill="{t["accent"]}" fill-opacity=".07"/>'
                    if focus else "")
            icol = t["accent"] if focus else t["muted"]
            s = isz / 24
            body.append(
                f'<g class="rise" style="animation-delay:{delay:.2f}s">'
                f'<rect x="{x:.1f}" y="{ty}" width="{tw:.1f}" height="{th}" rx="12" fill="{t["bar"]}" {stroke} stroke-width="1.5"/>'
                f'{tint}'
                f'<g transform="translate({cx - isz / 2:.1f} {ty + 15}) scale({s:.4f})">{icon(slug, icol)}</g>'
                f'<text x="{cx:.1f}" y="{ty + 85}" text-anchor="middle" style="font:600 17px {SANS};fill:{t["fg"]}">'
                f'{name.replace("&", "&amp;")}</text></g>')
            if focus:
                ai_clip.append(f'<rect x="{x:.1f}" y="{ty}" width="{tw:.1f}" height="{th}" rx="12"/>')

    ai_top = top0 + 18
    names = "; ".join(f"{label}: " + ", ".join(n for n, _ in items) for label, _, items in GROUPS)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">
<title id="t">Skills</title>
<desc id="d">{names.replace("&", "&amp;")}</desc>
<style>
.rise{{animation:rise .7s cubic-bezier(.2,.8,.2,1) both}}
@keyframes rise{{from{{opacity:0;transform:translateY(10px)}}}}
.sweep{{transform:translateX(-320px);animation:sweep 5.5s cubic-bezier(.45,0,.55,1) 2.4s infinite}}
@keyframes sweep{{0%{{transform:translateX(-320px)}}55%,100%{{transform:translateX({W + 40}px)}}}}
.live{{animation:pulse 1.8s ease-in-out infinite}}
@keyframes pulse{{0%,100%{{opacity:.35}}50%{{opacity:1}}}}
{REDUCED}
</style>
<defs>
<linearGradient id="sh" x1="0" x2="1"><stop offset="0" stop-color="{t["accent"]}" stop-opacity="0"/>
<stop offset=".5" stop-color="{t["accent"]}" stop-opacity=".22"/><stop offset="1" stop-color="{t["accent"]}" stop-opacity="0"/></linearGradient>
<clipPath id="ai">{"".join(ai_clip)}</clipPath>
</defs>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="{t["panel"]}" stroke="{t["border"]}" stroke-width="2"/>
<text x="{X0}" y="54" style="font:700 16px {MONO};fill:{t["muted"]};letter-spacing:1.5px">{total} TOOLS · {len(GROUPS)} GROUPS</text>
<g class="live"><rect x="{X1 - 172}" y="41" width="14" height="14" rx="4" fill="{t["accent"]}"/></g>
<text x="{X1}" y="54" text-anchor="end" style="font:700 16px {MONO};fill:{t["muted"]};letter-spacing:1.5px">CURRENT FOCUS</text>
{"".join(body)}
<g clip-path="url(#ai)"><rect class="sweep" x="0" y="{ai_top}" width="300" height="{th}" fill="url(#sh)"/></g>
</svg>
'''


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for name, t in THEMES.items():
        (out / f"skills-{name}.svg").write_text(skills(t), encoding="utf-8", newline="\n")
        print(f"skills-{name}.svg")


if __name__ == "__main__":
    main()
