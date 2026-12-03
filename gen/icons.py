"""The icon font from the built pages: every Material Symbols name a page
shows (`<span class="ms">name</span>`) and nothing else.

  icons.py subset <html dir> <full font> <out.woff2>   cut the font to the names
      the pages use; a name the full font has no ligature for fails.
  icons.py check <html dir> <shipped font>             fail on a name the
      shipped font can't draw (the site build runs it on its output).

A name must be a whole ligature: a shorter one would draw an icon and leave
the rest as letters. The letters stay for the ligatures but lose their
outlines and width, so a name that slips through draws nothing, never text."""

import os
import re
import sys

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph

SPAN = re.compile(r'<span class="ms(?: [^"]*)?"[^>]*>([^<]*)</span>')
LETTERS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ_abcdefghijklmnopqrstuvwxyz"


def used(html_dir):
    """{name: [pages]} of every icon in the built HTML."""
    names = {}
    for root, _, files in os.walk(html_dir):
        for f in files:
            if f.endswith(".html"):
                p = os.path.join(root, f)
                with open(p, encoding="utf-8") as fh:
                    for n in SPAN.findall(fh.read()):
                        names.setdefault(n.strip(), []).append(os.path.relpath(p, html_dir))
    return names


def ligatures(font):
    """{name: glyph} of every ligature in the font's GSUB."""
    rev = {g: chr(c) for c, g in font.getBestCmap().items()}
    out = {}
    for lookup in font["GSUB"].table.LookupList.Lookup:
        for st in lookup.SubTable:
            st = st.ExtSubTable if lookup.LookupType == 7 else st
            for first, ligs in getattr(st, "ligatures", {}).items():
                for lig in ligs:
                    chars = [rev.get(g) for g in [first, *lig.Component]]
                    if None not in chars:
                        out["".join(chars)] = lig.LigGlyph
    return out


def missing(names, font):
    have = ligatures(font)
    return {n: p for n, p in names.items() if n not in have}


def fail(what, bad):
    for n, pages in sorted(bad.items()):
        print(f"error: icon {n!r} {what} (used on {len(pages)} pages, e.g. {sorted(pages)[0]})", file=sys.stderr)
    sys.exit(1)


def cut(html_dir, full, out):
    names = used(html_dir)
    font = TTFont(full)
    bad = missing(names, font)
    if bad:
        fail("is not in Material Symbols", bad)
    have = ligatures(font)
    opts = subset.Options()
    opts.layout_features = ["rlig", "rclt", "liga"]
    opts.layout_closure = False
    opts.flavor = "woff2"
    s = subset.Subsetter(opts)
    s.populate(unicodes=[ord(c) for c in LETTERS], glyphs=[have[n] for n in names])
    s.subset(font)
    cmap = font.getBestCmap()
    for c in LETTERS:
        g = cmap[ord(c)]
        font["glyf"][g] = Glyph()
        font["hmtx"][g] = (0, 0)
    if "gvar" in font:
        for c in LETTERS:
            font["gvar"].variations.pop(cmap[ord(c)], None)
    font.save(out)
    print(f"icons: {len(names)} names in the font")


def check(html_dir, shipped):
    names = used(html_dir)
    if not names:
        fail("list is empty", {"(none)": ["?"]})
    bad = missing(names, TTFont(shipped))
    if bad:
        fail("is not in the shipped font", bad)
    print(f"icons: all {len(names)} names in the shipped font")


if __name__ == "__main__":
    {"subset": cut, "check": check}[sys.argv[1]](*sys.argv[2:])
