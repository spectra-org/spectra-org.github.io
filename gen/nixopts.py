"""The NixOS and home-manager options (`programs.spectra.*` but the generated
`settings`; the shell's `nix-options` package) on the page they belong to: a
unit claims option prefixes with `nix = [...]` in its intro's front matter, an
app its own `programs.spectra.<file>.`; the rest go to "Other settings". They
show as lines in the page's other settings, one group per module."""

import re

from others import first_sentence, matches

ROOT = "programs.spectra."
MODULES = [
    ("nixos", "NixOS options", "dns", "configuration.nix"),
    ("home-manager", "Home Manager options", "home", "home.nix"),
]


def claims(unit):
    """The option prefixes a unit's page shows."""
    own = [ROOT + unit["file"]] if unit["kind"] == "app" else []
    return own + unit.get("nix", [])


def mine(unit, options, rest=False, claimed=()):
    if rest:
        return [o for o in options if o["name"] not in claimed]
    return [o for o in options if any(matches(o["name"], p) for p in claims(unit))]


def claimed_names(us, options):
    return {o["name"] for u in us for o in mine(u, options)}


def why(text):
    """The description as a sentence that says what setting it does: mkEnableOption's
    "Whether to enable X." reads "Enable X."."""
    text = re.sub(r"^Whether to enable ", "Enable ", " ".join(text.split()))
    return text


def value(o):
    """What the copy line sets: true for a switch that is off, else the example or the default."""
    if o["type"] == "boolean":
        return "true" if o["default"] == "false" else "false"
    return o["example"] or o["default"] or "…"


def line(o, where):
    doc = why(o["description"] or "")
    v = value(o)
    multiline = "\n" in v
    return {
        "qual": o["name"],
        "key": o["name"].removeprefix(ROOT),
        "doc": doc,
        "one": first_sentence(doc),
        "type": o["type"] if len(o["type"]) <= 40 else "",
        "default": (o["default"] or "unset").replace("\n", " "),
        "values": [],
        "items": [],
        "toml": "",
        "nix": "",
        "nixline": f"{o['name']} = {v};" if not multiline else f"{o['name']} = {v.strip()};",
        "where": where,
    }


def groups(unit, options, rest=False, claimed=()):
    """The page's option groups for others.grouped's list (same shape)."""
    out = []
    picked = mine(unit, options, rest, claimed)
    for module, title, icon, where in MODULES:
        ls = [line(o, where) for o in picked if o["module"] == module]
        if ls:
            out.append({"title": title, "icon": icon, "lines": ls, "nixopts": True, "open": len(ls) <= 8})
    return out
