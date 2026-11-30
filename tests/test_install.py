"""Exercise installation against disposable homes, never the real dotfiles."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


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
        shutil.copyfile(Path(__file__).resolve().parents[1] / "install", self.repo / "install")
        for relative in [".config/tool/config", ".vim/config", ".vimrc"]:
            path = self.repo / "home" / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("managed\n")
        (self.repo / "home/.config/.gitignore").write_text("private\n")
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        subprocess.run(["git", "-C", str(self.repo), "add", "-f", "home"], check=True)

    def run_install(self, mode="--apply", expected=0):
        result = subprocess.run(
            ["bash", str(self.repo / "install"), mode, "--home", str(self.home),
             "--backup-dir", str(self.backup)], capture_output=True, text=True)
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


if __name__ == "__main__":
    unittest.main()
