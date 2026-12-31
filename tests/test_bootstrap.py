"""Exercise the real bootstrap offline with disposable local Git origins."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


TOOLS = Path(__file__).resolve().parents[1]


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        home = self.home = Path(temp.name)
        self.workspace = home / "my tools"
        self.commands = home / "my bin"
        self.tools = home / "installer"
        self.env = dict(HOME=str(home), PATH="/usr/bin:/bin", GIT_ALLOW_PROTOCOL="file")
        shutil.copytree(TOOLS, self.tools, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        self.pins = self.tools / "companions.json"
        self.mirror = home / "origins"
        self.cmd("git", "config", "--global", f"url.{self.mirror.as_uri()}/.insteadOf",
                 "https://github.com/mgonzalezlopezudc/")
        self.cmd("git", "config", "--global", "user.email", "test@example.org")
        self.cmd("git", "config", "--global", "user.name", "Test")
        pins = {}
        for name in json.loads(self.pins.read_text()):
            repo = self.mirror / (name + ".git")
            shutil.copytree(TOOLS.parent / name, repo,
                            ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache"))
            self.cmd("git", "init", "-q", repo)
            self.cmd("git", "-C", repo, "add", ".")
            self.cmd("git", "-C", repo, "commit", "-qm", "base")
            pins[name] = self.cmd("git", "-C", repo, "rev-parse", "HEAD")
        self.pins.write_text(json.dumps(pins))
        self.project = home / "project"
        self.cmd("git", "init", "-q", self.project)
        self.cmd("git", "-C", self.project, "commit", "-qm", "base", "--allow-empty")

    def cmd(self, *args, fail=False):
        result = subprocess.run(args, cwd=self.home, env=self.env, text=True, capture_output=True)
        self.assertEqual(bool(result.returncode), fail, result.stdout + result.stderr)
        return (result.stdout + result.stderr).strip()

    def install(self, *args, fail=False):
        return self.cmd("python3", self.tools / "bootstrap.py", "--workspace", self.workspace,
                        "--bin-dir", self.commands, "--ardora", self.project, *args, fail=fail)

    def test_rodas_shared_skills(self):
        self.check_shared_skills("rodas", "rodas")

    def check_shared_skills(self, family, name):
        project = self.home / name
        self.cmd("git", "init", "-q", project)
        self.cmd("git", "-C", project, "commit", "-qm", "base", "--allow-empty")
        self.install("--" + family, self.project, fail=True)
        if family == "rodas":
            self.assertIn("Add Git exclusions", self.install("--rodas", project))
            self.assertFalse((project / ".agents").exists())
        self.install("--" + family, project, "--apply")
        config = json.loads((self.home / ".config/worktree-tools/config.json").read_text())
        self.assertEqual(config["remotes"][f"github.com/mgonzalezlopezudc/{name}"], family)
        linked = self.home / (name + " study")
        self.cmd("git", "-C", project, "worktree", "add", "--detach", linked)
        setup = self.commands / "setup-project"
        self.cmd(setup, "--ensure", linked)
        shared = self.workspace / "simulation-skills"
        names = set(json.loads((TOOLS.parent / "simulation-skills/profile.json").read_text())["skills"])
        for checkout in (project, linked):
            self.assertIn(f"{family}-default", self.cmd(setup, "--check", checkout))
            links = checkout / ".agents/skills"
            self.assertEqual({p.name for p in links.iterdir()}, names | {"agent-orchestration"})
            for entry in links.iterdir():
                self.assertTrue((entry / "SKILL.md").is_file(), entry)
            if family == "rodas":
                self.assertEqual(self.cmd("git", "-C", checkout, "status", "--porcelain"), "")
                local = links / "rodas-testing"
                local.mkdir()
                (local / "SKILL.md").touch()
                self.assertIn("rodas-testing", self.cmd("git", "-C", checkout, "status", "--porcelain", "-uall"))
            self.assertEqual((links / "agent-orchestration").readlink(),
                             self.home / ".codex/skills/agent-orchestration")
            for name in names:
                self.assertEqual((links / name).readlink(), shared / "skills" / name)

    def test_install_and_preserve_user_orchestration(self):
        home = self.home / "custom codex"
        self.env["CODEX_HOME"] = str(home)
        self.install()
        self.assertFalse(home.exists())
        home.mkdir()
        guidance = home / "AGENTS.md"
        guidance.write_text("Custom guidance")
        self.install("--apply")
        skill = home / "skills/agent-orchestration"
        self.assertFalse(skill.is_symlink())
        self.assertEqual((self.project / ".agents/skills/agent-orchestration").readlink(), skill)
        self.assertTrue((skill / "references/platform-bindings.md").is_file())
        entry = skill / "SKILL.md"
        distribution = self.tools / "skills/agent-orchestration/SKILL.md"
        distribution.write_text(distribution.read_text() + "\nUpdated assignment rules\n")
        self.assertIn("Upgrade", self.install())
        self.assertNotEqual(entry.read_text(), distribution.read_text())
        self.assertIn("Upgrade", self.install("--apply"))
        self.assertEqual(entry.read_text(), distribution.read_text())
        self.assertIn("Keep " + str(skill), self.install("--apply"))
        custom = entry.read_text() + "\nCustom settings\n"
        entry.write_text(custom)
        self.assertIn("Local orchestration differs", self.install("--apply"))
        self.assertEqual(entry.read_text(), custom)
        self.assertTrue(guidance.read_text().startswith("Custom guidance"))
        self.assertEqual(guidance.read_text().count("`agent-orchestration`"), 1)

    def test_preview_conflict_and_repeat(self):
        self.install()
        for path in (self.workspace, self.commands, self.home / ".config", self.project / ".agents"):
            self.assertFalse(path.exists())
        self.commands.mkdir()
        occupied = self.commands / "inet_spec"
        occupied.write_text("mine")
        self.assertIn("occupied command", self.install("--apply", fail=True))
        self.assertFalse(self.workspace.exists())
        self.assertEqual(occupied.read_text(), "mine")
        occupied.unlink()
        self.install("--apply")
        link = self.project / ".agents/skills/ardora-native-tests"
        original = link.lstat().st_ino
        old = self.commands / "inet_process_standards"
        old.symlink_to(self.workspace / "standards-tools/bin" / old.name)
        self.install()
        self.assertTrue(old.is_symlink())
        self.install("--apply")
        self.assertFalse(old.is_symlink())
        old.symlink_to(self.home / "other")
        self.install("--apply")
        self.assertTrue(old.is_symlink())
        self.assertEqual(link.lstat().st_ino, original)
        self.cmd(self.commands / "setup-project", "--check", self.project)
        self.cmd(self.commands / "inet_spec", "--help")
        self.cmd(self.commands / "process-standards", "--help")

    def test_relocated_ardora_skills(self):
        self.install("--apply")
        sibling = self.workspace / "ardora-skills"
        moved = self.home / "other disk" / sibling.name
        moved.parent.mkdir()
        sibling.rename(moved)
        sibling.symlink_to(moved)
        self.assertIn("unexpected checkout", self.install(fail=True))

        archive = moved.parent / "ardora-standards"
        archive.mkdir()
        (self.workspace / archive.name).symlink_to(archive)
        (self.workspace / "inet-standards").mkdir()
        self.env["XDG_CONFIG_HOME"] = str(self.home / "fresh config")
        configure = ("python3", self.tools / "configure.py", "--workspace", self.workspace,
                     "--ardora", self.project)
        cfg = json.loads(self.cmd(*configure))
        self.assertEqual(cfg["profiles"]["ardora-default"], str(moved))
        self.assertIn(str(archive), cfg["inputs"])
        self.assertEqual(json.loads(self.cmd(*configure, "--apply")), cfg)
        setup = self.commands / "setup-project"
        self.cmd(setup, "--repair", self.project)
        self.assertIn("Keep " + str(moved), self.install("--apply"))
        self.cmd(setup, "--check", self.project)
        self.cmd(setup, "--snapshot", "relocated", self.project)
        sibling.unlink()
        sibling.symlink_to(self.workspace / "inet-skills")
        self.assertIn("unexpected checkout", self.install("--update", "--apply", fail=True))

    def test_update_and_rollback(self):
        self.install("--apply")
        name = "ardora-skills"
        repo = self.mirror / (name + ".git")
        checkout = self.workspace / name
        old = json.loads(self.pins.read_text())
        (repo / "README.md").write_text("new version")
        self.cmd("git", "-C", repo, "commit", "-qam", "upgrade")
        new = self.cmd("git", "-C", repo, "rev-parse", "HEAD")
        self.pins.write_text(json.dumps({**old, name: new}))
        self.assertIn("--update", self.install("--apply", fail=True))
        self.install("--update", "--apply")
        self.assertEqual(self.cmd("git", "-C", checkout, "rev-parse", "HEAD"), new)
        self.pins.write_text(json.dumps(old))
        self.cmd("git", "-C", checkout, "switch", "-qc", "development")
        self.assertIn("detached HEAD", self.install("--update", "--apply", fail=True))
        self.cmd("git", "-C", checkout, "switch", "--detach")
        local = checkout / "notes"
        local.write_text("retain")
        self.assertIn("local changes", self.install("--update", "--apply", fail=True))
        self.assertEqual(local.read_text(), "retain")
        local.unlink()
        self.install("--update", "--apply")
        self.assertEqual(self.cmd("git", "-C", checkout, "rev-parse", "HEAD"), old[name])
