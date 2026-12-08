"""Build the animated skills terminal (skills-{dark,light}.svg).

Usage: python scripts/build_skills.py assets

An nvim session opens ~/.config/stack.yaml and the file "streams" in: line numbers,
YAML syntax colours, and each value list as icon chips that pop in one by one.
The status line runs in INSERT mode while typing and settles on NORMAL, then :wq.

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
    ("ai_ml", True, [
        ("LLMs & Agents", "sparkle"), ("FastAPI", "fastapi"), ("PyTorch", "pytorch"),
        ("Scikit-learn", "scikitlearn"), ("Hugging Face", "huggingface"), ("Claude Code", "claude"),
    ]),
    ("backend", False, [
        ("C#", "csharp"), (".NET", "dotnet"), ("Node.js", "nodedotjs"), ("Express", "express"),
        ("Python", "python"), ("Django", "django"), ("Redis", "redis"),
    ]),
    ("frontend", False, [
        ("TypeScript", "typescript"), ("React", "react"), ("Next.js", "nextdotjs"),
        ("Tailwind", "tailwindcss"), ("Vite", "vite"), ("HTML5", "html5"), ("CSS", "css"),
    ]),
    ("data_ops", False, [
        ("MySQL", "mysql"), ("PostgreSQL", "postgresql"), ("MongoDB", "mongodb"), ("Docker", "docker"),
        ("GitHub Actions", "githubactions"), ("Nginx", "nginx"), ("Linux", "linux"),
    ]),
]

CW = 10.2   # monospace advance at 17px, enforced with textLength


def icon(slug, color):
    if slug == "sparkle":
        return f'<path d="{SPARKLE}" fill="{color}"/>'
    if slug == "csharp":
        return (f'<path d="M12 1.6 21 6.8v10.4L12 22.4 3 17.2V6.8Z" fill="none" stroke="{color}" '
                f'stroke-width="1.8" stroke-linejoin="round"/>'
                f'<text x="12" y="15.6" text-anchor="middle" style="font:800 9.5px {MONO};fill:{color}">C#</text>')
    d = re.search(r'<path d="([^"]+)"', (ICONS / f"{slug}.svg").read_text(encoding="utf-8")).group(1)
    return f'<path d="{d}" fill="{color}"/>'


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Typer:
    """Monospace text revealed char by char with a background-coloured cover."""

    def __init__(self, t):
        self.t = t

    def __call__(self, x, y, parts, start, cps=38, size=17):
        """parts: list of (text, colour, italic?). Returns (markup, end_time)."""
        n = sum(len(p[0]) for p in parts)
        out, cx = [], x
        for text, col, italic in parts:
            if not text:
                continue
            w = len(text) * CW
            st = "italic " if italic else ""
            out.append(f'<text x="{cx:.1f}" y="{y}" textLength="{w:.1f}" '
                       f'style="font:{st}500 {size}px {MONO};fill:{col}" xml:space="preserve">{esc(text)}</text>')
            cx += w
        dur = n / cps
        out.append(f'<rect x="{x - 1:.1f}" y="{y - size}" width="{n * CW + 4:.1f}" height="{size + 7}" class="cover" '
                   f'style="animation:wipe {dur:.2f}s steps({n},end) {start:.2f}s both"/>')
        return "".join(out), start + dur


def text_w(s):
    """Rough advance width of 600 15px system sans, per character class."""
    w = 0.0
    for ch in s:
        if ch in "ijl.,:;!|' ":
            w += 4.6
        elif ch in "frt()-":
            w += 6.0
        elif ch.isupper() or ch in "mw#&@":
            w += 10.4
        else:
            w += 8.5
    return w


def chip_w(name):
    return 26 + 22 + text_w(name)


def skills(t):
    W, H = 1200, 572
    typer = Typer(t)
    b = []
    # chrome
    b.append(f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="{t["panel"]}" stroke="{t["border"]}" stroke-width="2"/>')
    b.append(f'<path d="M1 17 a16 16 0 0 1 16 -16 H{W - 17} a16 16 0 0 1 16 16 V44 H1 Z" fill="{t["bar"]}"/>')
    b.append(f'<line x1="1" y1="44" x2="{W - 1}" y2="44" stroke="{t["border"]}" stroke-width="1.5"/>')
    b.append("".join(f'<circle cx="{cx}" cy="23" r="6.5" fill="{t["dots"]}"/>' for cx in (28, 50, 72)))
    b.append(f'<text x="{W / 2}" y="28" text-anchor="middle" style="font:500 14px {MONO};fill:{t["muted"]}">stack.yaml — nvim</text>')

    # prompt
    px = 48
    b.append(f'<text x="{px}" y="84" style="font:600 17px {MONO};fill:{t["accent"]}">~/samehel</text>')
    b.append(f'<text x="{px + 9 * CW + 10:.1f}" y="84" style="font:700 17px {MONO};fill:{t["fg"]}">❯</text>')
    m, tm = typer(px + 9 * CW + 32, 84, [("nvim ~/.config/stack.yaml", t["fg"], False)], 0.3, cps=30)
    b.append(m)
    open_at = tm + 0.25

    # editor body
    gut_x, code_x = 76, 104
    edit_top = 104
    b.append(f'<g class="fade" style="animation-delay:{open_at:.2f}s">'
             f'<line x1="32" y1="{edit_top}" x2="{W - 32}" y2="{edit_top}" stroke="{t["edge"]}" stroke-width="1.5"/></g>')
    lines = []  # (y, kind, payload)
    y = edit_top + 36
    lines.append((y, "text", [("# ~/.config/stack.yaml · 27 tools, 4 groups", t["muted"], True)])); y += 34
    lines.append((y, "text", [("focus", t["accent"], False), (": ", t["fg"], False), ("ai_ml", t["fg"], False),
                              ("        # Senior AI Architect", t["muted"], True)])); y += 30
    lines.append((y, "blank", None)); y += 34
    for g in GROUPS:
        lines.append((y, "group", g)); y += 62
    tcur = open_at + 0.2
    chip_h = 42
    cursor_xy = None
    for ln, (ly, kind, payload) in enumerate(lines, start=1):
        b.append(f'<text x="{gut_x}" y="{ly}" text-anchor="end" class="fade" style="animation-delay:{tcur:.2f}s;'
                 f'font:500 15px {MONO};fill:{t["muted"]};opacity:.55">{ln}</text>')
        if kind == "text":
            m, tcur = typer(code_x, ly, payload, tcur)
            b.append(m)
            tcur += 0.1
        elif kind == "group":
            key, focus, items = payload
            kcol = t["accent"]
            m, tcur = typer(code_x, ly, [(key, kcol, False), (":", t["fg"], False)], tcur)
            b.append(m)
            cx = code_x + 11 * CW
            cy = ly - chip_h / 2 - 6
            for i, (name, slug) in enumerate(items):
                w = chip_w(name)
                at = tcur + 0.05 + i * 0.07
                if focus:
                    box = (f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{w:.1f}" height="{chip_h}" rx="9" fill="{t["accent"]}" '
                           f'fill-opacity=".1" stroke="{t["accent"]}" stroke-opacity=".55" stroke-width="1.5"/>')
                    icol = t["accent"]
                else:
                    box = (f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{w:.1f}" height="{chip_h}" rx="9" fill="{t["bar"]}" '
                           f'stroke="{t["border"]}" stroke-width="1.5"/>')
                    icol = t["muted"]
                b.append(f'<g class="pop" style="animation-delay:{at:.2f}s">{box}'
                         f'<g transform="translate({cx + 13:.1f} {cy + 10:.1f}) scale(.9167)">{icon(slug, icol)}</g>'
                         f'<text x="{cx + 44:.1f}" y="{cy + 27:.1f}" style="font:600 15px {SANS};fill:{t["fg"]}">{esc(name)}</text></g>')
                cx += w + 8
            if focus:
                b.append(f'<g class="fade" style="animation-delay:{tcur + 0.6:.2f}s"><text x="{cx + 8:.1f}" y="{ly}" '
                         f'style="font:italic 500 16px {MONO};fill:{t["accent"]}"># focus</text></g>')
            tcur += 0.05 + len(items) * 0.07 + 0.15
            cursor_xy = (cx + 4, cy + 8)

    end_at = tcur
    # status line
    sy = y - 16
    b.append(f'<g class="fade" style="animation-delay:{open_at:.2f}s">'
             f'<rect x="32" y="{sy}" width="{W - 64}" height="32" rx="6" fill="{t["bar"]}" stroke="{t["border"]}" stroke-width="1"/>'
             f'<rect x="32" y="{sy}" width="104" height="32" rx="6" fill="{t["accent"]}"/>'
             f'<text x="84" y="{sy + 21}" text-anchor="middle" class="ins" style="font:800 14px {MONO};fill:{t["panel"]};'
             f'animation-duration:{end_at - open_at:.2f}s;animation-delay:{open_at:.2f}s">INSERT</text>'
             f'<text x="84" y="{sy + 21}" text-anchor="middle" class="nor" style="font:800 14px {MONO};fill:{t["panel"]};'
             f'animation-duration:{end_at - open_at:.2f}s;animation-delay:{open_at:.2f}s">NORMAL</text>'
             f'<text x="152" y="{sy + 21}" style="font:600 14px {MONO};fill:{t["fg"]}">stack.yaml</text>'
             f'<text x="{W - 48}" y="{sy + 21}" text-anchor="end" style="font:500 14px {MONO};fill:{t["muted"]}">'
             f'yaml · utf-8 · 27 tools · Ln {len(lines)}, Col 1</text></g>')
    m, wq_end = typer(36, sy + 64, [(":wq", t["fg"], False)], end_at + 0.5, cps=8)
    b.append(m)
    b.append(f'<g class="fade" style="animation-delay:{wq_end + 0.2:.2f}s"><text x="{36 + 4 * CW:.1f}" y="{sy + 64}" '
             f'style="font:500 16px {MONO};fill:{t["muted"]}">"stack.yaml" {len(lines)}L written</text></g>')
    if cursor_xy:
        b.append(f'<rect x="{cursor_xy[0]:.1f}" y="{cursor_xy[1]:.1f}" width="11" height="24" class="cur" '
                 f'style="animation-delay:{end_at:.2f}s,{end_at:.2f}s"/>')

    css = f"""
.cover{{fill:{t["panel"]};transform-box:fill-box;transform-origin:100% 50%;transform:scaleX(0)}}
@keyframes wipe{{from{{transform:scaleX(1)}}to{{transform:scaleX(0)}}}}
.fade{{animation:fade .5s ease-out both}}
@keyframes fade{{from{{opacity:0}}}}
.pop{{transform-box:fill-box;transform-origin:50% 50%;animation:pop .45s cubic-bezier(.2,1.4,.4,1) both}}
@keyframes pop{{from{{opacity:0;transform:translateY(6px) scale(.92)}}}}
.ins{{opacity:0;animation-name:on;animation-timing-function:linear;animation-fill-mode:backwards}}
.nor{{animation-name:off;animation-timing-function:linear;animation-fill-mode:backwards}}
@keyframes on{{from,to{{opacity:1}}}}
@keyframes off{{from,to{{opacity:0}}}}
.cur{{fill:{t["accent"]};animation-name:hide,blink;animation-duration:.01s,1.1s;animation-timing-function:step-end;animation-iteration-count:1,infinite;animation-fill-mode:backwards,none}}
@keyframes hide{{from,to{{opacity:0}}}}
@keyframes blink{{50%{{opacity:0}}}}
{REDUCED}"""
    flat = "; ".join(f"{k}: " + ", ".join(n for n, _ in items) for k, _, items in GROUPS)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">
<title id="t">Skills: stack.yaml</title>
<desc id="d">{esc(flat)}</desc>
<style>{css}</style>
{"".join(b)}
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
