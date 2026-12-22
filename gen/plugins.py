"""The Plugins page's generated parts: the example plugins (spectra-org/plugins'
lib.examples: their pictures from the unit's pictures.toml `[[example]]`,
their config from example.toml, the excerpt its source marks) and the reference (the
process protocol's JSON Schema and the QML api, from the shell's
config-schemas: plugin-protocol.json, plugin-qml-api.json)."""

import json
import os
import re

import guide
import units
from write import fence

REPO = "https://github.com/spectra-org/plugins"
GUIDES = "https://github.com/spectra-org/shell/blob/master/docs/plugins"
KINDS = {
    "command": {"title": "Command module", "many": "command modules", "icon": "terminal", "guide": f"{GUIDES}/command.md"},
    "qml": {"title": "QML plugin", "many": "QML plugins", "icon": "code_blocks", "guide": f"{GUIDES}/qml.md"},
    "process": {"title": "Process plugin", "many": "process plugins", "icon": "memory", "guide": f"{GUIDES}/process.md"},
}
# Where the shown config says the repo is cloned (the examples' READMEs say the same).
CLONE = "~/code/plugins"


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
    caps, labels = x.get("caption", []), x.get("label", [])
    kind = KINDS.get(e["kind"], {"title": e["kind"], "many": "plugins", "icon": "extension", "guide": f"{GUIDES}/README.md"})
    x_path = e.get("excerpt", {}).get("path", "")
    lang = e.get("excerpt", {}).get("lang", "")
    return {
        "name": e["name"],
        "kind": kind["title"],
        "kinds": kind["many"],
        "icon": kind["icon"],
        "guide": kind["guide"],
        "description": e.get("description", ""),
        "folder": f"{REPO}/tree/master/{e['name']}",
        "shots": [{"id": units.shot_id(s), "caption": caps[i] if i < len(caps) else "",
                   "label": labels[i] if i < len(labels) else str(i + 1)}
                  for i, s in enumerate(x.get("shot", []))],
        "config": fence("toml", config(e)),
        "excerpt": {"path": x_path, "md": fence(lang, excerpt(read(e["src"], x_path), lang)),
                    "url": f"{REPO}/blob/master/{e['name']}/{x_path}"} if x_path else None,
    }


def excerpt(text, lang):
    """The lines between `docs:start` and `docs:end` comments (every such
    region, joined by an ellipsis line), each region dedented; the whole
    file when it has no marks."""
    regions, cur = [], None
    for line in text.splitlines():
        if "docs:start" in line:
            cur = []
        elif "docs:end" in line and cur is not None:
            regions.append(cur)
            cur = None
        elif cur is not None:
            cur.append(line)
    if not regions:
        return text
    gap = "# …" if lang in ("python", "toml", "sh") else "// …"
    return f"\n{gap}\n".join(dedent(r) for r in regions)


def dedent(lines):
    while lines and not lines[-1].strip():
        lines.pop()
    pad = min((len(x) - len(x.lstrip()) for x in lines if x.strip()), default=0)
    return "\n".join(x[pad:] for x in lines)


def read(src, rel):
    with open(os.path.join(src, rel), encoding="utf-8") as f:
        return f.read()


def config(e):
    """example.toml as a reader adds it: its header comment (about tools/try)
    left out, @src@ the folder in a clone at CLONE."""
    lines = read(e["src"], e.get("config", "example.toml")).splitlines()
    while lines and (lines[0].startswith("#") or not lines[0].strip()):
        lines.pop(0)
    text = "\n".join(lines)
    folder = f"{CLONE}/{e['name']}"
    # A quoted path ('@src@/x') loses its quotes: `~` expands only unquoted.
    text = re.sub(r"'@src@([^' ]*)'", lambda m: folder + m.group(1), text)
    return text.replace("@src@", folder)


def protocol(schemas_dir):
    path = os.path.join(schemas_dir, "plugin-protocol.json")
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as f:
        s = json.load(f)
    return {"api": s.get("api", ""), "directions": [
        {"id": "from-plugin", "title": "From the plugin", "where": "stdout",
         "messages": messages(s["from_plugin"])},
        {"id": "to-plugin", "title": "To the plugin", "where": "stdin",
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
