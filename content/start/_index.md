+++
title = "Get started"
template = "start/index.html"
+++

Spectra is installed with Nix and Home Manager: a flake input, the module, one
switch. **You need** Hyprland started as a systemd session (so
`graphical-session.target` starts Spectra with it, e.g. through UWSM or Home
Manager's Hyprland module) and Home Manager with flakes. Stop another bar or
shell (Waybar, Caelestia, …) first: Spectra is also the notification server.

Every setting can be written in Nix (the module writes the files and checks
them at build time) or by hand in TOML; every page shows both.
