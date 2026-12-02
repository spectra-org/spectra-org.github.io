# zola for tools/site/serve, Python for the generator, the formatter.
{
    perSystem = {
        config,
        pkgs,
        ...
    }: {
        devShells.default = pkgs.mkShell {
            packages = [pkgs.zola pkgs.python3 config.treefmt.build.wrapper];
        };
    };
}
