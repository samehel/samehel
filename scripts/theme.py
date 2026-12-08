"""Shared palette and type for every generated README SVG."""

MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"

THEMES = {
    "dark": dict(bg="#0D1117", panel="#0D1117", border="#30363D", bar="#161B22",
                 fg="#E6EDF3", muted="#8B949E", accent="#00D9FF", accent2="#7C3AED",
                 edge="#21262D", ok="#3FB950", bad="#F85149",
                 cats=["#00D9FF", "#8B5CF6", "#F472B6", "#FBBF24", "#34D399", "#FB923C"], other="#6E7681"),
    "light": dict(bg="#FFFFFF", panel="#FFFFFF", border="#D0D7DE", bar="#F6F8FA",
                  fg="#1F2328", muted="#57606A", accent="#0891B2", accent2="#6D28D9",
                  edge="#D8DEE4", ok="#1A7F37", bad="#CF222E",
                  cats=["#0891B2", "#7C3AED", "#DB2777", "#D97706", "#059669", "#EA580C"], other="#8C959F"),
}

# Base (non-animated) state of every element is its final state, so this is safe.
REDUCED = "@media (prefers-reduced-motion: reduce){*{animation:none!important}}"
