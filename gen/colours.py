"""Scheme files as CSS variables: the only colours in the site. The site's own
palette (`schemes/`, neutral greys and one Spectra accent) colours the pages;
the shell's scheme files (spectra-org/shell/crates/core/schemes) name the
pictures' folders (the gallery renders the shell in its own default scheme).
A scheme's roles become `--kebab-case` variables."""

import json
import os
import re

# The default dark and light schemes first (the header's Dark and Light, the
# pictures' folders); others follow by name.
FIRST = ["neutral-dark", "neutral-light", "catppuccin-macchiato", "catppuccin-latte"]

# Text roles on the roles they sit on; each pair needs WCAG AA (4.5:1).
CONTRAST = [("onSurface", "surface"), ("onSurface", "surfaceContainerLowest"),
            ("onSurfaceVariant", "surfaceContainer"), ("onSurfaceVariant", "surfaceContainerLowest"),
            ("onPrimary", "primary"), ("onPrimaryContainer", "primaryContainer"),
            ("onSecondaryContainer", "secondaryContainer"), ("primary", "surfaceContainerLowest")]


def kebab(k):
    return re.sub(r"([A-Z])", lambda m: "-" + m.group(1).lower(), k)


def load(dir):
    out = []
    for f in sorted(os.listdir(dir)):
        if f.endswith(".json"):
            with open(os.path.join(dir, f)) as fh:
                s = json.load(fh)
            mode = s.pop("mode", "dark")
            out.append({"name": f[:-5], "mode": mode, "colours": s})
    rank = {n: i for i, n in enumerate(FIRST)}
    return sorted(out, key=lambda s: (rank.get(s["name"], len(FIRST)), s["name"]))


def block(s):
    body = "".join(f"  --{kebab(k)}: {v};\n" for k, v in sorted(s["colours"].items()))
    return body + f"  color-scheme: {s['mode']};\n"


def scss(schemes):
    dark = next(s for s in schemes if s["mode"] == "dark")
    light = next((s for s in schemes if s["mode"] == "light"), dark)
    out = ["// Generated from the scheme files by gen/colours.py: never edit.\n"]
    out.append(f":root,\n:root[data-scheme=\"{dark['name']}\"] {{\n{block(dark)}}}\n")
    out.append(f"@media (prefers-color-scheme: light) {{\n  :root:not([data-scheme]) {{\n{block(light)}  }}\n}}\n")
    for s in schemes:
        if s is not dark:
            out.append(f":root[data-scheme=\"{s['name']}\"] {{\n{block(s)}}}\n")
    return "\n".join(out)


def luminance(hex_colour):
    def ch(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (int(hex_colour.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(s):
    """Errors for the site palette's text roles below 4.5:1 on their surfaces."""
    out = []
    c = s["colours"]
    for fg, bg in CONTRAST:
        a, b = sorted((luminance(c[fg]), luminance(c[bg])), reverse=True)
        ratio = (a + 0.05) / (b + 0.05)
        if ratio < 4.5:
            out.append(f"schemes/{s['name']}.json: {fg} on {bg} is {ratio:.2f}:1 (needs 4.5:1)")
    return out
