"""Exercise both consumers using the same sibling layout as setup-project."""
import json
from pathlib import Path
import runpy
import tempfile
import unittest


WORKSPACE = Path(__file__).resolve().parents[2]
INSTALLER = runpy.run_path(str(WORKSPACE / "worktree-tools/bin/setup-project"))


class ProfileTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        guidance = self.root / "doc/project/README.md"
        guidance.parent.mkdir(parents=True)
        guidance.touch()
        self.shared = WORKSPACE / "simulation-skills"
        self.common = json.loads((self.shared / "profile.json").read_text())

    def selection(self, family):
        project = WORKSPACE / (family + "-skills")
        profile = family + "-default"
        config = {"profiles": {profile: str(project)}, "shared": str(self.shared)}
        links = INSTALLER["source_map"](config, profile, self.root)
        skills = {path.name: path for rel, path in links.items() if rel.startswith(".agents/skills/")}
        for name in self.common["skills"]:
            self.assertEqual(self.shared / "skills" / name, skills[name])
        return skills

    def test_shared_inventory(self):
        names = {path.name for path in (self.shared / "skills").iterdir() if path.is_dir()}
        self.assertTrue(names)
        self.assertEqual(names, set(self.common["skills"]))
        self.assertLessEqual(set(self.common["resources"]), names)

    def test_ardora_profile(self):
        project = WORKSPACE / "ardora-skills"
        spec = json.loads((project / "worktree-profile.json").read_text())
        local = {p.name for p in (project / ".agents/skills").iterdir() if p.is_dir()}
        self.assertTrue(local)
        self.assertFalse(local.intersection(self.common["skills"]))
        self.assertCountEqual(local, spec["profiles"]["ardora-default"])
        self.assertLessEqual(set(spec["resources"]), local)
        self.assertEqual(local | set(self.common["skills"]), set(self.selection("ardora")))

    def test_inet_profile(self):
        skills = self.selection("inet")
        self.assertNotIn("inet-agent-orchestration", skills)
        coordinator = skills["agent-orchestration"]
        self.assertEqual(INSTALLER["digest"](coordinator), INSTALLER["digest"](INSTALLER["SHIPPED_SKILL"]))
        self.assertIn("inet-project-guidance", skills)
        self.assertFalse(any(name.startswith("ardora-") for name in skills))
