"""A page's other settings (those no part shows as chips): one line each, grouped
by purpose. pictures.toml's `[[group]]`s name a title and setting keys or
prefixes (`lock.before_sleep`, `notifications.history`); without groups the
lines go by TOML table; whatever no group names lands in "More"."""

import re

import schema

# A group longer than this starts closed (the page's search opens it).
OPEN_UP_TO = 8


def first_sentence(text):
    flat = " ".join(text.split())
    # Not at an abbreviation's dot ("e.g. the card").
    m = re.match(r"(.+?(?<!e\.g)(?<!i\.e)\.)(\s|$)", flat)
    return m.group(1) if m else flat


def matches(qual, pat):
    return qual == pat or qual.startswith(pat + ".")


def line(sec, e, entries):
    qual = f"{sec}.{e['key']}" if sec else e["key"]
    out = {
        "qual": qual,
        "key": e["key"],
        "doc": e["doc"],
        "one": first_sentence(e["doc"]),
        "type": e.get("type", ""),
    }
    if e["kind"] == "group":
        prefix = e["key"] + "."
        return {**out, "default": e["type"], "values": [], "items": [
            {"key": x["key"].removeprefix(prefix), "type": x["type"], "one": first_sentence(x["doc"])}
            for x in entries if x["in_list"] and x["kind"] == "setting" and x["key"].startswith(prefix)],
            "toml": "", "nix": ""}
    known = e["default_raw"] is not None
    value = e["default_toml"] if known else "…"
    return {**out, "default": e["default_toml"] if known else "unset", "items": [],
            "values": [{"value": schema.toml(v["value"]).strip('"'), "doc": v["doc"], "on": v["value"] == e["default_raw"]}
                       for v in e["values"]],
            "documented": any(v["doc"] for v in e["values"]),
            "toml": (e["header"] + "\n" if e["header"] else "") + f"{e['name']} = {value}",
            "nix": f"{e['nix']} = {e['default_nix'] if known else '…'};"}


def lines(groups, shown):
    """Every setting not in a part, and every list or map of tables, as a line."""
    out = []
    for g in groups:
        for e in g["entries"]:
            if e["in_list"]:
                continue
            if e["kind"] == "group" and not e.get("type"):
                continue  # a plain sub-table: its settings are lines of their own
            ln = line(g["section"], e, g["entries"])
            if ln["qual"] not in shown:
                out.append({**ln, "table": e["header"]})
    return out


def grouped(unit, groups, shown):
    ls = lines(groups, shown)
    defined = unit.get("groups", [])
    out = []
    if defined:
        for d in defined:
            pats = d.get("settings", [])
            mine = [x for x in ls if any(matches(x["qual"], p) for p in pats)]
            ls = [x for x in ls if x not in mine]
            if mine:
                out.append({"title": d["title"], "icon": d.get("icon", ""), "lines": mine})
        if ls:
            out.append({"title": "More", "icon": "", "lines": ls})
    else:
        tables = {}
        for x in ls:
            tables.setdefault(x["table"], []).append(x)
        out = [{"title": t or "General", "code": bool(t), "icon": "", "lines": xs} for t, xs in tables.items()]
    for g in out:
        g["open"] = len(g["lines"]) <= OPEN_UP_TO
    return out


def unknown(unit, groups):
    """Patterns in `[[group]]` that name no setting (the check fails on them)."""
    quals = [f"{g['section']}.{e['key']}" if g["section"] else e["key"] for g in groups for e in g["entries"]]
    return [p for d in unit.get("groups", []) for p in d.get("settings", [])
            if not any(matches(q, p) for q in quals)]
