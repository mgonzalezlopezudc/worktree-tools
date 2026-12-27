import concurrent.futures
import contextlib
import io
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest
from unittest.mock import patch


TOOLS = Path(__file__).resolve().parents[1]
PROGRAM = TOOLS / "bin/setup-project"


class Worktrees(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.root = self.base / "ardora A"
        self.env = dict(PATH="/usr/bin:/bin", HOME=str(self.base))
        self.cmd("git", "init", "-q", self.root)
        self.git("-c", "user.name=Test", "-c", "user.email=t@example.org",
                 "commit", "-qm", "base", "--allow-empty")
        self.cmd("python3", TOOLS / "configure.py", "--apply", "--ardora", self.root)
        self.config = self.base / ".config/worktree-tools/config.json"
        cfg = json.loads(self.config.read_text())
        self.archive = self.base / "other user's workspace/ardora-standards"
        self.archive.mkdir(parents=True)
        self.processor = self.archive.parent / "standards-tools/bin/process-standards"
        self.processor.parent.mkdir(parents=True)
        self.processor.write_text("#!/bin/sh\necho 'corpus=ready format=test extractor=fresh output=here'\n"
                                  "echo 'fresh itu-r-m1371-6 pages=1'\n")
        self.processor.chmod(0o755)
        cfg["inputs"] = [str(self.archive), str(self.processor.parent.parent)]
        self.config.write_text(json.dumps(cfg))
        self.link = self.root / ".agents/skills/ardora-native-tests"

    def cmd(self, *args, fail=False):
        result = subprocess.run(args, cwd=self.base, env=self.env, text=True, capture_output=True)
        self.assertEqual(bool(result.returncode), fail, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def git(self, *args):
        return self.cmd("git", "-C", self.root, *args)

    def setup(self, *args, **kwargs):
        return self.cmd(PROGRAM, *args, self.root, **kwargs)

    def test_global_orchestration_for_live_profiles(self):
        skill = self.base / ".codex/skills/agent-orchestration"
        link = self.root / ".agents/skills/agent-orchestration"
        self.setup("--ensure")
        self.assertEqual(link.readlink(), TOOLS / "skills/agent-orchestration")
        (skill / "references").mkdir(parents=True)
        (skill / "SKILL.md").write_text("---\nname: agent-orchestration\ndescription: Coordinate work\n---\n")
        self.assertIn("missing platform bindings", self.setup("--repair", fail=True))
        (skill / "references/platform-bindings.md").touch()
        self.setup("--repair", "--dry-run")
        self.assertEqual(link.readlink(), TOOLS / "skills/agent-orchestration")
        self.setup("--ensure")
        self.assertEqual(link.readlink(), skill)
        self.setup("--check")
        self.env["CODEX_HOME"] = str(self.base / "alternate")
        self.setup("--repair")
        self.assertEqual(link.readlink(), TOOLS / "skills/agent-orchestration")
        self.assertTrue(self.link.is_symlink())

    def test_pin_uses_single_external_coordinator_and_checks_drift(self):
        import shutil
        skill = self.base / ".codex/skills/agent-orchestration"
        shutil.copytree(TOOLS / "skills/agent-orchestration", skill)
        self.setup("--snapshot", "v1")
        pin = self.base / ".local/state/worktree-tools/pins/v1"
        rel = ".agents/skills/agent-orchestration"
        self.assertFalse((pin / "content" / rel).exists())
        self.setup("--ensure", "--mode", "pinned", "--pin", "v1")
        self.assertEqual((self.root / rel).readlink(), skill)
        self.setup("--check")
        (skill / "references/platform-bindings.md").write_text("changed")
        self.assertIn("orchestration drift", self.setup("--check", fail=True))

    def test_configure_dependency(self):
        dep = self.base / "other INET"
        command = ["python3", TOOLS / "configure.py", "--apply", "--ardora", self.root]
        original = self.config.read_bytes()
        self.cmd(*command, "--ardora-inet-root", dep, fail=True)
        self.assertEqual(self.config.read_bytes(), original)
        for rel in ("bin/inet", "setenv", "src/libINET.so"):
            path = dep / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
        self.cmd(*command, "--ardora-inet-root", dep)
        self.cmd(*command)
        cfg = json.loads(self.config.read_text())
        self.assertEqual(cfg["repositories"][str(self.root / ".git")]["inet_root"], str(dep))

    def test_registration_preserves_existing_choices(self):
        cfg = json.loads(self.config.read_text())
        cfg["inputs"] = [str(self.root / "selected")]
        self.config.write_text(json.dumps(cfg))
        self.cmd("python3", TOOLS / "configure.py", "--apply", "--ardora", self.root)
        self.assertEqual(json.loads(self.config.read_text()), cfg)

    def test_untracked_nested_duplicate(self):
        path = self.root / "scenario/.agents/skills/local/SKILL.md"
        path.parent.mkdir(parents=True)
        path.write_text("---\nname: ardora-native-tests\ndescription: Already present\n---\n")
        self.setup("--ensure", fail=True)
        self.assertFalse(self.link.is_symlink())

    def test_ignored_nested_duplicate(self):
        (self.root / ".gitignore").write_text("scene/.agents/\n")
        self.setup("--ensure")
        alias = self.root / "scene/.agents/skills/alias"
        alias.parent.mkdir(parents=True)
        alias.symlink_to(self.link)
        self.assertIn("duplicate nested", self.setup("--check", fail=True))
        alias.unlink()
        alias.mkdir()
        skill = alias / "SKILL.md"
        skill.write_text("---\nname: ardora-native-tests\ndescription: hidden\n---\n")
        self.assertIn("duplicate nested", self.setup("--ensure", fail=True))
        self.assertTrue(skill.exists())

    def test_edited_exclusion_blocks_all_writes(self):
        path = self.root / ".git/info/exclude"
        path.write_bytes(b"# original")
        self.setup("--ensure")
        self.setup("--add-excludes")
        rules = next(self.base.glob(".local/state/worktree-tools/*/rules.json"))
        original = path.read_bytes()
        record = rules.read_bytes()
        rule = b"/.agents/skills/ardora-native-tests"
        edits = [original.replace(rule, rule + b"-local"), original + b"\n" + rule,
                 original.replace(b"# worktree-tools", b"prefix# worktree-tools", 1)]
        for edited in edits:
            path.write_bytes(edited)
            self.setup("--add-excludes", fail=True)
            self.assertEqual((path.read_bytes(), rules.read_bytes()), (edited, record))
        self.setup("--remove")
        for edited in edits:
            path.write_bytes(edited)
            self.setup("--prune-excludes", fail=True)
            self.assertEqual((path.read_bytes(), rules.read_bytes()), (edited, record))
        path.write_bytes(original)
        self.setup("--prune-excludes")
        self.assertEqual(path.read_bytes(), b"# original")

    def test_retire_missing(self):
        tree = self.base / "old tree"
        self.git("worktree", "add", "--detach", tree)
        self.cmd(PROGRAM, "--ensure", tree)
        exclude = self.root / ".git/info/exclude"
        before = exclude.read_bytes()
        self.cmd(PROGRAM, "--add-excludes", tree)
        self.setup("--retire-missing", tree, fail=True)
        moved = self.base / "moved"
        self.git("worktree", "move", tree, moved)
        self.assertIn("private Git directory", self.setup("--retire-missing", tree, fail=True))
        self.git("worktree", "remove", moved)
        tree.mkdir()
        self.setup("--retire-missing", tree, fail=True)
        tree.rmdir()
        state = next(self.base.glob(".local/state/worktree-tools/*/tree-*.json"))
        contents = state.read_bytes()
        pending = state.with_suffix(".pending")
        pending.touch()
        self.setup("--retire-missing", tree, fail=True)
        pending.unlink()
        self.setup("--retire-missing", tree, "--dry-run")
        self.assertEqual(state.read_bytes(), contents)
        self.setup("--prune-excludes", fail=True)
        self.setup("--retire-missing", tree)
        self.assertFalse(json.loads(state.read_text())["active"])
        self.assertNotEqual(exclude.read_bytes(), before)
        self.setup("--prune-excludes")
        self.assertEqual(exclude.read_bytes(), before)

    def test_external_input_git_metadata(self):
        self.setup("--snapshot", "v1")
        self.setup("--ensure", "--mode", "pinned", "--pin", "v1")
        tools = self.processor.parent.parent
        self.cmd("git", "init", "-q", tools)
        self.cmd("git", "-C", tools, "add", "bin")
        (self.archive / ".git").write_text("gitdir: /other/worktrees/archive\n")
        self.setup("--check")
        (tools / "new.py").touch()
        self.assertIn("input drift", self.setup("--check", fail=True))

    def test_pinned_lookup_uses_verified_inputs(self):
        (self.archive / "itu-r-m1371-6.pdf").touch()
        self.setup("--snapshot", "v1")
        self.setup("--ensure", "--mode", "pinned", "--pin", "v1")
        self.setup("--check")
        lookup = self.link.parent / "ardora-standards/scripts/lookup"
        self.assertIn("corpus=ready", self.cmd(lookup, "ais", "status"))
        for variable in ("ARDORA_STANDARDS_ROOT", "ARDORA_STANDARDS_PROCESSOR"):
            self.env[variable] = str(self.base / "wrong")
            self.assertIn("corpus=ready", self.cmd(lookup, "ais", "status"))
            self.assertIn(str(self.archive), self.cmd(lookup, "list"))
            del self.env[variable]
        self.processor.write_text("changed")
        self.assertIn("input drift", self.setup("--check", fail=True))

    def test_ignore_negation(self):
        self.setup("--ensure")
        path = self.root / ".gitignore"
        path.write_text("!/.agents/skills/ardora-native-tests\n")
        original = (self.root / ".git/info/exclude").read_bytes()
        self.assertIn("conflicting negation", self.setup("--add-excludes", fail=True))
        self.assertEqual((self.root / ".git/info/exclude").read_bytes(), original)

    def test_exclude_round_trip_no_final_newline(self):
        path = self.root / ".git/info/exclude"
        original = b"# keep this comment"
        path.write_bytes(original)
        self.setup("--ensure")
        self.setup("--add-excludes")
        self.setup("--remove")
        self.setup("--prune-excludes")
        self.assertEqual(path.read_bytes(), original)

    def test_edited_pin_manifest(self):
        self.setup("--snapshot", "v1")
        self.setup("--ensure", "--mode", "pinned", "--pin", "v1")
        manifest = self.base / ".local/state/worktree-tools/pins/v1/manifest.json"
        record = json.loads(manifest.read_text())
        record["links"].remove(".agents/skills/ardora-native-tests")
        manifest.chmod(0o600)
        manifest.write_text(json.dumps(record))
        self.setup("--repair", fail=True)
        self.assertTrue(self.link.is_symlink())

    def test_unregistered_recovery(self):
        self.setup("--ensure")
        cfg = json.loads(self.config.read_text())
        cfg["repositories"].clear()
        self.config.write_text(json.dumps(cfg))
        self.setup("--ensure", fail=True)
        self.setup("--remove")
        self.assertFalse(self.link.is_symlink())

    def test_bundle_sync_checks_all_declared_skills(self):
        import shutil
        script = self.base / "worktree-tools/sync-bundles.py"
        script.parent.mkdir()
        shutil.copyfile(TOOLS / script.name, script)
        shared = self.base / "simulation-skills"
        inet = self.base / "inet-skills"
        for root in (self.base / "standards-tools", inet):
            (root / "bin").mkdir(parents=True)
            (root / "bin/process-standards").touch()
        for root in (shared, inet / ".agents"):
            skill = root / "skills/new-method"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text("original")
        (shared / "profile.json").write_text('{"skills": {"new-method": []}}')
        self.cmd("python3", script)
        (shared / "skills/new-method/SKILL.md").write_text("changed")
        self.assertIn("new-method/SKILL.md", self.cmd("python3", script, fail=True))

    def test_bundle_sync_preserves_deletions(self):
        import shutil
        script = self.base / "worktree-tools/sync-bundles.py"
        script.parent.mkdir()
        shutil.copyfile(TOOLS / script.name, script)
        source = self.base / "standards-tools/bin/process-standards"
        project = self.base / "inet-skills"
        shared = self.base / "simulation-skills"
        shared.mkdir()
        (shared / "profile.json").write_text('{"skills": {}}')
        target = project / "bin/process-standards"
        for path in (source, target):
            path.parent.mkdir(parents=True)
            path.write_text("original")
        self.cmd("git", "init", "-q", project)
        self.cmd("git", "-C", project, "add", ".")
        self.cmd("git", "-C", project, "-c", "user.name=Test", "-c", "user.email=t@example.org",
                 "commit", "-qm", "base")
        target.unlink()
        self.cmd("python3", script, "--apply", fail=True)
        self.assertFalse(target.exists())

    def test_discovery_rejects_missing_installed_skill(self):
        self.setup("--ensure")
        self.link.unlink()
        fake = self.base / "codex"
        fake.write_text("#!/bin/sh\ntouch \"$HOME/queried\"\n")
        fake.chmod(0o755)
        self.env["PATH"] = str(self.base) + ":" + self.env["PATH"]
        self.cmd("python3", TOOLS / "discovery.py", self.root, fail=True)
        self.assertFalse((self.base / "queried").exists())

    def test_preview_install_and_remove(self):
        self.setup()
        self.setup("--check", fail=True)
        self.assertFalse((self.root / ".agents").exists())
        self.assertFalse((self.base / ".local").exists())
        (self.root / "AGENTS.md").write_text("mine")
        self.setup("--ensure")
        first = self.link.lstat()
        self.setup("--ensure")
        self.setup("--check")
        self.assertEqual(first.st_ctime_ns, self.link.lstat().st_ctime_ns)
        self.assertFalse((self.root / ".codex").exists())
        self.setup("--remove")
        self.assertFalse(self.link.is_symlink())
        self.assertEqual((self.root / "AGENTS.md").read_text(), "mine")

    def test_prevent_duplicate_nested_skill(self):
        path = self.root / "sub/.agents/skills/also/SKILL.md"
        path.parent.mkdir(parents=True)
        path.write_text("---\nname: ardora-native-tests\ndescription: Already present\n---\n")
        self.git("add", "sub")
        self.setup("--ensure", fail=True)
        self.assertFalse(self.link.is_symlink())

    def test_conflicting_remote(self):
        self.git("remote", "add", "upstream", "git@github.com:inet-framework/inet.git")
        self.setup("--ensure", fail=True)
        self.setup("--ensure", "--profile", "ardora-default")
        self.setup("--check")

    def test_launcher(self):
        fake = self.base / "code"
        fake.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$HOME/launched"\n')
        fake.chmod(0o755)
        self.env["PATH"] = str(self.base) + ":" + self.env["PATH"]
        self.cmd(TOOLS / "bin/worktree-open", self.root)
        log = self.base / "launched"
        self.assertEqual(log.read_text().splitlines(), ["--new-window", str(self.root)])
        log.unlink()
        self.link.unlink()
        self.link.write_text("manual edit")
        self.cmd(TOOLS / "bin/worktree-open", self.root, fail=True)
        self.assertFalse(log.exists())

    def test_removal_interruption_and_offline_source(self):
        self.setup("--ensure")
        with patch.dict(os.environ, self.env, clear=True):
            api = runpy.run_path(str(PROGRAM))
            with patch.dict(api["apply"].__globals__, validate_links=lambda *args: (_ for _ in ()).throw(InterruptedError())):
                with patch("sys.argv", [str(PROGRAM), "--remove", str(self.root)]), contextlib.redirect_stdout(io.StringIO()):
                    with self.assertRaises(InterruptedError):
                        api["main"]()
        self.setup("--recover")
        self.setup("--check")
        cfg = json.loads(self.config.read_text())
        cfg["profiles"].clear()
        self.config.write_text(json.dumps(cfg))
        self.setup("--remove")
        self.assertFalse(self.link.is_symlink())

    def test_postcommit_cleanup(self):
        self.setup("--ensure")
        with patch.dict(os.environ, self.env, clear=True):
            api = runpy.run_path(str(PROGRAM))
            with patch.dict(api["apply"].__globals__, recover=lambda *args: (_ for _ in ()).throw(InterruptedError())):
                with patch("sys.argv", [str(PROGRAM), "--remove", str(self.root)]), contextlib.redirect_stdout(io.StringIO()):
                    with self.assertRaises(InterruptedError):
                        api["main"]()
        self.setup("--recover")
        self.assertEqual(list(self.link.parent.iterdir()), [])
        self.setup("--recover")

    def test_missing_and_replaced(self):
        self.setup("--ensure")
        self.link.unlink()
        self.setup("--check", fail=True)
        self.setup("--ensure")
        target = self.link.readlink()
        self.link.unlink()
        self.link.symlink_to(target)
        self.setup("--remove", fail=True)
        self.assertEqual(self.link.readlink(), target)

    def test_redirected_parent_and_collision(self):
        folder = self.root / ".agents"
        folder.symlink_to(self.base)
        self.setup("--ensure", fail=True)
        folder.unlink()
        self.link.parent.mkdir(parents=True)
        self.link.symlink_to(self.base / "missing")
        self.setup("--ensure", fail=True)
        self.assertTrue(self.link.is_symlink())
        self.assertEqual(list(self.link.parent.iterdir()), [self.link])

    def test_unknown_and_redirected_git(self):
        other = self.base / "other"
        self.cmd("git", "init", "-q", other)
        self.cmd(PROGRAM, "--ensure", other, fail=True)
        self.env["GIT_DIR"] = str(other / ".git")
        self.setup("--ensure", fail=True)
        self.assertFalse((other / ".agents").exists())

    def test_tracked_switch(self):
        original = self.git("branch", "--show-current").strip()
        self.git("switch", "-qc", "collision")
        self.link.mkdir(parents=True)
        (self.link / "owned").write_text("tracked")
        self.git("add", ".agents")
        self.git("-c", "user.name=Test", "-c", "user.email=t@example.org", "commit", "-qm", "tracked")
        self.git("switch", "-q", original)
        self.setup("--ensure")
        self.setup("--add-excludes")
        self.git("switch", "-q", "collision")
        self.setup("--ensure", fail=True)
        self.assertEqual((self.link / "owned").read_text(), "tracked")
        self.git("switch", "-q", original)
        self.setup("--ensure")
        self.setup("--check")

    def test_linked_trees_and_shared_rules(self):
        tree = self.base / "other"
        self.git("worktree", "add", "--detach", tree)
        exclude = self.root / ".git/info/exclude"
        original = exclude.read_bytes()
        with concurrent.futures.ThreadPoolExecutor(3) as pool:
            list(pool.map(lambda p: self.cmd(PROGRAM, "--ensure", p), [tree, self.root, tree]))
        self.setup("--add-excludes")
        self.setup("--remove")
        self.setup("--prune-excludes")
        self.assertNotEqual(exclude.read_bytes(), original)
        moved = self.base / "deep/moved"
        moved.parent.mkdir()
        self.git("worktree", "move", tree, moved)
        self.cmd(PROGRAM, "--check", moved, fail=True)
        self.cmd(PROGRAM, "--repair", moved)
        self.cmd(PROGRAM, "--check", moved)
        self.cmd(PROGRAM, "--remove", moved)
        self.setup("--prune-excludes")
        self.assertEqual(exclude.read_bytes(), original)

    def test_snapshot_and_drift(self):
        self.setup("--snapshot", "v1")
        self.setup("--ensure", "--mode", "pinned", "--pin", "v1")
        self.setup("--check")
        self.assertIn("pins", self.link.resolve().parts)
        self.env["ARDORA_STANDARDS_PROCESSOR"] = "/missing"
        self.setup("--check", fail=True)
        del self.env["ARDORA_STANDARDS_PROCESSOR"]
        path = self.link / "SKILL.md"
        path.chmod(0o600)
        path.write_text("changed")
        self.setup("--ensure", fail=True)
        self.setup("--remove")

    def test_interruption_before_publication(self):
        with patch.dict(os.environ, self.env, clear=True):
            api = runpy.run_path(str(PROGRAM))
            with patch.dict(api["apply"].__globals__, validate_links=lambda *args: (_ for _ in ()).throw(InterruptedError())):
                with patch("sys.argv", [str(PROGRAM), "--ensure", str(self.root)]), contextlib.redirect_stdout(io.StringIO()):
                    with self.assertRaises(InterruptedError):
                        api["main"]()
        self.setup("--ensure", fail=True)
        self.setup("--recover")
        self.setup("--recover")
        self.assertFalse(self.link.is_symlink())
        self.setup("--ensure")
        self.setup("--check")
