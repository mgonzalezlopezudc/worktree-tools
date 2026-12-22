#!/usr/bin/python3
"""Archive verified legacy INET skills, preserving bindings and project settings."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import uuid

tool = runpy.run_path(str(Path(__file__).resolve().parent / "bin/setup-project"))
require, read, save = (tool[k] for k in ("require", "read", "save"))
parts = ("skills", "references", "scripts", "schemas")


def inventory(folder):
    result = {}
    for p in sorted(folder.rglob("*")):
        require(not p.is_symlink() and (p.is_dir() or p.is_file()), f"unexpected entry {p}")
        result[str(p.relative_to(folder))] = [p.stat().st_mode,
            hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None]
    return result


def verify(source, revision, agents):
    records = subprocess.check_output(["git", "-C", source, "ls-tree", "-r", "-z", revision,
                                       "--", *[".agents/" + part for part in parts]])
    expected = {}
    for line in records.decode().strip("\0").split("\0"):
        header, path = line.split("\t", 1)
        mode, kind, oid = header.split()
        require(kind == "blob" and mode in ("100644", "100755"), f"unexpected object {path}")
        expected[path] = (oid, mode == "100755")
    entries = {}
    for name in parts:
        folder = agents / name
        require(folder.is_dir() and not folder.is_symlink(), f"expected real directory {folder}")
        entries[name] = inventory(folder)
        for rel, (mode, content) in entries[name].items():
            if content is None or ("__pycache__" in Path(rel).parts and rel.endswith(".pyc")):
                continue
            path = ".agents/" + name + "/" + rel
            oid = subprocess.check_output(["git", "-C", source, "hash-object", "--no-filters",
                                            folder / rel], text=True).strip()
            require(expected.pop(path, None) == (oid, bool(mode & 0o111)), f"unverified file {path}")
    require(not expected, f"missing legacy files {list(expected)[:3]}")
    return entries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path")
    parser.add_argument("--revision")
    parser.add_argument("--restore", type=Path)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    root, private, common = tool["repository"](args.path)
    cfg = read(tool["CONFIG"])
    entry = cfg["repositories"][str(common)]
    require(entry["family"] == "inet" and entry["identity"] == tool["identity"](common), "wrong project")
    source = Path(cfg["profiles"]["inet-default"])
    agents = root / ".agents"
    require(agents.is_dir() and not agents.is_symlink(), "invalid .agents directory")
    with tool["lock"](common, False, False), tool["lock"](root, True, False):
        base = tool["STATE"] / tool["identity"](common)
        state = base / ("tree-" + tool["identity"](private) + ".json")
        require(not read(state, {}).get("active") and not list(base.glob("*.pending")),
                "remove managed links or recover first")
        paths = tool["tracked"](root)
        for name in parts:
            tool["vacant_git"](".agents/" + name, paths)
        if args.restore:
            folder = args.restore.resolve(strict=True)
            data = read(folder / "backup.json")
            require(data["root"] == str(root) and data["identity"] == tool["identity"](root), "wrong target")
        else:
            require(args.revision, "supply the verified deployment revision")
            revision = tool["git"](source, "rev-parse", "--verify", "--end-of-options", args.revision + "^{commit}")
            entries = verify(source, revision, agents)
            data = dict(root=str(root), identity=tool["identity"](root), revision=revision, entries=entries)
            folder = base / "legacy" / uuid.uuid4().hex
            if args.apply:
                folder.mkdir(parents=True, mode=0o700)
                save(folder / "backup.json", data)
        print("Restore" if args.restore else "Archive", folder, flush=True)
        for name in parts:
            src, dst = agents / name, folder / name
            if args.restore:
                src, dst = dst, src
                if not os.path.lexists(src):
                    require(dst.is_dir() and inventory(dst) == data["entries"][name], f"missing backup {name}")
                    continue
            require(src.is_dir() and not src.is_symlink() and inventory(src) == data["entries"][name],
                    f"changed source {src}")
            require(not os.path.lexists(dst) or (args.restore and dst.is_dir() and
                    not dst.is_symlink() and not any(dst.iterdir())), f"occupied {dst}")
            print(src, "->", dst)
            if args.apply:
                require(src.stat().st_dev == dst.parent.stat().st_dev, "backup requires same filesystem")
                if dst.exists():
                    dst.rmdir()
                src.rename(dst)
                tool["sync_dir"](dst.parent)
                tool["sync_dir"](src.parent)


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, ValueError, subprocess.CalledProcessError) as err:
        sys.exit(f"Migration stopped: {err}")
