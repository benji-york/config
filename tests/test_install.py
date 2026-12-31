"""Exercise installation against disposable homes, never the real dotfiles."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


PROJECT = Path(__file__).resolve().parents[1]
DIRECT = "--direct-show-apps"
RECEIVER = "--universal-control-receiver"


class InstallTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="dotfiles-test-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / "checkout with spaces"
        self.home = self.root / "user home"
        self.backup = self.root / "backups"
        self.repo.mkdir()
        self.home.mkdir()
        shutil.copyfile(PROJECT / "install", self.repo / "install")
        for relative in [".config/tool/config", ".vim/config", ".vimrc"]:
            path = self.repo / "home" / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("managed\n")
        (self.repo / "home/.config/.gitignore").write_text("private\n")
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        subprocess.run(["git", "-C", str(self.repo), "add", "-f", "home"], check=True)

    def run_install(self, mode="--apply", *options, expected=0):
        result = subprocess.run(
            ["bash", str(self.repo / "install"), mode, *options, "--home", str(self.home),
             "--backup-dir", str(self.backup)], capture_output=True, text=True,
            env={**os.environ, "HOME": str(self.home)})
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result

    def test_dry_run_does_not_change_home(self):
        self.run_install("--dry-run")
        self.assertEqual(list(self.home.iterdir()), [])
        self.assertFalse(self.backup.exists())

    def test_preserves_private_files_and_symlinked_containers(self):
        external = self.root / "existing config"
        (external / "tool").mkdir(parents=True)
        (external / "private").write_text("local secret fixture")
        (external / ".gitignore").write_text("original metadata")
        (external / "tool/config").write_text("old config")
        (self.home / ".config").symlink_to(external, target_is_directory=True)
        (self.repo / "home/.config/untracked-secret").write_text("never install me")
        self.run_install()
        self.assertEqual(os.readlink(self.home / ".config"), str(external))
        self.assertEqual((external / "private").read_text(), "local secret fixture")
        self.assertEqual((external / ".gitignore").read_text(), "original metadata")
        self.assertFalse((external / "untracked-secret").exists())
        self.assertEqual((self.backup / ".config/tool/config").read_text(), "old config")
        self.run_install("--check")

    def test_backup_paths_keep_duplicate_basenames_separate(self):
        for relative in [".config/tool/config", ".vim/config"]:
            path = self.home / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(relative)
        self.run_install()
        for relative in [".config/tool/config", ".vim/config"]:
            self.assertEqual((self.backup / relative).read_text(), relative)

    def test_repeated_apply_is_idempotent(self):
        self.run_install()
        self.run_install()
        self.run_install("--check")
        self.assertFalse(self.backup.exists())

    def test_existing_directory_link_does_not_overwrite_sources(self):
        (self.home / ".config").symlink_to(self.repo / "home/.config", target_is_directory=True)
        self.run_install()
        source = self.repo / "home/.config/tool/config"
        self.assertFalse(source.is_symlink())
        self.assertEqual(source.read_text(), "managed\n")
        self.run_install("--check")

    def test_check_reports_atomic_file_replacement(self):
        self.run_install()
        path = self.home / ".vimrc"
        path.unlink()
        path.write_text("new local settings")
        result = self.run_install("--check", expected=1)
        self.assertIn("different:", result.stdout)
        self.assertEqual(path.read_text(), "new local settings")

    def test_broken_link_is_backed_up(self):
        path = self.home / ".vimrc"
        path.symlink_to("/nonexistent-dotfiles-fixture")
        self.run_install()
        self.assertEqual(os.readlink(self.backup / ".vimrc"), "/nonexistent-dotfiles-fixture")
        self.run_install("--check")

    def test_backup_collision_preserves_both_files(self):
        (self.home / ".vimrc").write_text("existing settings")
        self.backup.mkdir()
        (self.backup / ".vimrc").write_text("previous backup")
        self.run_install(expected=1)
        self.assertEqual((self.home / ".vimrc").read_text(), "existing settings")
        self.assertEqual((self.backup / ".vimrc").read_text(), "previous backup")

    def add_karabiner_config(self):
        relative = ".config/karabiner/karabiner.json"
        source = self.repo / "home" / relative
        source.parent.mkdir(parents=True)
        source.write_text('{"profiles": []}\n')
        subprocess.run(["git", "-C", str(self.repo), "add", "home/" + relative], check=True)
        return source, self.home / relative

    def add_show_apps_rule(self):
        path = self.repo / "macos/show-apps.json"
        path.parent.mkdir()
        shutil.copyfile(PROJECT / "macos/show-apps.json", path)
        subprocess.run(["git", "-C", str(self.repo), "add", "macos/show-apps.json"], check=True)
        return path

    def test_show_apps_is_limited_to_builtin_keyboard_and_kitty_control_remap(self):
        rule = json.loads((PROJECT / "macos/show-apps.json").read_bytes())
        direct, kitty = rule["manipulators"]
        builtin = {"type": "device_if", "identifiers": [{"is_built_in_keyboard": True}]}
        self.assertEqual(direct["conditions"], [builtin])
        self.assertEqual(kitty["conditions"], [
            builtin, {"type": "frontmost_application_if",
                      "bundle_identifiers": [r"^net\.kovidgoyal\.kitty$"]}])
        for item, modifier in [(direct, "command"), (kitty, "left_control")]:
            self.assertEqual(item["from"], {
                "key_code": "o", "modifiers": {"mandatory": [modifier, "option"],
                                              "optional": ["caps_lock"]}})
            self.assertEqual(item["to"], [{"software_function": {
                "open_application": {"bundle_identifier": "com.apple.apps.launcher"}},
                "repeat": False}])

    def test_direct_show_apps_receiver_preview_apply_check_and_rollback(self):
        source, dest = self.add_karabiner_config()
        rule = json.loads(self.add_show_apps_rule().read_bytes())
        original = (b'{\n  "global" : { "enable_cgeventtap_fallback" : true },\n'
                    b'  "profiles" : [ {\n    "complex_modifications" : {\n'
                    b'      "rules" : [ { "description" : "existing" } ]\n'
                    b'    },\n    "selected" : true\n  } ]\n}')
        source.write_bytes(original)
        receiver = original.replace(b'fallback" : true', b'fallback" : false')
        slot = b'"rules" : [ '
        addition = json.dumps(rule, indent=2).replace("\n", "\n      ").encode()
        combined = receiver.replace(slot, slot + addition + b", ", 1)
        flags = ("--karabiner-only", DIRECT, RECEIVER)
        preview = self.run_install("--dry-run", *flags)
        self.assertIn("direct Show Apps", preview.stdout)
        self.run_install("--check", *flags, expected=1)
        self.assertEqual(list(self.home.iterdir()), [])
        self.assertFalse(self.backup.exists())
        self.run_install("--apply", *flags)
        self.run_install("--check", *reversed(flags))
        self.run_install("--apply", *flags)
        self.assertFalse(self.backup.exists())
        self.assertEqual(dest.read_bytes(), combined)
        self.assertFalse(dest.is_symlink())
        self.assertFalse((self.home / ".vimrc").exists())
        self.run_install("--check", "--karabiner-only", RECEIVER, expected=1)
        self.run_install("--apply", "--karabiner-only", RECEIVER)
        self.assertEqual((self.backup / dest.relative_to(self.home)).read_bytes(), combined)
        self.assertEqual(dest.read_bytes(), receiver)
        self.assertEqual(source.read_bytes(), original)

    def test_full_direct_show_apps_preserves_settings_and_skips_codex_bindings(self):
        source, dest = self.add_karabiner_config()
        rule = json.loads(self.add_show_apps_rule().read_bytes())
        keys = self.repo / "home/.codex/keybindings.json"
        keys.parent.mkdir()
        keys.write_text("[]")
        subprocess.run(["git", "-C", str(self.repo), "add", "-f", "home/.codex"], check=True)
        local = self.home / ".codex/keybindings.json"
        local.parent.mkdir()
        local.write_text("local only")
        original = (b'{"global":{"enable_cgeventtap_fallback":true},\r\n'
                    b'"profiles":[{"selected":true,"complex_modifications":{"rules":[]}}]}')
        source.write_bytes(original)
        self.run_install("--apply", DIRECT)
        self.run_install("--check", DIRECT)
        expected = json.loads(original)
        expected["profiles"][0]["complex_modifications"]["rules"].append(rule)
        self.assertEqual(json.loads(dest.read_bytes()), expected)
        self.assertNotIn(b"\n", dest.read_bytes().replace(b"\r\n", b""))
        self.assertTrue((self.home / ".vimrc").is_symlink())
        self.assertEqual(local.read_text(), "local only")
        self.assertFalse(self.backup.exists())
        self.run_install("--apply", "--karabiner-only")
        self.assertEqual(dest.read_bytes(), original)

    def test_direct_show_apps_rejects_ambiguous_or_invalid_input_before_install(self):
        source, dest = self.add_karabiner_config()
        profile = {"selected": True, "complex_modifications": {"rules": []}}
        source.write_text(json.dumps({"profiles": [profile]}))
        self.run_install("--apply", DIRECT, expected=1)  # Missing rule.
        path = self.add_show_apps_rule()
        rule = path.read_bytes()
        for bad in (b"{", b"[]", b'{"description":"broken","manipulators":[]}',
                    b'{"description":"broken","manipulators":[{}]}'):
            path.write_bytes(bad)
            self.run_install("--apply", DIRECT, expected=1)
        path.write_bytes(rule)
        for profiles in ([], [profile, profile], [dict(profile, selected=False)],
                         [dict(profile, selected=1)], [{"selected": True}],
                         [dict(profile, extra={"rules": []})],
                         [dict(profile, complex_modifications={"rules": {}})],
                         [dict(profile, complex_modifications={"rules": [json.loads(rule)]})]):
            source.write_text(json.dumps({"profiles": profiles}))
            with self.subTest(profiles=profiles):
                self.run_install("--apply", DIRECT, expected=1)
        self.assertFalse(dest.exists())
        self.assertEqual(list(self.home.iterdir()), [])
        self.assertFalse(self.backup.exists())

    def test_karabiner_link_is_replaced_with_local_copy(self):
        source, dest = self.add_karabiner_config()
        dest.parent.mkdir(parents=True)
        dest.symlink_to(source)
        result = self.run_install("--check", expected=1)
        self.assertIn("expected a matching local Karabiner copy", result.stdout)
        self.run_install("--dry-run")
        self.assertTrue(dest.is_symlink())
        self.assertFalse(self.backup.exists())
        self.run_install()
        self.assertFalse(dest.is_symlink())
        self.assertEqual(dest.read_bytes(), source.read_bytes())
        self.assertEqual(os.readlink(self.backup / ".config/karabiner/karabiner.json"), str(source))
        self.run_install()
        self.run_install("--check")
        source.write_text('{"profiles": ["updated in repo"]}\n')
        self.assertEqual(dest.read_text(), '{"profiles": []}\n')
        self.run_install("--check", expected=1)

    def test_karabiner_local_edits_are_detected_and_backed_up(self):
        source, dest = self.add_karabiner_config()
        self.run_install()
        dest.write_text('{"profiles": ["local edit"]}\n')
        self.run_install("--check", expected=1)
        self.run_install()
        self.assertEqual((self.backup / ".config/karabiner/karabiner.json").read_text(),
                         '{"profiles": ["local edit"]}\n')
        self.assertEqual(dest.read_bytes(), source.read_bytes())

    def test_karabiner_refuses_directory_link_to_checkout(self):
        source, dest = self.add_karabiner_config()
        (self.home / ".config").mkdir()
        dest.parent.symlink_to(source.parent, target_is_directory=True)
        result = self.run_install(expected=1)
        self.assertIn("must be outside the checkout", result.stderr)
        self.assertFalse(source.is_symlink())
        self.assertEqual(source.read_text(), '{"profiles": []}\n')
        self.assertFalse(self.backup.exists())

    def test_karabiner_preserves_accessible_config_directory_link(self):
        source, dest = self.add_karabiner_config()
        external = self.home / "Dropbox/config"
        external.mkdir(parents=True)
        (self.home / ".config").symlink_to(external, target_is_directory=True)
        self.run_install()
        self.assertTrue((self.home / ".config").is_symlink())
        self.assertFalse(dest.is_symlink())
        self.assertEqual(dest.read_bytes(), source.read_bytes())
        self.run_install("--check")

    def test_karabiner_refuses_directory_link_to_documents(self):
        source, dest = self.add_karabiner_config()
        external = self.home / "Documents/config"
        external.mkdir(parents=True)
        (self.home / ".config").symlink_to(external, target_is_directory=True)
        result = self.run_install(expected=1)
        self.assertIn("protected directory", result.stderr)
        self.assertFalse(dest.exists())
        self.assertEqual(source.read_text(), '{"profiles": []}\n')

    def test_receiver_only_preview_apply_check_and_revert(self):
        source, dest = self.add_karabiner_config()
        original = (b'{\r\n  "global" : { "enable_cgeventtap_fallback" : true, "other":true },'
                    b'\r\n  "profiles" : [ { "selected":true } ]\r\n}')
        source.write_bytes(original)
        expected = original.replace(b' : true,', b' : false,')
        flags = ("--karabiner-only", "--universal-control-receiver")
        other = self.home / ".vimrc"
        other.write_text("mine")
        self.run_install("--apply", "--karabiner-only")
        self.assertEqual(dest.read_bytes(), original)
        preview = self.run_install("--dry-run", *flags)
        self.assertIn("enable_cgeventtap_fallback = false", preview.stdout)
        self.run_install("--check", *flags, expected=1)
        self.assertEqual(dest.read_bytes(), original)
        self.assertFalse(self.backup.exists())

        self.run_install("--apply", *flags)
        self.assertFalse(dest.is_symlink())
        self.assertEqual(dest.read_bytes(), expected)
        self.assertEqual((self.backup / dest.relative_to(self.home)).read_bytes(), original)
        self.run_install("--apply", *flags)
        self.run_install("--check", *flags)
        self.run_install("--check", "--karabiner-only", expected=1)
        self.assertEqual(source.read_bytes(), original)
        self.assertEqual(other.read_text(), "mine")
        self.assertFalse((self.home / ".config/tool").exists())

        self.backup = self.root / "revert"
        self.run_install("--karabiner-only", "--apply")
        self.run_install("--check", "--karabiner-only")
        self.assertEqual(dest.read_bytes(), original)
        self.assertEqual((self.backup / dest.relative_to(self.home)).read_bytes(), expected)

    def test_full_receiver_install_tracks_source_and_preserves_protections(self):
        source, dest = self.add_karabiner_config()
        receiver = "--universal-control-receiver"
        config = {"global": {"enable_cgeventtap_fallback": True}, "profiles": []}
        source.write_text(json.dumps(config))
        (self.home / ".config").mkdir()
        dest.parent.symlink_to(source.parent, target_is_directory=True)
        result = self.run_install("--apply", receiver, expected=1)
        self.assertIn("outside the checkout", result.stderr)
        self.assertEqual(json.loads(source.read_bytes()), config)
        dest.parent.unlink()
        dest.parent.mkdir()
        dest.symlink_to(source)
        self.run_install("--apply", receiver)
        self.assertFalse(dest.is_symlink())
        self.assertTrue((self.home / ".vimrc").is_symlink())
        self.run_install("--check", receiver)
        config["profiles"].append({"name": "new"})
        source.write_text(json.dumps(config))
        self.run_install("--check", receiver, expected=1)
        self.run_install("--apply", receiver, expected=1)  # Existing backup is protected.
        self.assertEqual(json.loads(dest.read_bytes())["profiles"], [])

    def test_receiver_rejects_invalid_input_before_touching_home(self):
        receiver = "--universal-control-receiver"
        self.run_install("--apply", "--karabiner-only", receiver, expected=1)
        source, dest = self.add_karabiner_config()
        dest.parent.mkdir(parents=True)
        dest.write_text("keep me")
        for invalid in ['{', '{}', '{"global":null}', '{"global":{"enable_cgeventtap_fallback":1}}',
                        '{"global":{"enable_cgeventtap_fallback":true},"global":{}}',
                        '{"profiles":[{"enable_cgeventtap_fallback":true}]}']:
            source.write_text(invalid)
            for mode in ("--apply", "--check", "--dry-run"):
                with self.subTest(mode=mode, invalid=invalid):
                    self.run_install(mode, receiver, expected=1)
                    self.assertEqual(dest.read_text(), "keep me")
                    self.assertFalse(self.backup.exists())
                    self.assertFalse((self.home / ".vimrc").exists())


if __name__ == "__main__":
    unittest.main()
