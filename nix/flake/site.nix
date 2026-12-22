# The site from the shell's and the apps' outputs at the tags flake.lock pins
# (145): their schemas, gallery, example config and docs/ fragments.
{
    inputs,
    lib,
    ...
}: let
    apps = ["music" "calendar" "home" "vault" "theming" "files"];
    shell = inputs.shell.lib.docs;
    # Files' pictures are gallery pages of its own repo, which the shell's
    # gallery does not render yet: its page goes without pictures.toml until then.
    noPictures = dir:
        builtins.path {
            path = dir;
            name = "docs";
            filter = p: _: baseNameOf p != "pictures.toml";
        };
    fragmentsOf = app: let
        f = inputs.${app}.lib.docs.fragments;
    in
        if app == "files"
        then lib.mapAttrs (_: noPictures) f
        else f;
    fragments = lib.foldl' (all: app: all // fragmentsOf app) shell.fragments apps;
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
            brand = "${inputs.shell}/docs/brand";
            # Shells before the docs' Nix options had no such package.
            nixOptions = inputs'.shell.packages.nix-options or null;
            gallery = shell.gallery pkgs;
            # A shell whose gallery renders the example plugins (its Plugins page).
            plugins =
                if (builtins.functionArgs (shell.gallery pkgs)) ? plugins
                then inputs.plugins.lib.examples
                else null;
            # The plugin guide's first sections (shells before it had none).
            guide = shell.plugins or null;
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
