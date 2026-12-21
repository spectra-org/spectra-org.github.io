"""The units' doc fragments (`<unit>/docs/intro.md`, `pictures.toml`,
`providers.toml` and, for an app, `app.toml`; linked in by Nix as `<fragments>/<unit>/`): a page per unit."""

import os
import tomllib


def front_matter(text):
    """(front matter as a dict, body) of a `+++`-fenced Markdown file."""
    if not text.startswith("+++\n"):
        return {}, text
    head, _, body = text[4:].partition("\n+++\n")
    return tomllib.loads(head), body.strip() + "\n"


def load(fragments):
    out = []
    for name in sorted(os.listdir(fragments)):
        d = os.path.join(fragments, name)
        intro = os.path.join(d, "intro.md")
        if not os.path.isfile(intro):
            continue
        with open(intro, encoding="utf-8") as f:
            front, body = front_matter(f.read())
        pics, app = read_toml(d, "pictures.toml"), read_toml(d, "app.toml")
        provs = read_toml(d, "providers.toml").get("provider", [])
        out.append({
            "name": name,
            "title": front["title"],
            "icon": front.get("icon", "tune"),
            "kind": front.get("kind", "feature"),
            "file": front.get("file", "spectra"),
            "sections": front.get("sections", []),
            "covers": front.get("covers", []),
            # NixOS and home-manager option prefixes this page shows (nixopts.py).
            "nix": front.get("nix", []),
            "order": front.get("order", 100),
            "group": front.get("group", "More"),
            "intro": body,
            "showcase": pics.get("showcase"),
            "cards": pics.get("card", []),
            "groups": pics.get("group", []),
            # The mode switch's pictures (modes.py): `none` and one per shown mode.
            "modes": pics.get("modes", {}),
            "app": app or None,
            "providers": provs,
            # The Plugins page's example plugins (plugins.py): name, shot, caption.
            "examples": pics.get("example", []),
        })
    # A group sits where its first page would; pages keep their order inside it.
    first = {}
    for u in out:
        first[u["group"]] = min(first.get(u["group"], u["order"]), u["order"])
    return sorted(out, key=lambda u: (first[u["group"]], u["order"], u["title"]))


def read_toml(d, name):
    p = os.path.join(d, name)
    if not os.path.isfile(p):
        return {}
    with open(p, "rb") as f:
        return tomllib.load(f)


def shot_id(shot, style="filled"):
    """`Page` or `Page--cell` (pictures.toml) -> the gallery file's stem."""
    page, _, cell = shot.partition("--")
    return f"{page}-{style}" + (f"--{cell}" if cell else "")


def shots_of(unit):
    """Every gallery picture a unit's page uses."""
    ids = [shot_id(unit["showcase"])] if unit["showcase"] else []
    ids += [shot_id(s) for s in unit.get("modes", {}).values()]
    for c in unit["cards"]:
        if c.get("motion"):
            ids.append(shot_id(c["motion"]))
        ids += [shot_id(s["shot"], s.get("style", "filled")) for s in c.get("shot", [])]
    for e in unit.get("examples", []):
        ids += [shot_id(s) for s in e.get("shot", [])]
    return ids
