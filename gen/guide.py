"""The Plugins page's guide: the first sections of the shell's
docs/plugins/README.md (lib.docs.plugins), picked by their heading. A line
that is only a link to a file under the docs (`[a/b.qml](../examples/…)`)
becomes that file as code, so the smallest plugins are the checked files
themselves. Each `###` part becomes a card, its `####` parts tabs. Other relative
links point at the shell repo on GitHub."""

import os
import posixpath
import re

from write import fence

SHELL = "https://github.com/spectra-org/shell/blob/master/docs"
# The sections the page shows, in order: (heading in the README, anchor).
SECTIONS = [("What plugins are", "what"), ("Using a plugin", "use"), ("Making a plugin", "make")]
# The cards' icons, by their heading in the README.
ICONS = {
    "Command module": "terminal",
    "QML plugin": "code_blocks",
    "Process plugin": "memory",
    "Add one": "add_circle",
    "If one breaks": "healing",
    "The smallest of each kind": "description",
    "Try it": "play_arrow",
}
LANGS = {".toml": "toml", ".qml": "qml", ".py": "python", ".sh": "sh", ".nix": "nix"}
FILE_LINE = re.compile(r"^\[([^\]]+)\]\(((?!https?:)[^)]+)\)$")
LINK = re.compile(r"\]\(((?!https?:|#)[^)]+)\)")


def load(root, page):
    """The sections, or [] without a guide; the errors (a section missing)."""
    if not root:
        return [], []
    with open(os.path.join(root, page), encoding="utf-8") as f:
        text = f.read()
    by_title = split(text, "## ")
    out, errors = [], []
    for title, anchor in SECTIONS:
        body = by_title.get(title)
        if body is None:
            errors.append(f"{page}: no section {title!r} for the Plugins page")
            continue
        out.append(section(root, page, title, anchor, body))
    return out, errors


def split(text, mark):
    """{heading: body} of the parts under `mark` headings, outside code fences."""
    parts, title, buf, code = {}, None, [], False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            code = not code
        if not code and line.startswith(mark):
            if title is not None:
                parts[title] = "\n".join(buf).strip("\n")
            title, buf = line[len(mark):].strip(), []
        elif title is not None:
            buf.append(line)
    if title is not None:
        parts[title] = "\n".join(buf).strip("\n")
    return parts


def section(root, page, title, anchor, body):
    """A section as the page lays it out: its first paragraph as the lead,
    each `###` part a card in a bento row; a card's `####` parts become tabs."""
    lead, *rest = re.split(r"(?m)^### ", body)
    cards = []
    for part in rest:
        head, _, text = part.partition("\n")
        intro, *subs = re.split(r"(?m)^#### ", text)
        tabs = []
        for sub in subs:
            t, _, md = sub.partition("\n")
            tabs.append({"title": t.strip(), "md": render(root, page, md)})
        cards.append({"title": head.strip(), "icon": ICONS.get(head.strip(), "extension"),
                      "md": render(root, page, intro), "tabs": tabs})
    # A card with tabs takes the row; the others share one.
    plain = [c for c in cards if not c["tabs"]]
    for c in cards:
        c["w"] = 6 if c["tabs"] or len(plain) > 3 else 6 // len(plain)
    return {"title": title, "id": anchor, "lead": render(root, page, lead).strip(), "cards": cards}


def render(root, page, text):
    """Markdown with file lines as code (under a link to the file) and
    relative links absolute."""
    here = posixpath.dirname(page)
    out = []
    for line in text.splitlines():
        m = FILE_LINE.match(line.strip())
        if m:
            rel = posixpath.normpath(posixpath.join(here, m.group(2)))
            with open(os.path.join(root, rel), encoding="utf-8") as f:
                code = f.read().rstrip("\n")
            name = posixpath.basename(rel)
            lang = LANGS.get(posixpath.splitext(name)[1]) or ("python" if code.startswith("#!/usr/bin/env python") else "")
            out.append(f"[`{m.group(1)}`]({SHELL}/{rel})\n")
            out.append(fence(lang, code))
            continue
        out.append(LINK.sub(lambda l: f"]({SHELL}/{posixpath.normpath(posixpath.join(here, l.group(1)))})", line))
    return "\n".join(out).strip("\n")
