"""The generated part of the Zola project: a Markdown stub and a data file per
page, the site's data, the scheme CSS and the gallery pictures it uses."""

import json
import os
import re
import shutil
import tomllib

import colours
import units
from others import first_sentence

# A tool (no window of its own, e.g. theming) sits in Configure beside the
# features; the Apps page points to it.
SECTIONS = {"feature": "configure", "tool": "configure", "app": "apps"}


def overview_shots(show):
    return [units.shot_id(show["hero"])]


def dump(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


def stub(path, front, body):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    lines = ["+++"] + [f"{k} = {json.dumps(v, ensure_ascii=False)}" for k, v in front.items() if k != "extra"]
    lines += ["", "[extra]"] + [f"{k} = {json.dumps(v)}" for k, v in front.get("extra", {}).items()]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n+++\n" + body)


def search_text(p):
    """What Zola's search index reads: every key and its description (below the fold)."""
    out = []
    for g in p["groups"]:
        for e in g["entries"]:
            if not e["in_list"]:
                out.append(f"- `{e['key']}`: {e['doc']}".replace("\n", " "))
    for g in p["others"]:
        if g.get("nixopts"):
            out += [f"- `{x['qual']}`: {x['doc']}" for x in g["lines"]]
    return "\n<!-- more -->\n\n" + "\n".join(out) + "\n"


def everything(out, us, ps, show, schemas, schemes, palette, switch, a):
    nav = {"feature": [], "app": []}
    for i, (u, p) in enumerate(zip(us, ps)):
        sec = SECTIONS[u["kind"]]
        url = f"/{sec}/{u['name']}/"
        nav["app" if u["kind"] == "app" else "feature"].append({"name": u["name"], "title": u["title"], "icon": u["icon"], "url": url,
                               "kind": u["kind"],
                               "showcase": p["showcase"], "lead": u["intro"].split("\n\n")[0],
                               "first": first_sentence(u["intro"]), "group": u["group"],
                               "app": {k: u["app"].get(k) for k in ("module", "alone", "shell_adds")} if u["app"] else None})
        d = p["defaults"]
        dump(os.path.join(out, "data", "units", u["name"] + ".json"),
             {**p, "defaults": {"toml": fence("toml", d["toml"]), "nix": fence("nix", d["nix"])},
              "app": {**p["app"], "nix": fence("nix", p["app"]["nix"])} if p["app"] else None})
        stub(os.path.join(out, "content", sec, u["name"] + ".md"),
             {"title": u["title"], "weight": i, "template": "configure/page.html", "extra": {"unit": u["name"]}},
             u["intro"] + search_text(p))

    def link(x):
        n = next(n for n in nav["feature"] + nav["app"] if n["name"] == x["unit"])
        return {**n, **x}

    dump(os.path.join(out, "data", "site.json"), {
        "version": a.version,
        "doc_version": a.doc_version,
        "nav": nav,
        "groups": list(dict.fromkeys(n["group"] for n in nav["feature"])),
        # The header's Dark and Light: the site palette's first dark and light
        # scheme; the pictures' folders: the shell's (its own default look).
        "dark": next(s["name"] for s in palette if s["mode"] == "dark"),
        "light": next((s["name"] for s in palette if s["mode"] == "light"), None),
        "pics": {"dark": next(s["name"] for s in schemes if s["mode"] == "dark"),
                 "light": next((s["name"] for s in schemes if s["mode"] == "light"), None)},
        # Tools (no window): the Apps page points to their Configure page.
        "tools": [n for n in nav["feature"] if n["kind"] == "tool"],
        "overview": {"lead": show["lead"], "hero": units.shot_id(show["hero"]),
                     "video": demo_video(out, a.video),
                     "does": [link(x) for x in show.get("does", [])],
                     "modes": show.get("modes")},
    })
    # The mode switch (modes.py), for Modes and rules and the Overview.
    dump(os.path.join(out, "data", "modes.json"), switch or {})
    dump(os.path.join(out, "data", "example.json"), example(a.example))
    with open(os.path.join(a.site, "start.toml"), "rb") as f:
        start = tomllib.load(f)
    dump(os.path.join(out, "data", "start.json"),
         {k: {lang: fence(lang, text) for lang, text in v.items()} for k, v in start.items()})
    dump(os.path.join(out, "data", "reference.json"), reference(us, ps, a.schemas))
    with open(os.path.join(out, "sass", "_schemes.scss"), "w") as f:
        f.write(colours.scss(palette))

    with open(os.path.join(out, "icons.txt"), "w") as f:
        f.write("".join(f"{n}\n{n}.fill\n" for n in sorted(icons(out, us, switch))))

    wanted = set(overview_shots(show))
    for u in us:
        wanted |= set(units.shots_of(u))
    for s in schemes:
        d = os.path.join(out, "static", "shots", s["name"])
        os.makedirs(d, exist_ok=True)
        for i in sorted(wanted):
            shutil.copyfile(os.path.join(a.gallery, s["name"], i + ".png"), os.path.join(d, i + ".png"))


def demo_video(out, src):
    """The demo video (149) into static/video/, when `src` has a demo.webm: its
    files as the template links them (the poster becomes WebP in the build)."""
    if not src or not os.path.isfile(os.path.join(src, "demo.webm")):
        return None
    d = os.path.join(out, "static", "video")
    os.makedirs(d, exist_ok=True)
    found = {}
    for key, name in (("webm", "demo.webm"), ("mp4", "demo.mp4"), ("poster", "poster.png")):
        if os.path.isfile(os.path.join(src, name)):
            shutil.copyfile(os.path.join(src, name), os.path.join(d, name))
            found[key] = "video/" + (name.replace(".png", ".webp") if key == "poster" else name)
    return found


def icons(out, us, switch=None):
    """Every Material Symbols name the pages may use: the units', cards' and
    the mode switch's icons and every quoted snake_case word in the templates
    (extra names cost nothing)."""
    names = {u["icon"] for u in us} | {c.get("icon", "image") for u in us for c in u["cards"]}
    for s in (switch or {}).get("states", []):
        names |= {s["icon"]} | {x["icon"] for x in s["lines"]}
    for root, _, files in os.walk(os.path.join(out, "templates")):
        for f in files:
            with open(os.path.join(root, f), encoding="utf-8") as fh:
                names |= set(re.findall(r"[\"']([a-z][a-z0-9_]{2,})[\"']", fh.read()))
    return names


def fence(lang, text):
    """A Markdown code block (the templates render it with the markdown filter, highlighted)."""
    ticks = "````" if "```" in text else "```"
    return f"{ticks}{lang}\n{text.rstrip()}\n{ticks}\n"


def example(d):
    def read(n):
        p = os.path.join(d, n)
        return open(p, encoding="utf-8").read() if os.path.isfile(p) else ""

    home, toml = read("home.nix"), read("spectra/config.toml")
    return {"home_nix": fence("nix", home) if home else "", "config_toml": fence("toml", toml) if toml else ""}


def reference(us, ps, schemas_dir):
    files = []
    for u, p in zip(us, ps):
        files.append({"title": u["title"], "url": f"/{SECTIONS[u['kind']]}/{u['name']}/", "file": p["file"],
                      "settings": [{"key": (g["header"] + " " if g["header"] else "") + e["key"], "type": e["type"],
                                    "default": e["default_toml"]}
                                   for g in p["groups"] for e in g["entries"] if e["kind"] == "setting" and not e["in_list"]]})
    cli = os.path.join(schemas_dir, "cli.txt")
    return {"pages": files, "cli": fence("txt", open(cli).read()) if os.path.isfile(cli) else ""}
