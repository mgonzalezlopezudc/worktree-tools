"""Replay the last release that shipped inet-agent-orchestration, entirely offline."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


TOOLS = Path(__file__).resolve().parents[1]
LEGACY_RELEASE = "fe848042524418a0f5f4dd801d0bda1e607d259b"


class OrchestrationUpgrade(unittest.TestCase):
    def test_published_upgrade_and_legacy_snapshot(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            env = dict(HOME=folder, PATH="/usr/bin:/bin", GIT_ALLOW_PROTOCOL="file")

            def execute(*args, fail=False):
                result = subprocess.run(args, cwd=home, env=env, text=True, capture_output=True)
                self.assertEqual(bool(result.returncode), fail, result.stdout + result.stderr)
                return result.stdout + result.stderr

            tools = home / "tools"
            tools.mkdir()
            archive = subprocess.check_output(["git", "-C", TOOLS, "archive", LEGACY_RELEASE])
            subprocess.run(["tar", "-x", "-C", tools], input=archive, check=True)
            origins = home / "origins"
            origins.mkdir()
            execute("git", "config", "--global", f"url.{origins.as_uri()}/.insteadOf",
                    "https://github.com/mgonzalezlopezudc/")
            old = json.loads((tools / "companions.json").read_text())
            current = json.loads((TOOLS / "companions.json").read_text())
            for name, revision in current.items():
                # The candidate can be a detached local commit outside main.
                repo = origins / (name + ".git")
                execute("git", "clone", "--bare", "--no-hardlinks", TOOLS.parent / name, repo)
                for tag, commit in (("legacy", old[name]), ("current", revision)):
                    execute("git", "-C", repo, "update-ref", "refs/tags/" + tag, commit)

            project = home / "inet"
            execute("git", "init", "-q", project)
            execute("git", "-C", project, "-c", "user.name=Test", "-c", "user.email=t@example.org",
                    "commit", "-qm", "base", "--allow-empty")
            guidance = project / "doc/project/README.md"
            guidance.parent.mkdir(parents=True)
            guidance.touch()
            bootstrap = ["python3", tools / "bootstrap.py", "--workspace", home / "workspace",
                         "--inet", project, "--apply"]
            execute(*bootstrap)
            config = home / ".config/worktree-tools/config.json"
            config.write_text(json.dumps(dict(json.loads(config.read_text()), inputs=[])))
            setup = tools / "bin/setup-project"
            execute(setup, "--snapshot", "legacy", project)
            execute(setup, "--repair", "--mode", "pinned", "--pin", "legacy", project)
            skills = project / ".agents/skills"
            legacy = skills / "inet-agent-orchestration"
            self.assertTrue((legacy / "SKILL.md").is_file())
            original_config = config.read_bytes()
            original_link = legacy.lstat().st_ino

            tools.rename(home / "previous")
            shutil.copytree(TOOLS, tools, ignore=shutil.ignore_patterns(".git", "__pycache__"))
            previous = home / "previous/bin/setup-project"
            for command in (bootstrap[:-1], bootstrap, bootstrap[:4] + ["--apply"]):
                error = execute(*command, "--update", fail=True)
                self.assertIn("incompatible active orchestration snapshots", error)
                self.assertIn(str(project), error)
                self.assertIn("--repair --mode live", error)
                self.assertFalse((home / ".codex").exists())
                self.assertEqual(config.read_bytes(), original_config)
                self.assertEqual(legacy.lstat().st_ino, original_link)
                for name, revision in old.items():
                    checkout = home / "workspace" / name
                    self.assertEqual(execute("git", "-C", checkout, "rev-parse", "HEAD").strip(), revision)
                execute(previous, "--check", project)

            execute(previous, "--repair", "--mode", "live", project)
            untouched = (skills / "inet-code-review").lstat().st_ino
            execute(*bootstrap, "--update")
            execute(setup, "--check", project)
            self.assertFalse(legacy.is_symlink())
            self.assertEqual((skills / "inet-code-review").lstat().st_ino, untouched)
            link = skills / "agent-orchestration"
            self.assertEqual(link.readlink(), home / ".codex/skills/agent-orchestration")
            error = execute(setup, "--repair", "--mode", "pinned", "--pin", "legacy", project, fail=True)
            self.assertIn("create a new snapshot", error)
            execute(setup, "--check", project)
            execute(setup, "--snapshot", "updated", project)
            execute(setup, "--repair", "--mode", "pinned", "--pin", "updated", project)
            execute(setup, "--check", project)
            self.assertEqual(list(skills.glob("*orchestration")), [link])
            execute(*bootstrap)
            shipped = tools / "skills/agent-orchestration/SKILL.md"
            shipped.write_text(shipped.read_text() + "\nNew release.\n")
            error = execute(*bootstrap[:4], "--apply", fail=True)
            self.assertIn("incompatible active orchestration snapshots", error)
            execute(setup, "--check", project)
