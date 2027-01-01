# config

Personal dotfiles and config files imported from the old Dropbox-backed setup into a fresh Git history.

## Layout

- `home/` mirrors the paths of managed files under `$HOME`.
- [Portable keyboard and UI preferences](macos/README.md) in `macos/ui.json`
  are applied separately. The installer reads `macos/show-apps.json` only
  with `--direct-show-apps`.
- [Optional direct Option-Tab in Contexts](macos/README.md#direct-option-tab-in-contexts)
  supports keyboards that bypass Karabiner. The installer leaves Contexts alone.
- `install` links individual tracked files into that layout. Existing directories
  and directory symlinks remain in place, preserving private files and app state.
- Karabiner's `~/.config/karabiner/karabiner.json` is an intentional regular copy.
  Its background service cannot read the checkout in Documents, and Karabiner
  does not reliably reload a configuration linked at the file level. The
  installer preserves working directory links (including the existing Dropbox
  `.config` link), but refuses to put the copy inside this checkout or the
  user's Documents, Desktop, or Downloads directories.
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

`--check` accepts a matching regular copy of Karabiner JSON and rejects a symlink
for that file. It exits nonzero for missing files, different content, or other
separate copies that could drift. Some apps replace files when saving, so rerun this check after
changing settings. Review and import any desired local edits before applying
links again. The installer uses Git's tracked-file list; stage new configuration
files before installing them. Untracked files are never installed.

After changing Karabiner through its settings or Goku, review the live JSON
and merge shared edits into `home/.config/karabiner/karabiner.json` before
applying the installer again. Leave local overrides out of that file.
Repository changes are copied to the live JSON by `--apply`.
This avoids granting broader file access to Karabiner. See the
[Karabiner configuration-location documentation](https://karabiner-elements.pqrs.org/docs/manual/misc/configuration-file-path/).

The existing Dropbox directory containers can remain in use for credentials,
plugins, and generated state, while managed files point to this checkout. Keep
this checkout at its installed path, or rerun the installer after moving it.

Run installer regression checks with:

```sh
python3 -m unittest discover -s tests
shellcheck install
```

### Universal Control receiver

If typing on a receiving Mac sends focus back after one keystroke, disable
Karabiner's CGEventTap fallback on that Mac. These commands manage only
the local Karabiner JSON and leave all other dotfiles alone.

```sh
./install --karabiner-only --universal-control-receiver --dry-run
./install --karabiner-only --universal-control-receiver --apply
./install --karabiner-only --universal-control-receiver --check
```

The receiver flag uses Python 3 to set only `global.enable_cgeventtap_fallback`
to `false` in a copy of the tracked JSON. Keep the flag on future installs
and checks on the receiver, including full runs without `--karabiner-only`.
If you regenerate the JSON with Goku, reapply the receiver setting. Never
copy the receiver's `false` value back into the shared configuration.

To revert the receiver setting, omit `--universal-control-receiver` on the next
apply and check. Keep any other desired flags. Changes use the usual backups.

### Direct Show Apps shortcut

`--direct-show-apps` uses Python 3 to prepend [a rule](macos/show-apps.json)
to the local copy's single selected profile. On the built-in keyboard, ⌥⌘O
opens Show Apps directly. In Kitty, left Control–Option–O also opens it to
account for the Command remap. External keyboards keep their existing behavior.

For the shortcut alone, omit `--universal-control-receiver` from these commands.

```sh
./install --karabiner-only --universal-control-receiver --direct-show-apps --dry-run
./install --karabiner-only --universal-control-receiver --direct-show-apps --apply
./install --karabiner-only --universal-control-receiver --direct-show-apps --check
```

Keep the desired flags on future installs and checks, including after running
Goku. To remove only the shortcut, repeat the commands without
`--direct-show-apps`. Omit both overrides to restore the shared copy.

If ChatGPT takes ⌥⌘O, you can clear **New standalone chat** in its keyboard
shortcut settings. Codex `keybindings.json` stays local.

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
