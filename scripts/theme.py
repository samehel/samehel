"""Shared palette and type for every generated README SVG.

"Violet on zinc": neutral zinc greys carry the layout, a single violet carries all
emphasis. Hierarchy comes from violet tints and opacity, never from a second hue.
"""

MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"

THEMES = {
    "dark": dict(bg="#09090B", panel="#09090B", border="#27272A", bar="#111113",
                 fg="#FAFAFA", muted="#A1A1AA", accent="#A78BFA", accent_hi="#C4B5FD",
                 edge="#1C1C1F", dots="#3F3F46", ok="#4ADE80", bad="#F87171",
                 cats=["#DDD6FE", "#C4B5FD", "#A78BFA", "#8B5CF6", "#7C3AED", "#6D28D9"],
                 other="#3F3F46"),
    "light": dict(bg="#FFFFFF", panel="#FFFFFF", border="#E4E4E7", bar="#FAFAFA",
                  fg="#18181B", muted="#71717A", accent="#7C3AED", accent_hi="#5B21B6",
                  edge="#EDEDF0", dots="#D4D4D8", ok="#16A34A", bad="#DC2626",
                  cats=["#4C1D95", "#5B21B6", "#6D28D9", "#7C3AED", "#8B5CF6", "#A78BFA"],
                  other="#D4D4D8"),
}

# Theme-neutral violet for assets shown on both GitHub themes (divider, footer).
VIOLET = "#8B5CF6"
NEUTRAL = "#A1A1AA"

# Base (non-animated) state of every element is its final state, so this is safe.
REDUCED = "@media (prefers-reduced-motion: reduce){*{animation:none!important}}"
