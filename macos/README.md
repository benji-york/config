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
