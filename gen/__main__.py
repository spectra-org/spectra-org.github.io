"""Writes the Zola project of the docs site (147) from the site's own sources and
the code's artifacts (all paths come from Nix, never from other units' folders):

  python3 gen --site DIR --schemas DIR --colours DIR --fragments DIR
                   --gallery DIR --example DIR --version V [--doc-version V] --out DIR
  python3 gen … --check   only the pictures check: warnings, exit 1 on errors
  python3 gen … --check --compare   also compare the chips' pictures (chips.py;
                                    needs ImageMagick)
"""

import argparse
import json
import os
import shutil
import sys
import tomllib

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import chips  # noqa: E402
import nixopts  # noqa: E402
import colours  # noqa: E402
import modes  # noqa: E402
import parts  # noqa: E402
import plugins  # noqa: E402
import pages  # noqa: E402
import units  # noqa: E402
import write  # noqa: E402

FILES = ["spectra", "music", "calendar", "home", "vault", "theming", "files"]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    for a in ["site", "schemas", "colours", "fragments", "gallery", "example", "out"]:
        ap.add_argument("--" + a)
    ap.add_argument("--version", default="")
    # Which docs version this build is (v0.7, master; empty: unversioned).
    ap.add_argument("--doc-version", default="")
    # The demo video (149), optional: a folder with demo.webm, demo.mp4, poster.png.
    ap.add_argument("--video", default="")
    # The NixOS and home-manager options (the shell's nix-options package), optional.
    ap.add_argument("--nix-options", default="")
    # The example plugins (spectra-org/plugins' lib.examples as JSON), optional.
    ap.add_argument("--plugins", default="")
    # The plugin guide (the shell's lib.docs.plugins: its docs folder and the page), optional.
    ap.add_argument("--plugin-guide", nargs=2, default=None)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--compare", action="store_true")
    a = ap.parse_args()

    schemas = {}
    for f in FILES:
        p = os.path.join(a.schemas, f + ".json")
        # An older shell (a frozen version's rebuild) has no schema for a newer app.
        if f != "spectra" and not os.path.isfile(p):
            continue
        with open(p) as fh:
            schemas[f] = json.load(fh)
    us = [u for u in units.load(a.fragments) if u["file"] in schemas]
    with open(os.path.join(a.site, "overview.toml"), "rb") as fh:
        show = tomllib.load(fh)

    options = []
    if a.nix_options:
        with open(a.nix_options) as fh:
            options = json.load(fh)
    claimed = {s for u in us for s in u["sections"] + u["covers"]}
    other = [s for s in schemas["spectra"]["properties"] if s not in claimed]
    nix_rest = [o for o in options if o["name"] not in nixopts.claimed_names(us, options)]
    if other or nix_rest:
        us.append({"name": "other", "title": "Other settings", "icon": "more_horiz", "kind": "feature", "group": "More",
                   "file": "spectra", "sections": other, "covers": [], "order": 1000,
                   "intro": "Settings no feature page claims yet, straight from the schema.\n",
                   "showcase": None, "cards": [], "app": None, "nix": [], "nix_rest": True})
    claimed_opts = nixopts.claimed_names(us, options)
    ps = [pages.page(u, schemas, nix=nixopts.groups(u, options, u.get("nix_rest", False), claimed_opts)) for u in us]
    errors_plugins = plugins.attach(us, ps, a.plugins, a.schemas, a.plugin_guide)
    # The pictures' folders (the shell's schemes) and the site's own palette.
    schemes = colours.load(a.colours)
    palette = colours.load(os.path.join(a.site, "schemes"))
    switch, mode_errors = modes.build(us, modes.load(a.schemas))

    errors, warnings = check(us, ps, show, a.gallery, [s["name"] for s in schemes])
    errors += mode_errors + errors_plugins + [e for s in palette for e in colours.contrast(s)]
    if not switch:
        warnings.append("no mode switch: the shell exports no reactions.json, or no unit names [modes] pictures")
    if a.compare and not errors:
        errors = chips.compare(us, a.gallery, [s["name"] for s in schemes], switch)
    for w in warnings:
        print("warning:", w, file=sys.stderr)
    for e in errors:
        print("error:", e, file=sys.stderr)
    if errors:
        sys.exit(1)
    if a.check:
        return

    out = a.out
    if os.path.exists(out):
        shutil.rmtree(out)
    shutil.copytree(a.site, out, ignore=shutil.ignore_patterns("gen", "nix"), copy_function=shutil.copyfile)
    for root, dirs, _ in os.walk(out):  # writable, also from the read-only store
        for d in dirs:
            os.chmod(os.path.join(root, d), 0o755)
    os.chmod(out, 0o755)
    write.everything(out, us, ps, show, schemas, schemes, palette, switch, a)


def check(us, ps, show, gallery, schemes):
    errors, warnings = [], []
    wanted = set(write.overview_shots(show))
    for u, p in zip(us, ps):
        wanted |= set(units.shots_of(u))
        keys = {f"{g['section']}.{e['key']}" if g["section"] else e["key"]: e for g in p["groups"] for e in g["entries"]}
        for c in u["cards"]:
            where = f"{u['name']}/pictures.toml: card {c['title']!r}"
            if c.get("setting") and c["setting"] not in keys:
                errors.append(f"{where}: no setting {c['setting']!r}")
            # Chips are the values of one setting; a part without one is a single picture.
            if not c.get("setting") and len(c.get("shot", [])) != 1:
                errors.append(f"{where}: no setting, so exactly one picture (states are separate parts)")
            if c.get("setting") and any("value" not in s for s in c.get("shot", [])):
                errors.append(f"{where}: every picture of a setting names its `value`")
            # Every chip changes the picture (chips.py; the pixels with --compare).
            e = keys.get(c.get("setting", ""))
            if e and all("value" in s for s in c.get("shot", [])):
                errors += chips.structure(c, e, where)
            # Every picture of a part fills the same 16:9 box: switching never moves the page.
            for i in [units.shot_id(s["shot"], s.get("style", "filled")) for s in c.get("shot", [])]:
                size = png_size(os.path.join(gallery, schemes[0], i + ".png"))
                if size and abs(size[0] * 9 - size[1] * 16) > size[0] // 50:
                    errors.append(f"{where}: {i} is {size[0]}x{size[1]}, not 16:9 (a scene or a close-up)")
        for i in [units.shot_id(s) for s in u.get("modes", {}).values()]:
            size = png_size(os.path.join(gallery, schemes[0], i + ".png"))
            if size and abs(size[0] * 9 - size[1] * 16) > size[0] // 50:
                errors.append(f"{u['name']}/pictures.toml: [modes] {i} is {size[0]}x{size[1]}, not 16:9")
        for c in u["cards"]:
            for s in c.get("shot", []):
                if s.get("area") and s["area"] not in parts.AREAS:
                    errors.append(f"{u['name']}/pictures.toml: card {c['title']!r}: no footprint {s['area']!r} "
                                  f"(one of {', '.join(sorted(parts.AREAS))})")
        for part in p["parts"]:
            if not part["views"]:
                errors.append(f"{u['name']}/pictures.toml: part {part['title']!r} has no picture")
        for pr in u.get("providers", []):
            where = f"{u['name']}/providers.toml: {pr.get('name')!r}"
            for f in ("type", "name", "reads", "sends", "sign_in"):
                if not pr.get(f):
                    errors.append(f"{where}: no `{f}`")
            if pr.get("setting") and pr["setting"] not in keys:
                errors.append(f"{where}: no setting {pr['setting']!r}")
        for pat in p["unknown_groups"]:
            errors.append(f"{u['name']}/pictures.toml: a group names {pat!r}, which is no setting")
        for k in p["missing"]:
            warnings.append(f"{u['name']}: {k} changes how something looks and is in no part (pictures.toml)")
    for s in schemes:
        for i in sorted(wanted):
            if not os.path.isfile(os.path.join(gallery, s, i + ".png")):
                errors.append(f"no gallery picture {s}/{i}.png (a page or cell in a pictures.toml or overview.toml)")
    return errors, warnings


def png_size(path):
    """(width, height) of a PNG, None when it is missing (reported elsewhere)."""
    if not os.path.isfile(path):
        return None
    with open(path, "rb") as f:
        head = f.read(24)
    return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")


if __name__ == "__main__":
    main()
