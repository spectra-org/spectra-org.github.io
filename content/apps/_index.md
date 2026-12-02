+++
title = "Apps"
template = "apps/list.html"
sort_by = "weight"
+++

Apps that share the shell's look. Each one is its own package with its own
Home Manager module, window and background service, so it works **without the
Spectra shell** too; with the shell it adds widgets, bar entries and lock screen
cards. Each has its own settings file (`music.toml`, …).

## Accounts

Music, Calendar, Home and Passwords sign in to your servers. Accounts are not
part of the config: you add them in the app (its **Accounts** page) or with
the app's `login` command, and the app keeps them in its state folder
(`~/.local/state/spectra/<app>/accounts.json`). Passwords and tokens go to your
keyring, or, for Music, Calendar and Home, come from a file or a command you
name (`password_file`, `password_command`). Accounts written into the config
still work; the app shows them locked, as "managed by config".
