"""The Plugins page's guide: the first sections of the shell's
docs/plugins/README.md (lib.docs.plugins), picked by their heading. A line
that is only a link to a file under the docs (`[a/b.qml](../examples/…)`)
becomes that file as code, so the smallest plugins are the checked files
themselves; the `###` parts with such files become tabs. Other relative
links point at the shell repo on GitHub."""

import os
import posixpath
import re

from write import fence

SHELL = "https://github.com/spectra-org/shell/blob/master/docs"
# The sections the page shows, in order: (heading in the README, anchor).
SECTIONS = [("What plugins are", "what"), ("Using a plugin", "use"), ("Making a plugin", "make")]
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
    lead, *rest = re.split(r"(?m)^### ", body)
    tabs, after = [], []
    for part in rest:
        head, _, text = part.partition("\n")
        md, files = render(root, page, text)
        if files:
            tabs.append({"title": head.strip(), "md": md})
        else:
            after.append({"title": head.strip(), "md": md})
    return {"title": title, "id": anchor, "md": render(root, page, lead)[0], "tabs": tabs, "after": after}


def render(root, page, text):
    """Markdown with file lines as code and relative links absolute; how many
    files it took in."""
    here = posixpath.dirname(page)
    out, files = [], 0
    for line in text.splitlines():
        m = FILE_LINE.match(line.strip())
        if m:
            rel = posixpath.normpath(posixpath.join(here, m.group(2)))
            with open(os.path.join(root, rel), encoding="utf-8") as f:
                code = f.read().rstrip("\n")
            name = posixpath.basename(rel)
            lang = LANGS.get(posixpath.splitext(name)[1]) or ("python" if code.startswith("#!/usr/bin/env python") else "")
            out.append(f'<p class="file"><a href="{SHELL}/{rel}"><code>{m.group(1)}</code></a></p>\n')
            out.append(fence(lang, code))
            files += 1
            continue
        out.append(LINK.sub(lambda l: f"]({SHELL}/{posixpath.normpath(posixpath.join(here, l.group(1)))})", line))
    return "\n".join(out), files
