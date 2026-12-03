# site: rules for agents

The brief for this repo (the docs site, 147); the project's rules: https://github.com/spectra-org/shell/blob/master/AGENTS.md.

- **Nothing hand-maintained but framing:** settings, defaults, types, values and
  option paths come from the schema; never copy them into templates or
  Markdown. A missing description is fixed in the Rust doc comment.
- **Inputs only through `nix/default.nix`'s arguments** (store paths and flake
  outputs). The generator (`gen/`) and the templates never read another
  unit's folder: this folder becomes its own repo.
- **A unit's page is its `docs/` folder** (`intro.md`, `pictures.toml`, an app's
  `app.toml`), next to its code. Intros are 2–4 plain sentences; no option
  lists in them; no internal names (variant codes, decision numbers) on the
  site. `app.toml` claims only what the code does.
- **Nix options** come from the shell's `nix-options` package (every
  `programs.spectra.*` NixOS and home-manager option but `settings`). A page
  shows the ones its intro's front matter claims (`nix = ["programs.spectra.recording"]`,
  prefixes), an app also its own `programs.spectra.<file>.`; the rest land in
  "Other settings". An unclear line is fixed in the module's description.
- **Services (`docs/providers.toml`):** one `[[provider]]` per service a unit
  talks to: `type` (the kind of data; one table per type), `name`, `reads`,
  `sends`, `sign_in`, optional `when` and `setting` (a key the check verifies).
  Facts from the client's code only.
- **Pictures:** one value per picture, never a sheet of values or states; a
  chip only picks a value of a setting, and different parts of a feature
  (popups and history, the bar and its close-ups) are separate parts with
  their own picture. A part's pictures are 16:9 (a scene or a close-up), so
  switching never moves the page; the check fails otherwise.
- **Pictures show what the shell does:** a mode or setting picture comes
  from a gallery page that sets the state (`galleryState(s)`) and lets the
  shell's modules and the fake services react; never a page that fakes the
  result (hidden titles, a busy calendar). A picture that contradicts the
  text is fixed in the gallery, not in the text.
- **Settings (SP2):** a visual setting of a part is a chip row beside its
  picture, and **every chip changes the picture**: one picture per value,
  showing the state where the value is visible (open the menu, float the
  widget). A setting no still can show (motion, a wallpaper-made scheme) is
  no chip but a line under "Other settings", grouped with `[[group]]` in
  pictures.toml. `docs-pictures` fails on a chip without a picture and on two
  values whose pictures barely differ (`gen/chips.py`); a value that shows
  as another one here says `like = "<value>"`. A group naming no setting
  fails the check.
- **Colours:** only the scheme's roles (`var(--primary)`, …); no colour literals
  outside the scheme files (`schemes/`, the site's palette) and the generated
  `sass/_schemes.scss`. Pictures stay in the shell's own schemes. Sizes from `sass/parts/_scale.scss`
  (Look.qml's scale).
- **Zola 0.23 uses Tera 2:** components (`{% component name(arg) %}`, called as
  `{{<name arg={expr}/>}}`) instead of macros; components see only their
  arguments (call `load_data`/`get_url` inside); no `filter` filter (use a list
  comprehension); tests take keyword arguments (`is starting_with(pat="/x")`);
  `func(...).field` doesn't parse (`func(...) | get(key="field")`).
- **No Node, no npm, no CDN:** fonts are self-hosted subsets (`nix/fonts.nix`), the
  search is Zola's index.
- **Icons:** Material Symbols names in `{{<icon …/>}}` only; the font is cut
  from the names the built pages use (`gen/icons.py`): a name not in
  Material Symbols fails the project build, and the site build fails on any
  icon its font can't draw. Font URLs carry a hash (`base.html`).
- Files under 300 lines, one concern per folder (`templates/<part>/`,
  `sass/<part>/`, `gen/`); formatted by treefmt (prettier for Sass and JS).
- **Versions (147):** once published, a page's URL is for good: frozen
  versions are never rebuilt, so a renamed or moved page breaks their links
  into the newer ones. Links go through `get_url` (they carry the version's
  subpath); never a root-absolute `/…` in a template or script.

## Live test
- `nix build .#docs-site` and `nix build .#checks.x86_64-linux.docs-pictures -L`
  (read the warnings).
- `tools/site/serve` and look: the Overview, a Configure page (lock), Apps and an app,
  Reference; Light · Dark · Auto, the chips and "Your changes", code tabs, the
  other settings and their search, the site search.
- Versions: `tools/site/serve --versions` (inside `spectra-org/kit/tools/sandbox --net` for
  a headless check; nix there needs `git` on PATH): the menu, the switch
  (same page, else the start), the banner, a removed version's URL
  (`/v0.2/…`), a missing path's 404.
- Screenshots: headless Chromium inside [`kit: tools/sandbox`](https://github.com/spectra-org/kit/blob/master/tools/sandbox) (its private bus has
  no service activation; plain `dbus-run-session` lists the session's service
  dirs) with `WAYLAND_DISPLAY`, `DISPLAY` and `HYPRLAND_INSTANCE_SIGNATURE`
  unset before anything starts, at 1280 and 390 px, `--blink-settings=preferredColorScheme=0` (dark) or `1`
  (light). Stop the preview server you started.
