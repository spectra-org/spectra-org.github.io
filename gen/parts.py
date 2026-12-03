"""A page's parts (a section with one 16:9 picture): the pictures stacked as
views, and every visual setting of the part as chips beside it, each chip a
picture of its value (chips.py checks it). Chips of different settings
combine in the "Your changes" block (static/js/settings.js)."""

import schema
from units import shot_id

# Footprints a value's chip may carry on an app's page (`area` in pictures.toml,
# drawn by sass/configure/_footprints.scss): where on the desk a place puts the
# app, or how a window is laid out.
AREAS = {"full", "center", "edge", "side", "corner",
         "nav-side", "nav-rail", "nav-top", "nav-bottom", "now-panel", "now-bar", "now-both",
         "day", "week", "month", "agenda", "year", "plain"}


def chip_values(entry, shots):
    """The values a setting's chips offer: the schema's (an enum, or a bool's
    two), then any value only a picture names."""
    vals = [v["value"] for v in entry["values"]]
    if not vals and entry["type"] == "bool":
        vals = [True, False]
    for s in shots:
        if "value" in s and s["value"] not in vals:
            vals.append(s["value"])
    return vals


def doc_of(entry, value):
    for v in (entry or {}).get("values", []):
        if v["value"] == value:
            return v["doc"]
    return None


def label(v):
    return v if isinstance(v, str) else schema.toml(v)


def part_of(out, c):
    title = c.get("part", c["title"])
    p = next((p for p in out if p["title"] == title), None)
    if p is None:
        p = {"title": title, "icon": c.get("icon", "image"), "views": [], "knobs": []}
        out.append(p)
    return p


def parts(unit, by_key):
    """[{title, icon, views, knobs, view (the first shown), lines}] in the
    order of pictures.toml's cards; a card's `part` names its part."""
    out = []
    for c in unit["cards"]:
        p = part_of(out, c)
        entry = by_key.get(c.get("setting", ""))
        shots = c.get("shot", [])
        first = len(p["views"])
        for s in shots:
            p["views"].append({
                "id": shot_id(s["shot"], s.get("style", "filled")),
                "alt": f"{c['title']}: {s.get('value', s.get('label', ''))}",
                "caption": s.get("caption") or doc_of(entry, s.get("value")) or c.get("note", ""),
                "motion": shot_id(c["motion"]) if c.get("motion") else None,
                "motion_class": "m-" + str(s.get("value", s.get("label", ""))).lower(),
            })
        if "view" not in p and shots:
            default = entry["default_raw"] if entry else None
            at = next((i for i, s in enumerate(shots) if entry and s.get("value") == default), 0)
            p["view"] = first + at
        if not entry:
            continue
        by_value = {schema.toml(s["value"]): first + i for i, s in enumerate(shots) if "value" in s}
        areas = {schema.toml(s["value"]): s["area"] for s in shots if "value" in s and s.get("area")}
        vals = chip_values(entry, shots)
        p["knobs"].append({
            "title": c["title"],
            "key": entry["key"],
            "doc": entry["doc"],
            "header": entry["header"],
            "name": entry["name"],
            "nix": entry["nix"],
            "chips": [{
                "label": label(v),
                "toml": schema.toml(v),
                "nix": schema.nix(v),
                "default": v == entry["default_raw"],
                "view": by_value.get(schema.toml(v), -1),
                "area": areas.get(schema.toml(v)),
            } for v in vals],
            # The stepper's start (an app's page): the default, as "n of N".
            "at": next((i + 1 for i, v in enumerate(vals) if v == entry["default_raw"]), 1),
        })
    for p in out:
        p.setdefault("view", 0)
        p["lines"] = block_lines(p["knobs"])
    return out


def block_lines(knobs):
    """The most lines the "Your changes" block can need (every setting of the
    part changed at once): its height is reserved, so it never grows."""
    heads = {k["header"] for k in knobs}
    toml = len(knobs) + sum(1 for h in heads if h) + max(len(heads) - 1, 0)
    return max(toml, len(knobs), 1)


def keys(unit):
    """The settings the parts show as chips (`section.key`)."""
    return {c["setting"] for c in unit["cards"] if c.get("setting")}
