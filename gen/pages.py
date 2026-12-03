"""A Configure or Apps page's data: the unit's settings from the schema, its
parts (pictures and chips), the other settings, its defaults; and what the
pictures check reports."""

import re

import defaults
import others
import parts
import schema
from units import shot_id

# Settings whose values change how something looks: one without a picture is a warning.
VISIBLE = re.compile(r"(^|_)(look|style|position|corners|tint|place|widgets|switcher|orientation|font)$")


def nix_root(file):
    return "programs.spectra.shell.settings" if file == "spectra" else f"programs.spectra.{file}.settings"


def toml_file(file):
    return "config.toml" if file == "spectra" else f"{file}.toml"


def section_entries(root, file, sec):
    """A config.toml section's settings, keyed relative to it."""
    s = schema.section(root, sec)
    prefix = f"{nix_root(file)}.{sec}"
    if "properties" in s:
        return schema.flatten(root, prefix, [sec], s["properties"])
    r = schema.resolver(root.get("$defs", {}))
    items = r(s.get("items", {}))
    if "properties" in items:
        return schema.flatten(root, prefix, [sec, "[]"], items["properties"], ("[]",))
    amap = s.get("additionalProperties")
    amap = r(amap) if isinstance(amap, dict) else {}
    if "properties" in amap:
        return schema.flatten(root, prefix, [sec, "<name>"], amap["properties"], ("<name>",))
    return []


def blocks(unit, schemas, sections=None):
    """[(section or "", nix prefix, entries)] of a unit's page."""
    root = schemas[unit["file"]]
    if unit["file"] != "spectra":
        return [("", nix_root(unit["file"]), schema.flatten(root, nix_root(unit["file"]), [], root["properties"]))]
    secs = sections if sections is not None else unit["sections"]
    return [(sec, f"{nix_root('spectra')}.{sec}", section_entries(root, "spectra", sec)) for sec in secs]


def page(unit, schemas, sections=None, nix=()):
    bl = blocks(unit, schemas, sections)
    by_key = {}
    groups = []
    for sec, prefix, entries in bl:
        for e in entries:
            by_key[f"{sec}.{e['key']}" if sec else e["key"]] = e
        groups.append({"section": sec, "header": f"[{sec}]" if sec else "", "nix": prefix, "entries": entries})
    tf = toml_file(unit["file"])
    shown = parts.keys(unit)
    return {
        "name": unit["name"],
        "title": unit["title"],
        "icon": unit["icon"],
        "kind": unit["kind"],
        "file": tf,
        "nix_root": nix_root(unit["file"]),
        "covers": unit["covers"],
        "showcase": shot_id(unit["showcase"]) if unit["showcase"] else None,
        "parts": parts.parts(unit, by_key),
        "groups": groups,
        "others": others.grouped(unit, groups, shown) + list(nix),
        "unknown_groups": others.unknown(unit, groups),
        "count": sum(1 for e in by_key.values() if e["kind"] == "setting"),
        "defaults": {
            "toml": defaults.toml_text([(sec, es) for sec, _, es in bl], tf),
            "nix": defaults.nix_text([(p, es) for _, p, es in bl]),
        },
        "missing": sorted(k for k, e in by_key.items()
                          if e["kind"] == "setting" and e["values"] and not e["in_list"]
                          and VISIBLE.search(e["name"]) and k not in shown),
        "app": app(unit),
        "providers": providers(unit),
    }


def providers(unit):
    """The services a unit talks to (docs/providers.toml), grouped by type in
    the order they first appear: what each reads and what it sends."""
    out = {}
    for p in unit.get("providers", []):
        out.setdefault(p["type"], []).append(p)
    return [{"type": t, "rows": rs} for t, rs in out.items()]


def app(unit):
    """An app's own part (its docs/app.toml): standalone or with the shell, the
    accounts, the supported services; the Nix lines come from the module's name."""
    a = unit.get("app")
    if not a:
        return None
    nix = (f"# alone, or beside the shell (the flake input as in Get started)\n"
           f"home-manager.sharedModules = [\n  inputs.spectra.homeManagerModules.{a['module']}\n];\n\n"
           f"# in your home-manager config\nprograms.spectra.{unit['file']}.enable = true;\n")
    return {**a, "option": f"programs.spectra.{unit['file']}", "nix": nix}
