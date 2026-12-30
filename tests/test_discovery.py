import hashlib
from pathlib import Path
import runpy
import tempfile
import unittest


discovery_errors = runpy.run_path(str(Path(__file__).resolve().parents[1] / "discovery.py"))["discovery_errors"]


class DiscoveryTests(unittest.TestCase):
    def test_workspace_source_must_match_even_when_names_and_contents_match(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            source.write_text("same")
            link = root / "link"
            link.symlink_to(source)
            other = root / "other"
            other.write_bytes(source.read_bytes())
            expected = {"project": link}
            entry = {"name": "project", "path": str(source)}
            self.assertFalse(discovery_errors(expected, [entry]))
            self.assertFalse(discovery_errors(expected, [dict(entry, path=str(link))]))
            errors = discovery_errors(expected, [dict(entry, enabled=False), dict(entry, path=str(other))])
            self.assertEqual(errors, {"project": {"expected": str(source), "actual": str(other)}})

    def test_duplicates_include_user_skills_and_ignore_disabled_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            expected = {"project": root / "project"}
            expected["project"].touch()
            skills = [{"name": "project", "path": str(root / "project")}]
            for filename in ("first", "second"):
                path = root / filename
                path.write_bytes(b"same")
                skills.append({"name": "global", "path": str(path)})
            digest = hashlib.sha256(b"same").hexdigest()
            self.assertEqual(discovery_errors(expected, skills),
                             {"global": [(s["path"], digest) for s in skills[1:]]})
            skills[-1]["enabled"] = False
            self.assertFalse(discovery_errors(expected, skills))
            skills[0]["enabled"] = False
            self.assertEqual(discovery_errors(expected, skills), {"project": "missing"})
