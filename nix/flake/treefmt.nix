# nix fmt and the treefmt check: Nix, TOML, the shell script, the Sass and JS
# (prettier); templates, Markdown and the generator's Python are left alone.
# Every formatter setting lives here, none in per-tool files.
{inputs, ...}: {
    imports = [inputs.treefmt-nix.flakeModule];
    perSystem = {
        treefmt = {
            flakeCheck = true;
            settings.global.on-unmatched = "info";
            settings.global.excludes = ["*.lock" "*.md" "*.html" "*.py" "LICENSE" ".envrc" ".gitignore"];
            programs = {
                alejandra = {
                    enable = true;
                    settings.indentation = "FourSpaces";
                };
                taplo.enable = true;
                shfmt = {
                    enable = true;
                    indent_size = 4;
                    simplify = true;
                    includes = ["tools/site/serve"];
                };
                prettier = {
                    enable = true;
                    settings.tabWidth = 4;
                    includes = ["*.json" "*.yml" "*.yaml" "static/js/*.js" "sass/**/*.scss"];
                };
            };
        };
    };
}
