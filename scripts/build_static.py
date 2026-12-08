"""Generate the animated SVG assets for the samehel GitHub profile README.

Usage: python scripts/build_static.py assets

Rules: no script, no foreignObject, no remote fonts. CSS animations only, and every
element's *base* (non-animated) state is the final, fully revealed state so the image
reads correctly with prefers-reduced-motion or when a renderer ignores animation.
"""
import sys
from pathlib import Path

from theme import MONO, SANS, THEMES, REDUCED


def hero(t):
    W, H = 1200, 360
    x0 = 64
    # --- neural network motif -------------------------------------------------
    layers_x = [770, 870, 970, 1070]
    counts = [3, 4, 4, 2]
    ymid, gap = 212, 52
    layers = []
    for lx, n in zip(layers_x, counts):
        ys = [ymid + (i - (n - 1) / 2) * gap for i in range(n)]
        layers.append([(lx, y) for y in ys])

    edges, pulses = [], []
    k = 0
    for a, b in zip(layers, layers[1:]):
        for (x1, y1) in a:
            for (x2, y2) in b:
                d = f"M{x1} {y1} L{x2} {y2}"
                edges.append(f'<path d="{d}" class="e"/>')
                delay = 1.6 + (k * 0.37) % 2.8
                dur = 2.2 + (k % 3) * 0.35
                pulses.append(
                    f'<path d="{d}" pathLength="100" class="p" '
                    f'style="animation-delay:{delay:.2f}s;animation-duration:{dur:.2f}s"/>')
                k += 1

    nodes = []
    j = 0
    for li, layer in enumerate(layers):
        for (x, y) in layer:
            d_in = 0.3 + j * 0.08
            d_pulse = 2.0 + (j * 0.45) % 2.4
            hot = li == len(layers) - 1
            nodes.append(
                f'<g class="n" style="animation-delay:{d_in:.2f}s">'
                f'<circle cx="{x}" cy="{y}" r="15" class="halo" style="animation-delay:{d_pulse:.2f}s"/>'
                f'<circle cx="{x}" cy="{y}" r="8" class="node{" hot" if hot else ""}"/>'
                f'<circle cx="{x}" cy="{y}" r="3" class="core" style="animation-delay:{d_pulse:.2f}s"/>'
                f'</g>')
            j += 1

    in_labels = ["prompt", "context", "tools"]
    out_labels = ["agent", "service"]
    labels = []
    for (x, y), s in zip(layers[0], in_labels):
        labels.append(f'<text x="{x - 22}" y="{y + 5}" text-anchor="end" class="lbl">{s}</text>')
    for (x, y), s in zip(layers[-1], out_labels):
        labels.append(f'<text x="{x + 22}" y="{y + 5}" class="lbl">{s}</text>')

    # --- left column text ----------------------------------------------------
    whoami = "$ whoami"
    role = "SENIOR AI ARCHITECT"
    cw_prompt, cw_role = 13.2, 19.0  # per-char advance enforced with textLength
    prompt_w = len(whoami) * cw_prompt
    role_w = len(role) * cw_role
    name_w = 590
    role_x = x0 + 34

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">
<title id="t">Sameh Elwakeel, Senior AI Architect</title>
<desc id="d">Animated terminal banner: Sameh Elwakeel, Senior AI Architect. Ontario, Canada and Cairo, Egypt. A small neural network routes prompt, context and tools into agents and services.</desc>
<style>
.e{{stroke:{t["edge"]};stroke-width:1.5;fill:none}}
.p{{stroke:{t["accent"]};stroke-width:2.5;fill:none;stroke-linecap:round;stroke-dasharray:9 120;stroke-dashoffset:-110;animation:flow 2.4s linear infinite both}}
@keyframes flow{{from{{stroke-dashoffset:9}}to{{stroke-dashoffset:-110}}}}
.n{{animation:pop .5s ease-out both}}
@keyframes pop{{from{{opacity:0}}to{{opacity:1}}}}
.node{{fill:{t["panel"]};stroke:{t["accent"]};stroke-width:2}}
.node.hot{{stroke:{t["accent2"]};stroke-width:2.5}}
.core{{fill:{t["accent"]};animation:glow 2.4s ease-in-out infinite}}
@keyframes glow{{0%,100%{{opacity:.35}}50%{{opacity:1}}}}
.halo{{fill:none;stroke:{t["accent"]};stroke-width:1.5;opacity:0;transform-box:fill-box;transform-origin:center;animation:ring 2.4s ease-out infinite}}
@keyframes ring{{0%{{opacity:.55;transform:scale(.55)}}80%,100%{{opacity:0;transform:scale(1.35)}}}}
.lbl{{font:500 15px {MONO};fill:{t["muted"]}}}
.cover{{fill:{t["panel"]};transform-box:fill-box;transform-origin:100% 50%;transform:scaleX(0)}}
.c1{{animation:wipe .7s steps({len(whoami)},end) .2s both}}
.c2{{animation:wipe 1s cubic-bezier(.65,0,.35,1) 1s both}}
.c3{{animation:wipe 1.2s steps({len(role)},end) 2.1s both}}
@keyframes wipe{{from{{transform:scaleX(1)}}to{{transform:scaleX(0)}}}}
.scan{{fill:{t["accent"]};opacity:0;animation:scan 1s cubic-bezier(.65,0,.35,1) 1s both}}
@keyframes scan{{0%{{opacity:1;transform:translateX(0)}}92%{{opacity:1}}100%{{opacity:0;transform:translateX({name_w}px)}}}}
.cur{{fill:{t["accent"]};transform:translateX({role_w:.1f}px);animation:typecur 1.2s steps({len(role)},end) 2.1s both,blink 1.1s step-end 3.3s infinite}}
@keyframes typecur{{from{{transform:translateX(0)}}to{{transform:translateX({role_w:.1f}px)}}}}
@keyframes blink{{50%{{opacity:0}}}}
.rise{{animation:rise .8s ease-out both}}
@keyframes rise{{from{{opacity:0;transform:translateY(8px)}}to{{opacity:1;transform:none}}}}
.live{{animation:glow 1.6s ease-in-out infinite}}
{REDUCED}
</style>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="{t["panel"]}" stroke="{t["border"]}" stroke-width="2"/>
<path d="M1 17 a16 16 0 0 1 16 -16 H{W - 17} a16 16 0 0 1 16 16 V44 H1 Z" fill="{t["bar"]}"/>
<line x1="1" y1="44" x2="{W - 1}" y2="44" stroke="{t["border"]}" stroke-width="1.5"/>
<circle cx="28" cy="23" r="6.5" fill="#FF5F57"/><circle cx="50" cy="23" r="6.5" fill="#FEBC2E"/><circle cx="72" cy="23" r="6.5" fill="#28C840"/>
<text x="{W / 2}" y="28" text-anchor="middle" style="font:500 14px {MONO};fill:{t["muted"]}">samehel@dev: ~/profile</text>
<g class="live"><circle cx="{W - 120}" cy="23" r="4.5" fill="{t["ok"]}"/></g>
<text x="{W - 108}" y="28" style="font:600 13px {MONO};fill:{t["muted"]}">ONLINE</text>

<text x="{x0}" y="104" textLength="{prompt_w:.1f}" style="font:500 22px {MONO};fill:{t["accent"]}">{whoami}</text>
<rect x="{x0 - 2}" y="82" width="{prompt_w + 6:.1f}" height="30" class="cover c1"/>

<text x="{x0}" y="176" textLength="{name_w}" style="font:800 64px {SANS};fill:{t["fg"]};letter-spacing:1px">SAMEH ELWAKEEL</text>
<rect x="{x0 - 4}" y="118" width="{name_w + 12}" height="76" class="cover c2"/>
<rect x="{x0 - 4}" y="118" width="4" height="76" rx="2" class="scan"/>

<text x="{x0}" y="232" style="font:700 30px {MONO};fill:{t["muted"]}">&gt;</text>
<text x="{role_x}" y="232" textLength="{role_w:.1f}" style="font:700 30px {MONO};fill:{t["accent"]}">{role}</text>
<rect x="{role_x - 2}" y="204" width="{role_w + 6:.1f}" height="38" class="cover c3"/>
<rect x="{role_x + 4}" y="206" width="15" height="32" class="cur"/>

<g class="rise" style="animation-delay:3.3s">
<text x="{x0}" y="282" style="font:500 19px {SANS};fill:{t["fg"]}">AI microservices · LLM integrations · Agents · Full-stack systems</text>
</g>
<g class="rise" style="animation-delay:3.6s">
<text x="{x0}" y="318" style="font:500 16px {MONO};fill:{t["muted"]}">Ontario, Canada  ·  Cairo, Egypt  ·  samehel.dev</text>
</g>

<g>{"".join(edges)}</g>
<g>{"".join(pulses)}</g>
<g>{"".join(nodes)}</g>
<g class="rise" style="animation-delay:1.4s">{"".join(labels)}</g>
</svg>
'''


def timeline(t):
    W, H = 1200, 340
    xs = [150, 450, 750, 1050]
    y = 150
    steps = [
        ("JUN 2026", "Full Stack Engineer", "Joined the team"),
        ("JUL 2026", "Full-time", "Probation passed"),
        ("2026", "AI Engineer", "Moved to the AI track"),
        ("OCT 2026", "Senior AI Architect", "Promoted · current role"),
    ]
    total = 3.0
    start = 0.4
    span = xs[-1] - xs[0]
    parts = []
    for i, (x, (date, role, sub)) in enumerate(zip(xs, steps)):
        at = start + total * (x - xs[0]) / span
        last = i == len(xs) - 1
        parts.append(f'''<g class="ms" style="animation-delay:{at:.2f}s">
<circle cx="{x}" cy="{y}" r="15" class="dot{" now" if last else ""}"/>
<circle cx="{x}" cy="{y}" r="6" class="pip{" now" if last else ""}"/>
</g>
<g class="lab" style="animation-delay:{at + .1:.2f}s">
<text x="{x}" y="{y - 36}" text-anchor="middle" class="date{" now" if last else ""}">{date}</text>
<text x="{x}" y="{y + 52}" text-anchor="middle" class="role{" now" if last else ""}">{role}</text>
<text x="{x}" y="{y + 80}" text-anchor="middle" class="sub">{sub}</text>
</g>''')
    end_at = start + total
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">
<title id="t">Career timeline at a generative AI startup</title>
<desc id="d">Generative AI startup for marketing and communications teams, remote, June 2026 to present. Joined as Full Stack Engineer in June 2026, full-time from July 2026 after passing probation, moved to AI Engineer, promoted to Senior AI Architect in October 2026.</desc>
<style>
.rail{{stroke:{t["edge"]};stroke-width:4;stroke-linecap:round}}
.prog{{stroke:url(#g);stroke-width:4;stroke-linecap:round;stroke-dasharray:{span};stroke-dashoffset:0;animation:draw {total}s cubic-bezier(.4,0,.2,1) {start}s both}}
@keyframes draw{{from{{stroke-dashoffset:{span}}}to{{stroke-dashoffset:0}}}}
.ms,.lab{{animation:in .5s ease-out both}}
@keyframes in{{from{{opacity:.15}}to{{opacity:1}}}}
.dot{{fill:{t["panel"]};stroke:{t["accent"]};stroke-width:3}}
.dot.now{{stroke:{t["accent2"]}}}
.pip{{fill:{t["accent"]}}}
.pip.now{{fill:{t["accent2"]}}}
.halo{{fill:none;stroke:{t["accent2"]};stroke-width:2;transform-box:fill-box;transform-origin:center;opacity:0;animation:ring 2.2s ease-out {end_at + .3:.2f}s infinite}}
@keyframes ring{{0%{{opacity:.7;transform:scale(.6)}}80%,100%{{opacity:0;transform:scale(1.7)}}}}
.date{{font:700 17px {MONO};fill:{t["accent"]};letter-spacing:1px}}
.date.now{{fill:{t["accent2"]}}}
.role{{font:700 23px {SANS};fill:{t["fg"]}}}
.sub{{font:500 17px {SANS};fill:{t["muted"]}}}
.head{{font:700 16px {MONO};fill:{t["muted"]};letter-spacing:1.5px}}
.live{{animation:blink 1.6s ease-in-out infinite}}
@keyframes blink{{0%,100%{{opacity:.35}}50%{{opacity:1}}}}
.foot{{font:500 18px {SANS};fill:{t["fg"]};animation:in .8s ease-out {end_at:.2f}s both}}
{REDUCED}
</style>
<defs><linearGradient id="g" x1="{xs[0]}" y1="0" x2="{xs[-1]}" y2="0" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="{t["accent"]}"/><stop offset="1" stop-color="{t["accent2"]}"/></linearGradient></defs>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="{t["panel"]}" stroke="{t["border"]}" stroke-width="2"/>
<text x="48" y="48" class="head">GENERATIVE AI STARTUP · MARKETING &amp; COMMS TEAMS</text>
<g class="live"><circle cx="{W - 298}" cy="42" r="5" fill="{t["ok"]}"/></g>
<text x="{W - 48}" y="48" text-anchor="end" class="head">REMOTE · JUN 2026 — NOW</text>
<line x1="{xs[0]}" y1="{y}" x2="{xs[-1]}" y2="{y}" class="rail"/>
<line x1="{xs[0]}" y1="{y}" x2="{xs[-1]}" y2="{y}" class="prog"/>
<circle cx="{xs[-1]}" cy="{y}" r="15" class="halo"/>
{"".join(parts)}
<line x1="48" y1="272" x2="{W - 48}" y2="272" stroke="{t["edge"]}" stroke-width="1.5"/>
<text x="{W / 2}" y="310" text-anchor="middle" class="foot">Designing and delivering AI microservices end to end, LLM integrations included.</text>
</svg>
'''


def divider():
    W, H = 1200, 20
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Section divider">
<title>Section divider</title>
<style>
.sweep{{animation:sweep 4.5s cubic-bezier(.45,0,.55,1) infinite}}
@keyframes sweep{{from{{transform:translateX(-360px)}}to{{transform:translateX({W}px)}}}}
{REDUCED}
</style>
<defs>
<linearGradient id="s" x1="0" x2="1"><stop offset="0" stop-color="#00D9FF" stop-opacity="0"/><stop offset=".5" stop-color="#00C2E0"/><stop offset="1" stop-color="#7C3AED" stop-opacity="0"/></linearGradient>
<clipPath id="c"><rect x="0" y="8" width="{W}" height="4" rx="2"/></clipPath>
</defs>
<rect x="0" y="9" width="{W}" height="2" rx="1" fill="#8B949E" opacity=".25"/>
<g clip-path="url(#c)"><rect class="sweep" x="0" y="8" width="360" height="4" fill="url(#s)"/></g>
<circle cx="{W / 2}" cy="10" r="3.5" fill="#00C2E0"/>
</svg>
'''


def footer():
    W, H = 1200, 150
    # EKG-style signal line
    pts = [(0, 60), (420, 60), (450, 60), (470, 30), (490, 92), (515, 12), (540, 104), (560, 60),
           (640, 60), (660, 48), (680, 60), (760, 60), (1200, 60)]
    d = "M" + " L".join(f"{x} {y}" for x, y in pts)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t">
<title id="t">Building production systems that don't need hand-holding.</title>
<style>
.sig{{fill:none;stroke:url(#g);stroke-width:3;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:100 100;stroke-dashoffset:0;animation:trace 3.6s cubic-bezier(.45,0,.55,1) infinite}}
@keyframes trace{{0%{{stroke-dashoffset:100}}60%{{stroke-dashoffset:0}}100%{{stroke-dashoffset:-100}}}}
.base{{fill:none;stroke:#8B949E;stroke-opacity:.22;stroke-width:2;stroke-linejoin:round}}
.tag{{font:500 19px {MONO};fill:#8B949E}}
.cur{{fill:#00C2E0;animation:blink 1.1s step-end infinite}}
@keyframes blink{{50%{{opacity:0}}}}
{REDUCED}
</style>
<defs><linearGradient id="g" x1="0" x2="{W}" y1="0" y2="0" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#00D9FF" stop-opacity="0"/><stop offset=".45" stop-color="#00C2E0"/><stop offset=".7" stop-color="#7C3AED"/><stop offset="1" stop-color="#7C3AED" stop-opacity="0"/></linearGradient></defs>
<path d="{d}" class="base"/>
<path d="{d}" pathLength="100" class="sig"/>
<text x="{W / 2}" y="132" text-anchor="middle" class="tag">// Building production systems that don't need hand-holding.</text>
</svg>
'''


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    files = {
        "hero-dark.svg": hero(THEMES["dark"]),
        "hero-light.svg": hero(THEMES["light"]),
        "timeline-dark.svg": timeline(THEMES["dark"]),
        "timeline-light.svg": timeline(THEMES["light"]),
        "divider.svg": divider(),
        "footer.svg": footer(),
    }
    for name, svg in files.items():
        (out / name).write_text(svg, encoding="utf-8", newline="\n")
        print(f"{name}: {len(svg.encode()):,} bytes")


if __name__ == "__main__":
    main()
