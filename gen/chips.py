"""The chips check: a chip must change the picture. Every value of a setting
card has its own picture; two values' pictures differ in at least MIN_SHARE
of their pixels by more than FUZZ (ImageMagick `compare`), in every scheme.
Exceptions, said in pictures.toml: a value that shows as another one here
(`like = "<value>"`, e.g. "auto"), and a motion card (its values differ in
the CSS motion, not the still)."""

import itertools
import os
import shutil
import subprocess

import modes
import schema
from units import shot_id

# Share of pixels that must differ, in percent, and by how much each.
MIN_SHARE = 0.01
FUZZ = "4%"


def structure(c, entry, where):
    """Errors that need no pixels: a card's values and their pictures."""
    errors = []
    shots = c.get("shot", [])
    if not shots:
        errors.append(f"{where}: a setting's chips must change the picture: one `shot` per value, or move the setting to a [[group]]")
        return errors
    named = {schema.toml(s["value"]) for s in shots if "value" in s}
    vals = [v["value"] for v in entry["values"]] or ([True, False] if entry["type"] == "bool" else [])
    for v in vals:
        if schema.toml(v) not in named:
            errors.append(f"{where}: no picture for the value {schema.toml(v)}")
    for s in shots:
        like = s.get("like")
        if like is not None and schema.toml(like) not in named:
            errors.append(f"{where}: {schema.toml(s['value'])} is `like` {schema.toml(like)}, which has no picture")
    return errors


def pairs(c):
    """(value a, value b, shot a, shot b) of the card's values that must look different."""
    if c.get("motion"):
        return []
    shots = [s for s in c.get("shot", []) if "value" in s]
    out = []
    for a, b in itertools.combinations(shots, 2):
        if a.get("like") == b["value"] or b.get("like") == a["value"]:
            continue
        out.append((schema.toml(a["value"]), schema.toml(b["value"]),
                    shot_id(a["shot"], a.get("style", "filled")), shot_id(b["shot"], b.get("style", "filled"))))
    return out


def share(a, b):
    """Percent of pixels of two same-sized PNGs that differ by more than FUZZ."""
    r = subprocess.run(["magick", "compare", "-metric", "AE", "-fuzz", FUZZ, a, b, "null:"],
                       capture_output=True, text=True)
    out = (r.stderr or r.stdout).split()
    if r.returncode > 1 or not out:
        raise RuntimeError(f"compare {a} {b}: {r.stderr.strip()}")
    w, h = size(a)
    return 100 * float(out[0]) / (w * h)


def size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")


def compare(us, gallery, schemes, switch=None):
    """Errors for values whose pictures are (nearly) the same, in any scheme;
    also for two states of the mode switch (modes.py)."""
    if shutil.which("magick") is None:
        return ["the chips check needs ImageMagick (`magick`) on PATH"]
    checks = [(f"{u['name']}/pictures.toml: {c['setting']}", pairs(c)) for u in us for c in u["cards"] if c.get("setting")]
    if switch:
        checks.append((f"{switch['unit']}/pictures.toml: [modes]", modes.pairs(switch)))
    errors = []
    for where, ps in checks:
        for va, vb, a, b in ps:
            if a == b:
                errors.append(f"{where}: {va} and {vb} show the same picture {a} (a value that shows as another says `like`)")
                continue
            for s in schemes:
                pa, pb = (os.path.join(gallery, s, i + ".png") for i in (a, b))
                if not (os.path.isfile(pa) and os.path.isfile(pb)):
                    continue  # reported as a missing picture
                if size(pa) != size(pb):
                    continue  # different pictures, and the 16:9 check covers the box
                d = share(pa, pb)
                if d < MIN_SHARE:
                    errors.append(f"{where}: {va} ({a}) and {vb} ({b}) look the same in {s}: {d:.4f}% of pixels differ (< {MIN_SHARE}%)")
    return errors
