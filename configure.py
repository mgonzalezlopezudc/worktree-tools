#!/usr/bin/env python3
"""Register explicitly named repositories, checking their Git directories."""
import argparse
import json
from pathlib import Path
import runpy

here = Path(__file__).resolve().parent
tool = runpy.run_path(str(here / "bin/setup-project"))
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--workspace", type=Path, default=here.parent)
parser.add_argument("--inet", type=Path)
parser.add_argument("--rodas", type=Path)
parser.add_argument("--ardora", type=Path)
parser.add_argument("--ardora-inet-root", type=Path, help="preferred built INET for this ARDORA repository")
parser.add_argument("--apply", action="store_true")
args = parser.parse_args()
if args.ardora_inet_root and not args.ardora:
    parser.error("--ardora-inet-root requires --ardora")
ws = args.workspace.resolve()
cfg = tool["read"](tool["CONFIG"], {"profiles": {}, "repositories": {}, "remotes": {}})
cfg.setdefault("shared", str(ws / "simulation-skills"))
if "inputs" not in cfg:
    # Snapshots hash the archive itself, even when it moved to another disk.
    cfg["inputs"] = [
        str(ws / "standards-tools"),
        str((ws / "ardora-standards").resolve()),
        str(ws / "inet-standards"),
        str(ws / "inet-skills/bin/inet_spec"),
        str(ws / "inet-skills/python/inet/spec"),
    ]
for family in ("inet", "ardora", "rodas"):
    project = here / "profiles" / family if family == "rodas" else ws / (family + "-skills")
    if family == "ardora":
        # Bootstrap checks the workspace link against this registered target.
        project = Path(cfg["profiles"].get("ardora-default", project)).resolve()
    spec = tool["read"](project / "worktree-profile.json")
    for profile in spec["profiles"]:
        cfg["profiles"].setdefault(profile, str(project))
    checkout = getattr(args, family)
    if checkout:
        root, private, common = tool["repository"](checkout)
        entry = dict(family=family, identity=tool["identity"](common), profile=family + "-default")
        previous = cfg["repositories"].get(str(common))
        if previous and any(previous.get(k) != v for k, v in entry.items()):
            parser.error("existing registration differs, review config manually")
        entry = cfg["repositories"].setdefault(str(common), entry)
        if family == "ardora" and args.ardora_inet_root:
            dep = args.ardora_inet_root.resolve()
            if not all((dep / p).is_file() for p in ("bin/inet", "setenv", "src/libINET.so")):
                parser.error(f"expected a built release INET root at {dep}")
            entry["inet_root"] = str(dep)
for url, family in {"github.com/mgonzalezlopezudc/inet":"inet", "github.com/inet-framework/inet":"inet",
                    "github.com/mgonzalezlopezudc/rodas":"rodas", "github.com/mgonzalezlopezudc/ardora":"ardora"}.items():
    cfg["remotes"].setdefault(url, family)
print(json.dumps(cfg, indent=2))
if args.apply:
    tool["save"](tool["CONFIG"], cfg)
