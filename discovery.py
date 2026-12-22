"""Check runtime discovery with a local Codex app-server, without starting a turn."""
import json
from pathlib import Path
import subprocess
import sys


def request(method, params, number=None):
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
        request("initialize", {"clientInfo": {"name": "skill_check", "version": "1.0"}}, 1)
        request("initialized", {})
        data = request("skills/list", {"cwds": roots, "forceReload": True}, 2)["data"]
        if set(roots) != {item["cwd"] for item in data}:
            sys.exit("Incomplete response")
        for item in data:
            cwd = Path(item["cwd"])
            expected = {p.parent.name for p in (cwd / ".agents/skills").glob("*/SKILL.md")}
            found = [s["name"] for s in item["skills"] if s.get("enabled", True)]
            errors = {name: found.count(name) for name in expected if found.count(name) != 1}
            print(cwd, len(expected), "expected skills", errors or "OK")
            if not expected or errors or item["errors"]:
                sys.exit(str(item["errors"]))
    finally:
        server.terminate()
