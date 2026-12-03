"""The mode switch (Modes and rules, the Overview): one desk, a segment per
shipped mode and "No mode"; each swaps the picture and lists what the mode
changes. The modes come from the shell's `spectra rules list --json` (the
presets with what the features add at their defaults) and the registry's
docs (`--kinds`); the pictures from a unit's pictures.toml `[modes]`
(`none` and one per shown mode)."""

import json
import os

from units import shot_id

NONE = {"label": "No mode", "icon": "do_not_disturb_off"}


def load(schemas_dir):
    """(reactions, kinds), or None when the shell exports no modes (older tags)."""
    out = []
    for f in ("reactions.json", "reaction-kinds.json"):
        p = os.path.join(schemas_dir, f)
        if not os.path.isfile(p):
            return None
        with open(p) as fh:
            out.append(json.load(fh))
    return tuple(out)


def owner(us):
    """The unit whose pictures.toml names the modes' pictures."""
    return next((u for u in us if u.get("modes")), None)


def refers(cond, name):
    """Whether a condition holds while mode `name` is on (a `{mode = …}` in it)."""
    if isinstance(cond, dict):
        if cond.get("mode") == name:
            return True
        return any(refers(c, name) for v in cond.values() if isinstance(v, list) for c in v)
    return False


def held(name, modes):
    """Every setting a mode holds: its own `set` and that of hidden modes on while it is."""
    m = modes[name]
    out = dict(m.get("set", {}))
    src = dict(m.get("set_sources", {}))
    for h in modes.values():
        if h.get("hidden") and refers(h.get("active_while"), name):
            out.update(h.get("set", {}))
            src.update(h.get("set_sources", {}))
    return out, src


def icon_of(key, us):
    """A held setting's icon: the page of its section (`stats.panel` → System stats)."""
    sec = key.split(".")[0]
    u = next((u for u in us if sec in u["sections"] or sec in u["covers"]), None)
    return u["icon"] if u else "tune"


def lower(text):
    return text[:1].lower() + text[1:]


def when(cond, docs):
    if isinstance(cond, str):
        return docs.get(cond, cond)
    return None


def lines(name, m, modes, items, kinds, us):
    """What a mode changes against no mode: its condition, the share items it
    hides whole, the other settings it holds (with where each comes from), and
    whether it can be switched by hand."""
    conds = {k["kind"]: k["doc"] for k in kinds.get("conditions", [])}
    docs = {k["kind"]: k["doc"] for k in kinds.get("settings", [])}
    out = []
    w = when(m.get("active_while"), conds)
    if w:
        out.append({"icon": "bolt", "text": f"**When:** {w}"})
    keys, src = held(name, modes)
    for it in (items or {}).values():
        if it.get("keys") and all(k in keys for k in it["keys"]):
            out.append({"icon": it["icon"], "text": f"**{it['label']}** · {it['hides']}"})
            for k in it["keys"]:
                keys.pop(k)
    for k in keys:
        where = src.get(k, "").removeprefix("config: ")
        out.append({"icon": icon_of(k, us), "text": docs.get(k, k),
                    "key": k, "from": where or None})
    if not keys and len(out) < 2:
        out.append({"icon": "info", "text": "Nothing else is held by default."})
    if m.get("manual", True):
        out.append({"icon": "touch_app", "text": f"By hand: `spectra mode {name} on|off|auto`"})
    return out


def build(us, loaded):
    """The switch's data: `states` (No mode first, then the pictured modes in
    pictures.toml's order) and the shown modes by priority; errors."""
    u = owner(us)
    if not u or not loaded:
        return None, []
    reactions, kinds = loaded
    modes = reactions.get("modes", {})
    pics = u["modes"]
    where = f"{u['name']}/pictures.toml: [modes]"
    errors = [f"{where}: no `none` (the desk with no mode)"] if "none" not in pics else []
    shown = [n for n, m in modes.items() if not m.get("hidden")]
    errors += [f"{where}: the shipped mode {n!r} has no picture" for n in shown if n not in pics]
    errors += [f"{where}: {n!r} is no shipped mode" for n in pics if n != "none" and n not in modes]
    if errors:
        return None, errors
    conds = {k["kind"]: k["doc"] for k in kinds.get("conditions", [])}
    # No mode: the desk as it is, and when each mode would start.
    waits = [{"icon": modes[n].get("icon", "tune"),
              "text": f"**{modes[n].get('label', n)}** starts when {lower(when(modes[n].get('active_while'), conds) or 'its condition holds')}"}
             for n in pics if n != "none"]
    states = [{**NONE, "name": "none", "shot": shot_id(pics["none"]),
               "lines": [{"icon": "info", "text": "Your desk as it is. Pick a mode to see what Spectra changes."}] + waits}]
    for n in pics:
        if n == "none":
            continue
        m = modes[n]
        states.append({"name": n, "label": m.get("label", n), "icon": m.get("icon", "tune"),
                       "shot": shot_id(pics[n]),
                       "lines": lines(n, m, modes, reactions.get("items"), kinds, us)})
    order = sorted((modes[n] for n in shown), key=lambda m: -m.get("priority", 0))
    return {"states": states, "unit": u["name"], "title": u["title"],
            "priority": [{"label": m.get("label"), "priority": m.get("priority", 0)} for m in order]}, []


def shots(us):
    u = owner(us)
    return [shot_id(s) for s in u["modes"].values()] if u else []


def pairs(data):
    """(state a, state b, shot a, shot b): every two states must look different."""
    st = (data or {}).get("states", [])
    return [(a["name"], b["name"], a["shot"], b["shot"]) for i, a in enumerate(st) for b in st[i + 1:]]
