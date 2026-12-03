# Spectra docs site

The source of https://spectra-org.github.io, the user docs for [Spectra](https://github.com/spectra-org/shell) and its apps.

Almost everything on it is generated: each setting's page comes from the config schemas, the pictures are the shell's gallery rendering the real QML with fake data, and each unit's short intro comes from a `docs/` folder next to its code in the shell and app repos. This repo holds the Zola templates, the styles, the generator (`gen/`, Python) and a few framing pages (`overview.toml`, `start.toml`). To change what a settings page says, change the Rust doc comment in the repo that owns the setting.

## Build and preview

```sh
nix build .#docs-site     # the site
tools/site/serve          # http://127.0.0.1:1111/, reloads templates, Sass and JS
nix flake check           # builds the site and checks every picture it names
```

The flake takes the shell and the apps as inputs at their release tags. The published site has one version per shell minor release (`/v0.7/` and so on), the newest at `/`, and `/master/` for the current heads; the GitHub Pages workflow builds them.

How the generator, the pictures, the demo video and the versions work in detail: `docs/details.md`.

## Licence

GPL-3.0-only (`LICENSE`).
