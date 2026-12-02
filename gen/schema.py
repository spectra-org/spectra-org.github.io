"""A config file's JSON Schema (`spectra config schema <file>`) as a flat list of
settings: key, TOML table, Nix path, type, default, values, description. Groups
(sub-tables) come before their settings; the items of a list or map of tables
are marked `in_list` (the page folds them away)."""

import json
import re

MAX_DEPTH = 4


def resolver(defs):
    """The schema with its $ref resolved (the field's own keys win, the type's
    description is kept as `type_doc`) and Option<T>'s null branch dropped."""

    def go(s):
        if "$ref" in s:
            d = go(defs[s["$ref"].removeprefix("#/$defs/")])
            out = {**d, **{k: v for k, v in s.items() if k != "$ref"}}
            out["type_doc"] = d.get("description")
            return out
        branches = s.get("anyOf", [])
        if len(branches) == 2 and any(b.get("type") == "null" for b in branches):
            other = next(b for b in branches if b.get("type") != "null")
            return {**go(other), **{k: v for k, v in s.items() if k != "anyOf"}}
        return s

    return go


def values_of(s):
    """[{value, doc}] of an enum: `enum`, or `oneOf` of consts and enums."""
    if "enum" in s:
        return [{"value": v, "doc": None} for v in s["enum"]]
    one = s.get("oneOf", [])
    if one and all("const" in b or "enum" in b for b in one):
        return [{"value": v, "doc": b.get("description")} for b in one for v in b.get("enum", [b.get("const")])]
    return []


def num(n):
    return json.dumps(n)


def type_name(r, s):
    t = s.get("type")
    if isinstance(t, list):
        t = next((x for x in t if x != "null"), "any")
    rng = f" {num(s['minimum'])}–{num(s['maximum'])}" if "minimum" in s and "maximum" in s else ""
    if values_of(s):
        return "enum"
    if "anyOf" in s:
        return " or ".join(type_name(r, r(b)) for b in s["anyOf"])
    return {
        "boolean": "bool",
        "integer": "int" + rng,
        "number": "number" + rng,
        "string": "string",
        "object": "table",
    }.get(t) or (f"list of {type_name(r, r(s.get('items', {})))}" if t == "array" else "any")


# ---- values as the reader types them ----

BARE = re.compile(r"^[A-Za-z0-9_-]+$")
NIX_ID = re.compile(r"^[A-Za-z_][A-Za-z0-9_'-]*$")


def toml_key(k):
    return k if BARE.match(k) else json.dumps(k)


def nix_attr(k):
    if k == "[]":
        return "*"
    return k if NIX_ID.match(k) or k == "<name>" else json.dumps(k)


def toml(v):
    if v is None:
        return "unset"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, list):
        return "[" + ", ".join(toml(x) for x in v) + "]"
    if isinstance(v, dict):
        return "{ " + ", ".join(f"{toml_key(k)} = {toml(x)}" for k, x in v.items()) + " }" if v else "{}"
    return json.dumps(v, ensure_ascii=False)


def nix(v):
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, list):
        return "[ " + " ".join(nix(x) for x in v) + " ]" if v else "[ ]"
    if isinstance(v, dict):
        return "{ " + "".join(f"{nix_attr(k)} = {nix(x)}; " for k, x in v.items()) + "}" if v else "{ }"
    return json.dumps(v, ensure_ascii=False)


def header(table):
    """The TOML table header of a table path ("[]" marks a list of tables)."""
    dotted = ".".join(toml_key(t) for t in table if t != "[]")
    if not table:
        return ""
    return f"[[{dotted}]]" if table[-1] == "[]" else f"[{dotted}]"


# ---- the walk ----

def flatten(root, nix_prefix, table, props, path=(), in_list=False):
    r = resolver(root.get("$defs", {}))
    out = []
    for name in sorted(props):
        s = r(props[name])
        p = [*path, name]
        base = {
            "name": name,
            "key": ".".join(p),
            "header": header(table),
            "nix": nix_prefix + "." + ".".join(nix_attr(x) for x in p),
            "doc": s.get("description") or s.get("type_doc") or "",
            "in_list": in_list,
        }
        deeper = len(p) < MAX_DEPTH
        items = r(s.get("items", {})) if s.get("type") == "array" else {}
        amap = s.get("additionalProperties")
        amap = r(amap) if isinstance(amap, dict) else {}

        def sub(extra, lst, props2):
            return flatten(root, nix_prefix, [*table, name, *extra], props2, [*p, *extra], in_list or lst)

        if "properties" in s and deeper:
            out += [{**base, "kind": "group"}] + sub([], False, s["properties"])
        elif "properties" in items and deeper:
            out += [{**base, "kind": "group", "type": "list of tables"}] + sub(["[]"], True, items["properties"])
        elif "properties" in amap and deeper:
            out += [{**base, "kind": "group", "type": "table of tables"}] + sub(["<name>"], True, amap["properties"])
        else:
            d = s.get("default")
            out.append({
                **base,
                "kind": "setting",
                "type": type_name(r, s),
                "values": values_of(s),
                "has_default": "default" in s,
                "default_toml": toml(d),
                "default_nix": nix(d),
                "default_raw": d,
            })
    return out


def section(root, name):
    """A top-level property of the file (a config.toml section), resolved."""
    return resolver(root.get("$defs", {}))(root["properties"][name])
