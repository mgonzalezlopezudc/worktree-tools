#!/usr/bin/python3
"""Check or refresh INET's portable copies of shared skills and standards tools."""
import argparse
import filecmp
import json
from pathlib import Path
import shutil
import subprocess
import sys

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--apply", action="store_true", help="copy into clean, tracked fallback paths")
parser.add_argument("--workspace", type=Path, default=Path(__file__).resolve().parents[1])
opts = parser.parse_args()
ws = opts.workspace.resolve()
inet = ws / "inet-skills"
pairs = [(ws / "standards-tools", inet, Path("bin/inet_process_standards"))]
shared_names = set(json.loads((ws / "simulation-skills/profile.json").read_text())["skills"])
for source, target in [(ws / "standards-tools/python/inet/standards", inet / "python/inet/standards"),
                       (ws / "simulation-skills/skills", inet / ".agents/skills")]:
    def inventory(folder):
        return {p.relative_to(folder) for p in folder.rglob("*")
                if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
                and (source.name != "skills" or p.relative_to(folder).parts[0] in shared_names)}

    original, bundled = inventory(source), inventory(target)
    if bundled - original:
        sys.exit(f"Review bundle-only paths before syncing: {sorted(map(str, bundled - original))}")
    pairs.extend((source, target, rel) for rel in sorted(original))
changes = []
for source, target, rel in pairs:
    src, dst = source / rel, target / rel
    if src.resolve() != src or dst.resolve() != dst:
        sys.exit(f"unexpected link {rel}")
    if not dst.exists() or not filecmp.cmp(src, dst, shallow=False) or (src.stat().st_mode ^ dst.stat().st_mode) & 0o111:
        print(src, "->", dst)
        changes.append((src, dst))
if changes and not opts.apply:
    sys.exit("Shared source differs from the INET bundle")
for src, dst in changes:
    relative = dst.relative_to(inet)
    subprocess.run(["git", "diff", "--cached", "--quiet", "HEAD", "--", relative], cwd=inet, check=True)
    subprocess.run(["git", "diff", "--quiet", "--", relative], cwd=inet, check=True)
    if dst.exists():
        subprocess.run(["git", "ls-files", "--error-unmatch", "--", relative], cwd=inet, check=True)
for src, dst in changes:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
print(len(pairs), "bundled files checked")
