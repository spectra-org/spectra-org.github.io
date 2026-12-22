# Docs site: details

How the site is built: the generator, the pictures, the demo video and the versions.

The docs for Spectra's users, published as `spectra-org.github.io` once the
org is public (144). Everything but a few framing lines is generated from the
code, so a config change can't miss its docs.

## How it works now

- **Zola** (one Rust binary, no Node): Tera templates in `templates/`, Sass in
  `sass/`, ~200 lines of vanilla JS in `static/js/` (Light · Dark · Auto, the
  settings chips and their "Your changes" block, the search box over Zola's
  own index). Chips and code tabs are radio inputs and CSS.
- **The look** (147, [`shell: docs/designs/mockups/DocsSite.dc.html`](https://github.com/spectra-org/shell/blob/master/docs/designs/mockups/DocsSite.dc.html), board DS4):
  DS1's navigation (a top bar with the five sections; beside the page the
  current section's pages, only in Configure and Apps; "On this page"; on a
  phone one menu with the sections and the current one's pages nested) and
  DS3's content: the page as a
  rounded surface, cards, the minimal design's scale (`sass/parts/_scale.scss`, from Look.qml) and
  only the scheme's colour roles as CSS variables.
- **Colours:** `gen/colours.py` turns the site's own palette
  (`schemes/neutral-dark.json`, `neutral-light.json`: neutral greys, one
  Spectra accent; the check fails on a text role under 4.5:1) into
  `sass/_schemes.scss`. The header's Light · Dark · Auto picks one (Auto, the
  default, follows the system); the choice is kept in `localStorage` and
  applied by a few lines in `<head>` before the first paint. Pictures come in
  the shell's own schemes (`spectra-org/shell/crates/core/schemes`: Catppuccin
  Macchiato and Latte), both modes; CSS shows the page mode's.
  With theming's `zen-web` target and the built-in style `spectra-docs`
  (`[theming.web] styles = ["spectra-docs"]`), Zen recolours the site live
  with the desktop's theme.
- **Content from code** (`gen/`, Python stdlib, run by Nix): every
  config file's JSON schema (`spectra config schema`, the same as the Nix
  options) becomes one page per unit: its settings as cards with type,
  default, values, the TOML table and the Nix option path; the defaults as
  `config.toml` and as home-manager settings. Each unit that has a page owns
  a `docs/` folder beside its code:
  - `docs/intro.md`: front matter (`title`, `icon`, `sections` of config.toml
    or `kind = "app"` and its `file`, `order`, `group` on the Configure list;
    `kind = "tool"`: an app without a window, its page in Configure and a
    pointer line in Apps) and 2–4 plain sentences.
  - `docs/pictures.toml`: `showcase` (a gallery `Page` or `Page--cell`) and
    `[[card]]`s: a `setting` (`section.key`) with one `[[card.shot]]` per
    `value`, or a card without a setting and exactly one picture; `part` puts
    cards in a section of the page (the popups, the history, the bar…) with
    one picture whose chips are its settings' values (one value per picture,
    never a sheet of values or states); `motion` adds the CSS stand-in for
    the later webm loop; `style` renders that shot in another look; `like`
    marks a value that shows as another one here ("auto"). Every value of a
    setting has its picture, and the check compares them (`gen/chips.py`:
    two values differing in under 0.01 % of the pixels by more than 4 % fail,
    in both schemes; a motion card's values differ in the CSS motion). Beside
    the part's picture every visual setting of the part is a row of chips;
    they combine, the picture follows the last clicked chip, and "Your
    changes" (config.toml / Nix, copy) collects
    every value that differs from its default. Every picture of a part is
    16:9, stacked in a fixed box, cross-fading; the block's height is
    reserved for all of the part's settings changed at once, so a chip never
    moves the page (the check enforces 16:9). `[[group]]`s (a `title` and
    `settings`: keys or prefixes) sort the other settings by purpose: one
    line each, opening to the description, values and lines to copy, with a
    search; without groups they go by TOML table, a group of more than eight
    starts closed. On an app's page a part's picture takes the page's width
    with a stepper over it (the values of the setting last touched) and the
    chips under it; a value's `area` draws its footprint on the chip
    (`gen/parts.py` lists the names, `sass/configure/_footprints.scss` draws
    them). `[modes]` (the rules unit's): the mode switch's pictures, `none`
    and one per shipped mode (`gen/modes.py`; the modes and what they hold
    come from the shell's `reactions.json`), shown on that unit's page and the
    Overview; the check wants a picture per shown mode, no two alike.
  - `[[example]]` in pictures.toml (the plugins unit's): one per example
    plugin of [spectra-org/plugins](https://github.com/spectra-org/plugins)
    (its `name` and `shot`). The guide:
    `gen/guide.py` takes the sections "What plugins are", "Using a plugin"
    and "Making a plugin" of the shell's `docs/plugins/README.md` (its
    `lib.docs.plugins`, passed as `guide`): each a heading, its first
    paragraph as the lead and a bento row with a card per `###` part (the
    app pages' cards), a card's `####` parts as the `tabs` component; a line
    that is only a link to a file becomes that file as code (the smallest
    plugins, checked by the shell's `plugin-check`). Then `gen/plugins.py`'s
    examples from that repo's `lib.examples` (the flake input `plugins`,
    passed to `nix/default.nix` as `plugins`), each laid out like a part: its
    picture beside its sentence and links, then the lines its excerpt file
    marks with `docs:start` / `docs:end` and its `example.toml` as tabs. After them the reference, laid out like the settings:
    the process protocol from `plugin-protocol.json` (the JSON Schema of
    `spectra plugin schema`) and the QML api from `plugin-qml-api.json`
    (the comments on the api's QML files), both in the shell's
    config-schemas. A shell whose gallery can't render the examples gets
    the page without them.
  - an app's `docs/app.toml`: its Home Manager `module`, what it does on its
    own and with the shell, its `accounts`, its `[services]` table (facts
    from the code; the Apps matrix and the app's page read it).
  Sections no unit claims land on "Other settings". The Overview (landing
  page: a sentence, the demo video or the hero scene, what it does as a short
  list with icons, the apps in a row, Get started) is `overview.toml`; the install steps `start.toml`.
- **Pictures:** the gallery ([`shell: tools/gallery`](https://github.com/spectra-org/shell/blob/master/tools/gallery), the real QML with fake data)
  renders exactly the pages the fragments name, in both schemes, inside the
  build sandbox; each labelled cell is its own PNG (`GALLERY_CELLS=1`), so a
  picture names a cell, never a crop. A value's picture is a whole 16:9
  desktop (`Scene*` pages: `SceneDesk` with the setting changed, one
  `SceneCase` cell per value) or a close-up of one (`Scene*Close`: a 16:9
  crop of the desk, rendered at 2x). They ship as WebP.
- **Demo video** (149): never in git. The build's optional `demoVideo` folder
  (`demo.webm`, `demo.mp4`, `poster.png`) comes from `DEMO_VIDEO=<dir>` with
  `--impure`; `tools/site/serve` uses the latest recording in
  `$XDG_CACHE_HOME/spectra/demo`; the published site fetches it from the
  shell's releases. CI records it for every minor or major shell release
  (151: `.#demo-check`, then `.#demo-recording` in a VM, attached by
  `.github/workflows/demo.yml`, which then dispatches `released` to the site
  repo with the secret `DOCS_DISPATCH_TOKEN`); patch releases have none. Muted, looped, with controls, loaded only on play.
- **Inputs only through Nix** (`nix/default.nix`): the schemas, the scheme
  files, the fragments, the gallery's render function and the example config
  come in as store paths or flake outputs (`nix/flake/site.nix` here,
  `lib.docs` and packages of the shell and the apps after the split), never
  as other units' folders.
- **Versions** (147): `/` is the latest release, `/master/` the repos'
  heads, `/vX.Y/` one per shell minor (the newest 5). A build knows only its
  own version (`docVersion`, with Zola's `base_url` at its subpath;
  `DOCS_VERSION`/`DOCS_BASE_URL` with `--impure`, `tools/site/build-version`);
  `static/js/versions.js` reads the root's `versions.json` for the header's
  "v0.7 ▾" pill (its menu: master, the releases newest first, the latest
  tagged, a tick on this one; arrow keys, Esc, an outside click closes it;
  on a phone no arrow, the menu from the header's right edge), the banner on
  master and older versions ("Latest: vX"), and in the root's 404 sends a
  removed version's URL to the same page at the latest. Switching keeps the
  page if it exists there, else opens that version's start. An unversioned
  build (the check, `serve`) has neither. `tools/site/serve --versions`
  (`serve-versions`) previews the picker: this tree built as the latest
  release (`/` and `/vX.Y/`, the shell's minor), as `/master/` and as the
  previous minor, a **preview stand-in** with the same content (its menu
  entry and banner say so, a `note` in its `versions.json` entry), placed
  and indexed with `tools/site/versions`, served statically on 127.0.0.1
  with the root's `404.html` for missing paths; no live reload. Chips show a focus ring only after
  a key press (a click doesn't).

## Build and preview

```
nix build .#docs-site     # the site (also the docs-site check); .#docs-project is the Zola project
tools/site/serve [port]   # http://127.0.0.1:1111/, localhost only; templates, Sass and JS reload live
tools/site/serve --versions [port]   # the versioned site, as Pages serves it (below)
tools/site/build-version v0.7 https://spectra-org.github.io/v0.7   # one version, prints its path
tools/site/versions …     # the versions' bookkeeping (plan, record, place, index; see its header)
```

`nix flake check` builds the site and runs `docs-pictures`: it fails when a
picture names a gallery page or cell that doesn't exist and warns (in the
build log) about a setting that changes a look (`look`, `style`,
`position`, `place`, `tint`, …) without a picture.

## At the split

The export (145) makes the repo of the same name: this folder at its root, a
flake whose inputs are the shell and the apps at their tags (145), and a
GitHub Pages workflow (daily, on dispatch and on a release): a new shell
minor tag (or its patch) gets a row in `versions.toml` (the shell's and the
apps' newest tags) and is built once into the `gh-pages` branch's `vX.Y/`
(the newest also into the root, and `flake.nix` moves to its tags); master
is rebuilt every run; then the old minors are pruned, `versions.json`
written, the branch committed and its tree deployed with
`actions/deploy-pages`. Nothing publishes yet (144 phase 4).
