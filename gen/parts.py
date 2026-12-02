"""A page's parts (a section with one 16:9 picture): the pictures stacked as
views, and every visual setting of the part as chips beside it. Chips of
different settings combine; a chip with a picture switches the view, one
without only changes the "Your changes" block (static/js/settings.js)."""

import schema
from units import shot_id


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
        p["knobs"].append({
            "title": c["title"],
            "key": entry["key"],
            "doc": entry["doc"],
            "header": entry["header"],
            "name": entry["name"],
            "nix": entry["nix"],
            "pictured": bool(shots),
            "chips": [{
                "label": label(v),
                "toml": schema.toml(v),
                "nix": schema.nix(v),
                "default": v == entry["default_raw"],
                "view": by_value.get(schema.toml(v), -1),
            } for v in chip_values(entry, shots)],
        })
    for p in out:
        p.setdefault("view", 0)
        p["lines"] = block_lines(p["knobs"])
        p["pictured"] = any(k["pictured"] for k in p["knobs"])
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
