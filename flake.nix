{
    description = "Spectra's user docs (spectra-org.github.io), generated from the shell's and the apps' code";

    inputs = {
        nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
        flake-parts = {
            url = "github:hercules-ci/flake-parts";
            inputs.nixpkgs-lib.follows = "nixpkgs";
        };
        import-tree.url = "github:vic/import-tree";
        treefmt-nix = {
            url = "github:numtide/treefmt-nix";
            inputs.nixpkgs.follows = "nixpkgs";
        };
        # The other Spectra repos, at their tags (tools/workspace overrides them).
        shell = {
            url = "git+https://github.com/spectra-org/shell?ref=refs/tags/v0.10.0";
            inputs = {
                nixpkgs.follows = "nixpkgs";
                flake-parts.follows = "flake-parts";
                import-tree.follows = "import-tree";
                treefmt-nix.follows = "treefmt-nix";
                music.follows = "music";
                calendar.follows = "calendar";
                home.follows = "home";
                vault.follows = "vault";
                theming.follows = "theming";
                files.follows = "files";
            };
        };
        # The example plugins (the Plugins page), at master like every pin between releases.
        plugins = {
            url = "git+https://github.com/spectra-org/plugins?ref=master";
            inputs = {
                nixpkgs.follows = "nixpkgs";
                treefmt-nix.follows = "treefmt-nix";
            };
        };
        music = {
            url = "git+https://github.com/spectra-org/music?ref=refs/tags/v0.4.3";
            inputs = {
                nixpkgs.follows = "nixpkgs";
                flake-parts.follows = "flake-parts";
                import-tree.follows = "import-tree";
                treefmt-nix.follows = "treefmt-nix";
            };
        };
        calendar = {
            url = "git+https://github.com/spectra-org/calendar?ref=refs/tags/v0.4.1";
            inputs = {
                nixpkgs.follows = "nixpkgs";
                flake-parts.follows = "flake-parts";
                import-tree.follows = "import-tree";
                treefmt-nix.follows = "treefmt-nix";
            };
        };
        home = {
            url = "git+https://github.com/spectra-org/home?ref=refs/tags/v0.3.3";
            inputs = {
                nixpkgs.follows = "nixpkgs";
                flake-parts.follows = "flake-parts";
                import-tree.follows = "import-tree";
                treefmt-nix.follows = "treefmt-nix";
            };
        };
        vault = {
            url = "git+https://github.com/spectra-org/vault?ref=refs/tags/v0.4.5";
            inputs = {
                nixpkgs.follows = "nixpkgs";
                flake-parts.follows = "flake-parts";
                import-tree.follows = "import-tree";
                treefmt-nix.follows = "treefmt-nix";
            };
        };
        theming = {
            url = "git+https://github.com/spectra-org/theming?ref=refs/tags/v0.5.5";
            inputs = {
                nixpkgs.follows = "nixpkgs";
                flake-parts.follows = "flake-parts";
                import-tree.follows = "import-tree";
                treefmt-nix.follows = "treefmt-nix";
            };
        };
        files = {
            url = "git+https://github.com/spectra-org/files?ref=refs/tags/v0.2.0";
            inputs = {
                nixpkgs.follows = "nixpkgs";
                flake-parts.follows = "flake-parts";
                import-tree.follows = "import-tree";
                treefmt-nix.follows = "treefmt-nix";
            };
        };
    };

    # One flake-parts module per concern under nix/flake/.
    outputs = inputs: inputs.flake-parts.lib.mkFlake {inherit inputs;} (inputs.import-tree ./nix/flake);
}
