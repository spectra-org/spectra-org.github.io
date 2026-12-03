# The site from the shell's and the apps' outputs at the tags flake.lock pins
# (145): their schemas, gallery, example config and docs/ fragments.
{
    inputs,
    lib,
    ...
}: let
    apps = ["music" "calendar" "home" "vault" "theming"];
    shell = inputs.shell.lib.docs;
    fragments = lib.foldl' (all: app: all // inputs.${app}.lib.docs.fragments) shell.fragments apps;
in {
    perSystem = {
        pkgs,
        inputs',
        ...
    }: let
        # The demo video (149): DEMO_VIDEO=<dir> with --impure (the Pages
        # workflow fetches it from the shell's release); its three files only.
        demoDir = builtins.getEnv "DEMO_VIDEO";
        demoVideo =
            if demoDir == ""
            then null
            else
                builtins.path {
                    path = /. + demoDir;
                    name = "demo-video";
                    filter = p: _: lib.elem (baseNameOf p) ["demo.webm" "demo.mp4" "poster.png"];
                };
        # A versioned build (147): DOCS_VERSION (v0.7, master) and DOCS_BASE_URL
        # (with the version's subpath) with --impure, as tools/site/build-version does.
        env = n: d: let
            v = builtins.getEnv n;
        in
            if v == ""
            then d
            else v;
        site = import ../default.nix {
            inherit pkgs lib fragments demoVideo;
            docVersion = env "DOCS_VERSION" "";
            baseUrl = env "DOCS_BASE_URL" "https://spectra-org.github.io";
            inherit (shell) colours version;
            example = inputs'.shell.packages.docs-example;
            schemas = inputs'.shell.packages.config-schemas;
            # Shells before the docs' Nix options had no such package.
            nixOptions = inputs'.shell.packages.nix-options or null;
            gallery = shell.gallery pkgs;
        };
    in {
        packages = {
            default = site.site;
            docs-site = site.site;
            docs-project = site.project;
            docs-gallery = site.renders;
        };
        checks = {
            docs-site = site.site;
            docs-pictures = site.pictures;
        };
    };
}
