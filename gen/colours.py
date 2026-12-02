"""The scheme files (the shell's spectra-org/shell/crates/core/schemes*.json) as CSS variables:
the only colours in the site. A scheme's roles become `--kebab-case` variables."""

import json
import os
import re

# The default dark and light schemes first (the header's Dark and Light); others follow by name.
FIRST = ["catppuccin-macchiato", "catppuccin-latte"]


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
