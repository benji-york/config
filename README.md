# config

Personal dotfiles and config files imported from the old Dropbox-backed setup into a fresh Git history.

## Layout

- `home/` mirrors the paths of managed files under `$HOME`.
- `install` links individual tracked files into that layout. Existing directories
  and directory symlinks remain in place, preserving private files and app state.
- Nested `.gitignore` and `README.txt` files describe the repository and are not
  installed. `home/.gitignore` is the actual global Git ignore file.

## Install

Preview changes first:

```sh
./install --dry-run
```

Apply them:

```sh
./install --apply
```

When applying, existing files or symlinks are moved into
`~/.config-backups/<timestamp>-<pid>/`, preserving their relative paths, before
new links are created. An existing backup is never overwritten.

Check for drift later:

```sh
./install --check
git status --short --branch
```

`--check` exits nonzero for missing files, different content, or separate copies
that could drift. Some apps replace files when saving, so rerun this check after
changing settings. Review and import any desired local edits before applying
links again. The installer uses Git's tracked-file list; stage new configuration
files before installing them. Untracked files are never installed.

The existing Dropbox directory containers can remain in use for credentials,
plugins, and generated state, while managed files point to this checkout. Keep
this checkout at its installed path, or rerun the installer after moving it.

Run installer regression checks with:

```sh
python3 -m unittest discover -s tests
shellcheck install
```

## Reconciliation, October 2026

Imported the live Vim Zig/Node settings and `.zprofile`, captured Hammerspoon's
active `~/.hammerspoon/init.lua`, and added the Goku `~/.config/karabiner.edn`
symlink. The XDG Hammerspoon path is an alias of the active configuration.
Karabiner JSON differed only in its final newline; the existing repository
version was retained. The Brewfile now includes the additional installed tools
while retaining previously requested packages, including Goku.

The old Dropbox Git histories remain separate: they contain private material
and must not be merged or pushed. Credentials, generated Fish variables, Vim
plugins, caches, and app state stay outside this repository.

The audit also found 12 pre-existing dangling links in the home directory:
`.Brewfile.un~`, `.alacritty.yml`, `.aws`, `.config-aside`, `.inputrc`, `.irssi`,
`.profile`, `.screenrc`, `.tmux.conf`, `.zshrc`, `RectangleConfig.json`, and `ueli`.
Their old Dropbox targets no longer exist. These inactive links were left
untouched; no obsolete settings or credentials were reconstructed.

## Import Notes

This repository intentionally starts with fresh history rather than the old Dropbox repo history. The old history contained private auth material, so it should not be pushed to GitHub as-is.

Imported:

- committed files from `/Users/benji/Dropbox/Benji/dotfiles`
- committed Karabiner config from the old Dropbox-backed dotfiles
- live fish config from the old Dropbox-backed dotfiles, excluding generated `fish_variables`

Excluded:

- `.ssh/`, `.aws/`, `.pypirc`, GitHub auth hosts, OpenAI tokens, certs, and other private/auth state
- generated caches, app state, Vim plugin installs, scripts, and old Dropbox attic material
- old `.git` histories from the Dropbox-backed repos
