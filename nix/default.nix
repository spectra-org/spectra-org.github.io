# The docs site (147) from the code's artifacts; every input comes in here as a
# store path or a flake output, never as another unit's folder:
#   schemas     `spectra config schema` of every file (+ cli.txt), a derivation
#   colours     the shell's scheme files (spectra-org/shell/crates/core/schemes),
#               a path: the pictures' folders (the site's own palette is schemes/)
#   fragments   { <unit> = <its docs/ folder>; }: intro.md, pictures.toml
#   gallery     the gallery's render function (spectra-org/shell/tools/gallery/renders.nix)
#   example     the checked example config (home.nix, spectra/config.toml)
#   brand       the shell's logo folder (spectra-org/shell/docs/brand): the
#               favicons from spectra.svg, the touch icon from spectra-avatar.svg
#   nixOptions  optional: the NixOS and home-manager options (the shell's
#               nix-options package, a JSON list), shown on their pages
#   docVersion  which docs version this is (v0.7, master; empty: no picker)
#   baseUrl     Zola's base_url, with the version's subpath (…/v0.7)
#   plugins     optional: the example plugins (spectra-org/plugins' lib.examples:
#               name, kind, description, src, excerpt, config), for the Plugins
#               page; the gallery renders them from their folders
#   guide       optional: the shell's plugin guide ({root, page}: its docs
#               folder, plugins/README.md), its first sections on that page
#   demoVideo   optional: a folder with demo.webm, demo.mp4, poster.png (149;
#               recorded on a host, never in git: see 149 for how it gets here)
{
    pkgs,
    lib,
    schemas,
    colours,
    fragments,
    gallery,
    example,
    brand,
    nixOptions ? null,
    plugins ? null,
    guide ? null,
    version ? "",
    docVersion ? "",
    demoVideo ? null,
    baseUrl ? "https://spectra-org.github.io",
}: let
    src = lib.fileset.toSource {
        root = ../.;
        fileset = lib.fileset.unions [
            ../config.toml
            ../overview.toml
            ../start.toml
            ../schemes
            ../content
            ../templates
            ../sass
            ../static
            ../gen
        ];
    };
    fragmentDir = pkgs.linkFarm "docs-fragments" (lib.mapAttrsToList (name: path: {inherit name path;}) fragments);

    pics = import ./pictures.nix {inherit lib fragments;};
    renders = gallery ({inherit (pics) jobs;} // lib.optionalAttrs (plugins != null) {inherit plugins;});
    examples = pkgs.writeText "plugin-examples.json" (builtins.toJSON (map (e: e // {src = "${e.src}";}) plugins));
    fonts = pkgs.callPackage ./fonts.nix {};
    fonttools = pkgs.python3.withPackages (p: [p.fonttools p.brotli]);

    gen = extra: ''
        python3 ${src}/gen --site ${src} --schemas ${schemas} --colours ${colours} \
          --fragments ${fragmentDir} --gallery ${renders} --example ${example} \
          --version ${lib.escapeShellArg version} --doc-version ${lib.escapeShellArg docVersion} ${lib.optionalString (demoVideo != null) "--video ${demoVideo}"} \
          ${lib.optionalString (nixOptions != null) "--nix-options ${nixOptions}"} \
          ${lib.optionalString (plugins != null) "--plugins ${examples}"} \
          ${lib.optionalString (guide != null) "--plugin-guide ${guide.root} ${guide.page}"} ${extra}
    '';
    # The Zola project: the site's sources with the generated pages, data,
    # scheme CSS, fonts and pictures (tools/site/serve previews it).
    project =
        pkgs.runCommand "spectra-docs-project" {
            nativeBuildInputs = with pkgs; [fonttools imagemagick librsvg libwebp zola];
            SSL_CERT_FILE = "${pkgs.cacert}/etc/ssl/certs/ca-bundle.crt";
        } ''
            ${gen "--out $out"}
            mkdir -p $out/static/fonts
            cp ${fonts}/*.woff2 $out/static/fonts/
            # The favicons; the root's favicon.ico also serves the frozen versions,
            # built before their pages linked one.
            cp ${brand}/spectra.svg $out/static/favicon.svg
            rsvg-convert -w 32 -h 32 ${brand}/spectra.svg -o $out/static/favicon-32.png
            rsvg-convert -w 180 -h 180 ${brand}/spectra-avatar.svg -o $out/static/apple-touch-icon.png
            magick $out/static/favicon-32.png $out/static/favicon.ico
            # The gallery's PNGs and the video poster as WebP (a tenth of the size).
            find $out/static -path '*/shots/*.png' -o -path '*/video/*.png' | while read -r p; do
              cwebp -quiet -q 82 "$p" -o "''${p%.png}.webp" && rm "$p"
            done
            # Material Symbols cut to the icons the built pages use (gen/icons.py;
            # an unknown name fails here).
            touch $out/static/fonts/material-symbols.woff2 # for the first build's cachebust
            (cd $out && zola build --base-url http://localhost --output-dir $TMPDIR/icons >/dev/null)
            python3 ${src}/gen/icons.py subset $TMPDIR/icons ${fonts}/material-symbols.ttf \
              $out/static/fonts/material-symbols.woff2
        '';
in {
    inherit renders project;
    site =
        pkgs.runCommand "spectra-docs-site" {
            nativeBuildInputs = [pkgs.zola fonttools];
            # Zola builds an HTTP client for load_data even when nothing is fetched.
            SSL_CERT_FILE = "${pkgs.cacert}/etc/ssl/certs/ca-bundle.crt";
        } ''
            cd ${project}
            zola build --base-url ${lib.escapeShellArg baseUrl} --output-dir $out
            # Zola's highlighter theme: unused, the colours are the scheme's (sass/parts/_code.scss).
            rm -f $out/giallo.css
            # Every icon a page shows is in the font it gets.
            python3 ${src}/gen/icons.py check $out $out/fonts/material-symbols.woff2
        '';
    # Fails on a picture that names a missing gallery page or cell, on a chip
    # without a picture and on two values of a setting that look the same
    # (gen/chips.py); warns about a setting that changes a look and has no picture.
    pictures = pkgs.runCommand "docs-pictures" {nativeBuildInputs = [pkgs.python3 pkgs.imagemagick];} ''
        set -o pipefail
        ${gen "--check --compare"} 2>&1 | tee $out
    '';
}
