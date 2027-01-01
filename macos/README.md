# Portable macOS preferences

`ui.json` records explicitly configured keyboard and UI preferences. It lives
outside `home/`, so the dotfile installer does not apply it or replace preference
files. Applying these settings is a separate, deliberate step.

## Format

- Each top-level key is a defaults domain, with preference keys and their original
  typed values underneath. `NSGlobalDomain` is the global domain.
- `NSGlobalDomain@currentHost` means the current host's global preferences. Apply
  these in the current-host scope; no source-machine identifier is needed.
- Booleans, integers, real numbers, strings, arrays, and dictionaries retain their
  plist types. `{"$data":"base64"}` represents binary plist data: base64-decode it
  and write a data value, not a dictionary or string.
- `AppleSymbolicHotKeys` retains its nested dictionaries, enabled flags, parameters,
  and original `value.type`, including entries without key parameters.

The two Contexts data values are NSKeyedArchiver archives. Their full object
graphs were checked to contain only switcher options, key codes, modifier flags,
and serialization classes. The modal-search shortcut archive is explicitly empty.
InstantSpaceSwitcher hotkeys are data values containing JSON with only
`modifiers`, `keyEquivalent`, `displayKey`, and `keyCode`. Both formats preserve
the original bytes.

## Applying and comparing

Back up destination preferences first. Apply only the listed keys to their named
domains, preserving unrelated keys and data types. Do not import this entire JSON
file into a single domain. Restart or relaunch affected UI apps when appropriate
and verify the resulting behavior. This repository adds no preference installer.

Absent keys are unconfigured, not false or zero. This includes global repeat and
press-and-hold overrides, natural-scroll override, menu-bar auto-hide, theme,
accent, 24-hour-time override, and Finder path/status/tab-bar overrides. Screenshot
shortcuts can also be enabled by macOS defaults without stored entries. Review
destination overrides separately; this snapshot does not request their deletion.
Accessibility repeat preferences are separate from global keyboard repeat.

Application binaries, login registrations, permissions, live Spaces topology,
Dock application/file URLs, host identifiers, histories, licenses, credentials,
and analytics are excluded. Create desktops and enable desired login items
separately. Existing Karabiner, Goku, Kitty, and Hammerspoon files remain under
`home/`.

## Direct Option-Tab in Contexts

For input that bypasses Karabiner, enable a second switcher on the receiving
Mac only. Keep the original ⌃⌥⌘Tab / ⇧⌃⌥⌘Tab switcher enabled for remapped
input. `./install` leaves both settings alone.

**Existing setup (Contexts 3.9.0).** Open **Preferences → Command-Tab**.
Note the current settings before editing.

1. Select the disabled ⌥Tab row (third in the shared preset). If absent, use
   **+** to add one. Leave unrelated switchers alone.
2. Set **Activate switcher with** to ⌥Tab and **Move up list with** to ⌥⇧Tab.
   Record both from input that bypasses Karabiner so the fields show plain
   Option and Option-Shift with Tab.
3. Choose **All apps** and **Visible and Full Screen Spaces**. Set **Hidden
   windows**, **Minimized windows** and **Apps without windows** to **Show at
   bottom**. Enable the row.

**From the shared preset.** After applying `ui.json`, quit Contexts and back
up its `CTPreferenceSwitchers` value. Apply only that key from
[`contexts-direct.json`](contexts-direct.json) to `com.contextsformac.Contexts`,
decoding `$data` as binary plist data. Relaunch Contexts. This replaces the
whole switcher list, so use the GUI above for customized lists.

**Verify** both rows are enabled with matching filters. With several windows
open, hold Option and press Tab to advance, add Shift to reverse, then release
Option to switch. Check the original shortcuts still work through Karabiner.

**Roll back** by disabling the added row and restoring its previous settings,
or removing it if newly created. For a preset rollback, quit Contexts, restore
just the saved key (or its original value from `ui.json`) and relaunch.
