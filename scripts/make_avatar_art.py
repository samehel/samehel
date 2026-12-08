"""One-off: turn the avatar images into ASCII / halftone data (scripts/avatar_art.json).

Usage: python scripts/make_avatar_art.py <logo.png> <memoji.jpg>
Needs Pillow locally; the daily build only reads the JSON, so CI needs nothing extra.
Each cell gets a colour class: "hi" (near-white), "ac" (saturated violet), "lo" (dim).
"""
import json
import sys
from pathlib import Path

from PIL import Image

RAMP = " .:-=+*#%@"


# Square crops (left, top, right, bottom) that frame the subject in each source image.
CROPS = {"logo": (92, 92, 368, 368), "memoji": (52, 62, 428, 438)}


def load(path, size, crop=None):
    im = Image.open(path).convert("RGB")
    if crop:
        im = im.crop(crop)
    return im.resize((size, size), Image.LANCZOS)


def classify(rgb, logo):
    r, g, b = (c / 255 for c in rgb)
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    mx, mn = max(r, g, b), min(r, g, b)
    sat = (mx - mn) / mx if mx else 0
    if logo:
        if lum > 0.6 and sat < 0.35:
            return lum, "hi"
        if sat > 0.35 and mx > 0.72:          # the </> brackets, not the background glow
            return max(lum, mx * 0.8), "ac"
        return lum, "lo"
    if lum > 0.55:
        return lum, "hi"
    if lum > 0.28:
        return lum, "ac"
    return lum, "lo"


def inside(x, y, n):
    c = (n - 1) / 2
    return (x - c) ** 2 + (y - c) ** 2 <= (n / 2 - 0.5) ** 2


def ascii_art(path, cols, rows, logo):
    im = Image.open(path).convert("RGB").crop(CROPS["logo"]).resize((cols, rows), Image.LANCZOS)
    out = []
    for y in range(rows):
        row = []
        for x in range(cols):
            # circle mask in cell space (cells are twice as tall as wide)
            if ((x - (cols - 1) / 2) / (cols / 2)) ** 2 + ((y - (rows - 1) / 2) / (rows / 2)) ** 2 > 0.96:
                row.append([" ", "lo"])
                continue
            lum, cls = classify(im.getpixel((x, y)), logo)
            v = min(1, lum ** 0.75 * 1.25) if cls != "lo" else min(0.22, lum * 0.9)
            ch = RAMP[min(len(RAMP) - 1, int(v * (len(RAMP) - 1) + 0.35))]
            row.append([ch, cls])
        out.append(row)
    return out


def dots(path, n, logo):
    im = load(path, n, CROPS["logo" if logo else "memoji"])
    out = []
    for y in range(n):
        for x in range(n):
            if not inside(x, y, n):
                continue
            lum, cls = classify(im.getpixel((x, y)), logo)
            r = (lum ** 0.85) * (1.25 if cls == "ac" else 1.0)
            if logo and cls == "lo":
                r = min(r, 0.28)                  # keep the background glow quiet
            if r < 0.12:
                continue
            out.append([x, y, round(min(1, r), 3), cls])
    return {"n": n, "dots": out}


def main():
    logo, memoji = sys.argv[1], sys.argv[2]
    data = {
        "ascii_logo": ascii_art(logo, 52, 26, True),
        "dots_logo": dots(logo, 42, True),
        "dots_memoji": dots(memoji, 48, False),
    }
    out = Path(__file__).parent / "avatar_art.json"
    out.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    print(out, out.stat().st_size, "bytes")
    for row in data["ascii_logo"]:
        print("".join(c for c, _ in row))


if __name__ == "__main__":
    main()
