"""The Plugins page's generated parts: the guide (guide.py), the example
plugins (spectra-org/plugins' lib.examples, the ones the unit's
pictures.toml `[[example]]` names: a card each) and the reference (the
process protocol's JSON Schema and the QML api, from the shell's
config-schemas: plugin-protocol.json, plugin-qml-api.json)."""

import json
import os

import guide

REPO = "https://github.com/spectra-org/plugins"
GUIDES = "https://github.com/spectra-org/shell/blob/master/docs/plugins"
KINDS = {
    "command": {"title": "Command module", "icon": "terminal"},
    "qml": {"title": "QML plugin", "icon": "code_blocks"},
    "process": {"title": "Process plugin", "icon": "memory"},
}


def attach(us, ps, examples_json, schemas_dir, guide_at=None):
    """Adds `plugins` to the page data of the unit with `[[example]]`s; the
    errors (an example the pictures name that the plugins repo lacks)."""
    errors = []
    found = []
    if examples_json:
        with open(examples_json, encoding="utf-8") as f:
            found = json.load(f)
    by_name = {e["name"]: e for e in found}
    for u, p in zip(us, ps):
        p["plugins"] = None
        if not u.get("examples"):
            continue
        if not found:
            # An older shell or no plugins repo: no examples, no pictures wanted.
            u["examples"] = []
            continue
        out = []
        for x in u["examples"]:
            e = by_name.get(x["name"])
            if not e:
                errors.append(f"{u['name']}/pictures.toml: example {x['name']!r} is not in the plugins repo")
                continue
            out.append(example(e, x))
        sections, missing = guide.load(*guide_at) if guide_at else ([], [])
        errors += missing
        p["plugins"] = {"examples": out, "repo": REPO, "guides": f"{GUIDES}/README.md", "guide": sections,
                        "protocol": protocol(schemas_dir), "qml": qml_api(schemas_dir)}
    return errors


def example(e, x):
    kind = KINDS.get(e["kind"], {"title": e["kind"], "icon": "extension"})
    return {
        "name": e["name"],
        "kind": kind["title"],
        "icon": kind["icon"],
        "description": e.get("description", ""),
        "folder": f"{REPO}/tree/master/{e['name']}",
    }


def protocol(schemas_dir):
    path = os.path.join(schemas_dir, "plugin-protocol.json")
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as f:
        s = json.load(f)
    return {"api": s.get("api", ""), "directions": [
        {"id": "from-plugin", "title": "What a process plugin sends", "where": "stdout",
         "messages": messages(s["from_plugin"])},
        {"id": "to-plugin", "title": "What a process plugin gets", "where": "stdin",
         "messages": messages(s["to_plugin"])},
    ]}


def messages(schema):
    defs = schema.get("$defs", {})
    out = []
    for v in schema.get("oneOf", []):
        props = v.get("properties", {})
        name = props.get("type", {}).get("const", "")
        req = set(v.get("required", []))
        fields = [field(k, f, k in req, defs) for k, f in props.items() if k != "type"]
        out.append({"type": name, "doc": v.get("description", ""), "fields": fields})
    return out


def field(name, f, required, defs):
    t, doc, sub = kind(f, defs)
    return {"name": name, "type": t, "required": required and "default" not in f,
            "doc": f.get("description") or doc, "fields": sub}


def kind(f, defs):
    """(a short type, the referenced type's description, its fields if an object)."""
    if f is True or not any(k in f for k in ("type", "$ref", "anyOf", "oneOf")):
        return "any JSON value", "", []
    if "$ref" in f:
        d = defs[f["$ref"].split("/")[-1]]
        if "enum" in d or "oneOf" in d:
            return " | ".join(f'"{v}"' for v in values(d)), d.get("description", ""), []
        req = set(d.get("required", []))
        return "object", d.get("description", ""), [field(k, x, k in req, defs) for k, x in d.get("properties", {}).items()]
    for alt in ("anyOf", "oneOf"):
        if alt in f:
            parts = [x for x in f[alt] if x.get("type") != "null"]
            t, doc, sub = kind(parts[0], defs) if len(parts) == 1 else ("any JSON value", "", [])
            return t, doc, sub
    t = f.get("type", "")
    if isinstance(t, list):
        t = next((x for x in t if x != "null"), "")
    if t == "array":
        it, doc, sub = kind(f.get("items", {}), defs)
        return ("list of " + ("objects" if it == "object" else it + "s")), doc, sub
    if t == "integer":
        return "number", "", []
    return t, "", []


def values(d):
    out = list(d.get("enum", []))
    for x in d.get("oneOf", []):
        out += x.get("enum", []) + ([x["const"]] if "const" in x else [])
    return out


def qml_api(schemas_dir):
    path = os.path.join(schemas_dir, "plugin-qml-api.json")
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as f:
        api = json.load(f)
    for o in api["objects"]:
        for m in o["members"]:
            m["head"] = m["signature"] if m["kind"] == "function" else m["name"]
    return api
