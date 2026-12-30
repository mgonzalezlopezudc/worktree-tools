"""Check runtime discovery with a local Codex app-server, without starting a turn."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import subprocess
import sys


def request(server, method, params, number=None):
    msg = dict(method=method, params=params)
    if number is not None:
        msg["id"] = number
    print(json.dumps(msg), file=server.stdin, flush=True)
    if number is None:
        return
    for line in server.stdout:
        reply = json.loads(line)
        if reply.get("id") == number:
            if "error" in reply:
                raise RuntimeError(reply["error"])
            return reply["result"]
    raise RuntimeError("app-server closed")


def discovery_errors(expected, skills):
    paths = defaultdict(list)
    for skill in skills:
        if skill.get("enabled", True):
            paths[skill["name"]].append(Path(skill["path"]))
    errors = {name: "missing" for name in sorted(expected.keys() - paths.keys())}
    for name, entries in paths.items():
        if len(entries) > 1:
            errors[name] = [
                (str(path), hashlib.sha256(path.read_bytes()).hexdigest()) for path in entries
            ]
        elif name in expected:
            target = expected[name].resolve(strict=True)
            actual = entries[0].resolve()
            if actual != target:
                errors[name] = {"expected": str(target), "actual": str(actual)}
    return errors


def main():
    roots = [str(Path(p).resolve()) for p in sys.argv[1:]]
    if not roots:
        sys.exit("Supply one or more checkout paths")
    # A missing link would otherwise disappear from both sides of the comparison.
    for root in roots:
        result = subprocess.run([Path(__file__).resolve().parent / "bin/setup-project", "--check", "--", root])
        if result.returncode:
            sys.exit(result.returncode)
    with subprocess.Popen(["codex", "app-server"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True) as server:
        try:
            request(server, "initialize", {"clientInfo": {"name": "skill_check", "version": "1.0"}}, 1)
            request(server, "initialized", {})
            data = request(server, "skills/list", {"cwds": roots, "forceReload": True}, 2)["data"]
            if set(roots) != {item["cwd"] for item in data}:
                sys.exit("Incomplete response")
            for item in data:
                cwd = Path(item["cwd"])
                expected = {p.parent.name: p for p in (cwd / ".agents/skills").glob("*/SKILL.md")}
                errors = discovery_errors(expected, item["skills"])
                print(cwd, len(expected), "expected skills", errors or "OK")
                if not expected or errors or item["errors"]:
                    sys.exit(str(item["errors"]) if item["errors"] else "Skill discovery mismatch")
        finally:
            server.terminate()


if __name__ == "__main__":
    main()
