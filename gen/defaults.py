"""A page's defaults as the two files a reader writes: config.toml (or the app's
own file) and the home-manager settings."""

from collections import OrderedDict


def plain(entries):
    """The settings with a default worth showing (not the items of a list of tables)."""
    return [e for e in entries if e["kind"] == "setting" and not e["in_list"] and e["default_raw"] is not None]


def toml_text(blocks, filename):
    """blocks: [(table header, entries)] in page order."""
    lines = [f"# {filename}"]
    for head, entries in blocks:
        tables = OrderedDict()
        for e in plain(entries):
            tables.setdefault(e["header"], []).append(e)
        for h, es in tables.items():
            if h:
                lines += ["", h]
            elif len(lines) > 1:
                lines.append("")
            lines += [f"{e['name']} = {e['default_toml']}" for e in es]
    return "\n".join(lines) + "\n"


def nix_text(blocks):
    """blocks: [(Nix attribute path of the section, entries)]."""
    out = []
    for prefix, entries in blocks:
        es = plain(entries)
        if not es:
            continue
        out.append(f"{prefix} = {{")
        out += [f"  {e['key']} = {e['default_nix']};" for e in es]
        out.append("};")
    return "\n".join(out) + "\n"
