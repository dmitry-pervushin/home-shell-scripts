"""Exercise repository discovery without loading project/host customizations."""
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent.parent
SOURCE = (ROOT / "prj").read_text()
FUNCTIONS = "\n".join(re.search(r"^function " + re.escape(name) + r"\(\) \{\n.*?^\}", SOURCE,
                                re.M | re.S).group() for name in
                      ("_shell_scripts_repo", "_shell_scripts_canonical_directory",
                       "_shell_scripts_installed_hosts_target", "_shell_scripts_managed_installed_files"))


class RepositoryLookupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="shell repo ")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.home = self.root / "home"
        self.home.mkdir()
        self.env = dict(os.environ, HOME=str(self.home), SCRIPT=str(self.home / "bin/prj"))
        self.env.pop("SHELL_SCRIPTS_REPO", None)

    def repo(self, path):
        (path / ".git").mkdir(parents=True)
        (path / "hosts").mkdir()
        return path

    def lookup(self):
        return subprocess.check_output(["/bin/bash", "-c", FUNCTIONS + "\n_shell_scripts_repo"],
                                       env=self.env, text=True).strip()

    def test_current_layout(self):
        repo = self.repo(self.home / "P/lab/home-shell-scripts")
        self.assertEqual(self.lookup(), str(repo))

    def test_legacy_layout(self):
        repo = self.repo(self.home / "P/home-shell-scripts")
        self.assertEqual(self.lookup(), str(repo))

    def test_installer_hosts_link_finds_arbitrary_checkout(self):
        repo = self.repo(self.root / "custom checkout")
        (self.home / "hosts").symlink_to(repo / "hosts")
        self.assertEqual(self.lookup(), str(repo))

    def test_relative_hosts_link(self):
        repo = self.repo(self.root / "custom checkout")
        (self.home / "hosts").symlink_to("../custom checkout/hosts")
        self.assertEqual(self.lookup(), str(repo))

    def test_sourced_checkout(self):
        repo = self.repo(self.root / "custom checkout")
        self.env["SCRIPT"] = str(repo / "prj")
        self.assertEqual(self.lookup(), str(repo))

    def test_explicit_override_has_priority(self):
        repo = self.repo(self.home / "P/lab/home-shell-scripts")
        self.env["SCRIPT"] = str(repo / "prj")
        self.env["SHELL_SCRIPTS_REPO"] = str(self.root / "override")
        self.assertEqual(self.lookup(), self.env["SHELL_SCRIPTS_REPO"])

    def test_installed_file_list_includes_configuration(self):
        result = subprocess.check_output(["/bin/bash", "-c", FUNCTIONS + '\n_shell_scripts_managed_installed_files "$1"',
                                          "test", str(ROOT)], env=self.env, text=True)
        self.assertIn(str(ROOT / "etc/nv.yaml") + "\t" + str(self.home / "etc/nv.yaml"), result.splitlines())


if __name__ == "__main__":
    unittest.main()
