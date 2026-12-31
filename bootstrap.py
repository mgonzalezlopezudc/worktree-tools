#!/usr/bin/python3
"""Preview or install a matched set of worktree tools and skill collections."""
import argparse
import json
import os
from pathlib import Path
import re
import runpy
import shlex
import shutil
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
PROJECT = HERE / "bin/setup-project"
GITHUB = "https://github.com/mgonzalezlopezudc/"


def run(*args, **kwargs):
    subprocess.run(args, check=True, **kwargs)


def clean_detached(git, path):
    return not git(path, "branch", "--show-current") and not git(path, "status", "--porcelain")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=HERE.parent)
    parser.add_argument("--bin-dir", type=Path, default=Path.home() / "bin")
    parser.add_argument("--inet", type=Path)
    parser.add_argument("--rodas", type=Path)
    parser.add_argument("--ardora", type=Path)
    parser.add_argument("--ardora-inet-root", type=Path)
    parser.add_argument("--update", action="store_true", help="allow changing clean detached companions")
    parser.add_argument("--apply", action="store_true", help="perform the previewed operations")
    args = parser.parse_args()
    if args.ardora_inet_root and not args.ardora:
        parser.error("--ardora-inet-root requires --ardora")
    if sys.version_info < (3, 11):
        parser.error("Python 3.11 or newer is required")
    overrides = {"GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE",
                 "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES"} & os.environ.keys()
    if overrides:
        parser.error(f"unset Git overrides {sorted(overrides)}")
    run("/usr/bin/python3", "-c", "import yaml")
    run("python3", "-c", "import yaml; from jsonschema import Draft202012Validator")
    installer = runpy.run_path(str(PROJECT))
    git = installer["git"]
    ws = args.workspace.resolve()
    commands = args.bin_dir.resolve()
    pins = json.loads((HERE / "companions.json").read_text())
    if set(pins) != {"inet-skills", "ardora-skills", "simulation-skills", "standards-tools"}:
        parser.error("unexpected companion set")
    cfg = installer["read"](installer["CONFIG"], {})
    if Path(cfg.get("shared", ws / "simulation-skills")).resolve() != ws / "simulation-skills":
        parser.error("shared skills use another workspace, choose a separate XDG_CONFIG_HOME")
    # A relocated collection can retain a sibling link for existing tools.
    # Only the independently registered absolute checkout may be updated.
    ardora_skills = ws / "ardora-skills"
    if ardora_skills.is_symlink():
        registered = cfg.get("profiles", {}).get("ardora-default")
        if not registered or str(ardora_skills.resolve(strict=True)) != registered:
            parser.error(f"unexpected checkout {ardora_skills}")
        ardora_skills = Path(registered)
    for key in ("ardora-default", "inet-default", "inet-walkthrough", "rodas-default"):
        family = key.split("-")[0]
        expected = HERE / "profiles" / family if family == "rodas" else ws / (family + "-skills")
        if key == "ardora-default":
            expected = ardora_skills
        current = cfg.get("profiles", {}).get(key, expected)
        if Path(current).resolve() != expected:
            parser.error(f"existing {key} uses {current}, choose a separate XDG_CONFIG_HOME")

    configure = [sys.executable, HERE / "configure.py", "--workspace", ws]
    projects = {}
    registrations = set()
    for family in ("inet", "ardora", "rodas"):
        checkout = getattr(args, family)
        if checkout:
            root, _, common = installer["repository"](checkout)
            previous = cfg.get("repositories", {}).get(str(common))
            if previous and (previous["family"] != family or previous["identity"] != installer["identity"](common)):
                parser.error(f"conflicting registration for {root}")
            if common in registrations:
                parser.error("select distinct Git repositories for each project")
            registrations.add(common)
            projects[root] = family
            configure.extend(["--" + family, root])
    if args.ardora_inet_root:
        dep = args.ardora_inet_root.resolve()
        if not all((dep / p).is_file() for p in ("bin/inet", "setenv", "src/libINET.so")):
            parser.error(f"expected a built release INET root at {dep}")
        configure.extend(["--ardora-inet-root", dep])

    links = {name: HERE / "bin" / name for name in ("setup-project", "worktree-open", "setup-worktrees.sh")}
    links["inet_spec"] = ws / "inet-skills/bin/inet_spec"
    links["process-standards"] = ws / "standards-tools/bin/process-standards"
    planned = []
    for name, revision in pins.items():
        if not re.fullmatch("[0-9a-f]{40}", revision):
            parser.error(f"invalid revision for {name}")
        path = ardora_skills if name == "ardora-skills" else ws / name
        url = GITHUB + name + ".git"
        if not os.path.lexists(path):
            print("Clone", path, revision)
            planned.append((path, url, revision, None))
            continue
        if path.is_symlink() or installer["repository"](path)[0] != path:
            parser.error(f"unexpected checkout {path}")
        if git(path, "config", "--get", "remote.origin.url").removesuffix(".git") != url.removesuffix(".git"):
            parser.error(f"unexpected origin at {path}")
        if git(path, "status", "--porcelain"):
            parser.error(f"local changes at {path}")
        current = git(path, "rev-parse", "HEAD")
        if current == revision:
            print("Keep", path, revision)
            continue
        if not args.update or git(path, "branch", "--show-current"):
            parser.error(f"{path} differs from {revision}. Updates require --update and a detached HEAD")
        print("Update", path, current, "->", revision)
        planned.append((path, url, revision, current))

    for name, src in links.items():
        dst = commands / name
        if os.path.lexists(dst):
            if not dst.is_symlink() or dst.resolve() != src:
                parser.error(f"occupied command {dst}")
        else:
            print("Link", dst, "->", src)
    legacy = commands / "inet_process_standards"
    old_target = ws / "standards-tools/bin" / legacy.name
    migrate = legacy.is_symlink() and legacy.readlink() == old_target
    if migrate:
        print("Remove superseded link", legacy)
    skill = installer["global_skill_path"]()
    source = installer["SHIPPED_SKILL"]
    digest = installer["digest"]
    shipped = digest(source)
    receipt = skill.parents[1] / ".worktree-tools-orchestration.sha256"
    if receipt.is_symlink():
        parser.error(f"unexpected linked receipt {receipt}")
    previous = receipt.read_text().strip() if receipt.exists() else None
    installed = digest(installer["orchestration_source"]()) if os.path.lexists(skill) else None
    if installed is None:
        action = "Install"
    elif installed == shipped:
        action = "Keep"
    elif installed == previous:
        action = "Upgrade"
    else:
        action = "Preserve"
        print("Local orchestration differs from distribution. Compare with", source)
    print(action, skill)
    planned_digest = installed if action == "Preserve" else shipped
    conflicts = list(installer["incompatible_orchestration_pins"](skill, planned_digest, projects))
    if conflicts:
        parser.error("incompatible active orchestration snapshots in " + ", ".join(map(str, conflicts))
                     + ". Use the previous installer to run setup-project --repair --mode live PATH "
                     "for each tree before upgrading. Keep the original snapshots for reproduction.")
    guidance = skill.parents[1] / "AGENTS.md"
    if guidance.is_symlink():
        parser.error(f"refusing to edit linked guidance {guidance}")
    rule = ("- In any project registered with worktree-tools, use `agent-orchestration` when deciding "
            "how to split complex work, delegating tasks or coordinating independent review. "
            "Follow the project's own specialist and verification instructions. Keep routine work local.")
    if not guidance.exists() or "`agent-orchestration`" not in guidance.read_text():
        print("Add registered project guidance to", guidance)
    print("Configure", installer["CONFIG"], shlex.join(map(str, configure[2:])))
    for root, family in projects.items():
        print("Ensure and check", root)
        if family == "rodas":
            print("Add Git exclusions for managed skill links across all worktrees of", root)
    print('Shell setup: export PATH=' + shlex.quote(str(commands)) + ':"$PATH"')
    if not args.apply:
        print("Preview only. Repeat with --apply to install.")
        return

    sys.stdout.flush()
    ws.mkdir(parents=True, exist_ok=True)
    for path, url, revision, current in planned:
        if current is None:
            with tempfile.TemporaryDirectory(dir=ws) as temp:
                clone = Path(temp) / path.name
                run("git", "clone", "--quiet", "--no-checkout", url, clone)
                run("git", "-C", clone, "checkout", "--quiet", "--detach", revision)
                if os.path.lexists(path):
                    parser.error(f"destination appeared during clone: {path}")
                clone.rename(path)
        else:
            run("git", "-C", path, "fetch", "--quiet", "origin", revision)
            if git(path, "rev-parse", "HEAD") != current or not clean_detached(git, path):
                parser.error(f"checkout changed during update: {path}")
            run("git", "-C", path, "checkout", "--detach", "--no-overwrite-ignore", revision)

    run(sys.executable, HERE / "sync-bundles.py", "--workspace", ws)
    for src in links.values():
        if not src.is_file() or not os.access(src, os.X_OK):
            parser.error(f"missing executable {src}")
    if action in ("Install", "Upgrade"):
        skill.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=skill.parents[1]) as temp:
            staged = Path(temp) / skill.name
            shutil.copytree(source, staged)
            if digest(staged) != shipped:
                parser.error("orchestration source changed during installation")
            backup = skill.parents[1] / ".worktree-tools-orchestration.backup"
            if action == "Upgrade":
                if os.path.lexists(backup) or digest(skill) != installed:
                    parser.error(f"check existing backup or changed installation at {skill}")
                skill.rename(backup)
            elif os.path.lexists(skill) or os.path.lexists(backup):
                parser.error(f"check existing installation or backup at {skill}")
            try:
                staged.rename(skill)
            except BaseException:
                if action == "Upgrade":
                    backup.rename(skill)
                raise
            if action == "Upgrade":
                shutil.rmtree(backup)
    if action != "Preserve" and previous != shipped:
        installer["atomic"](receipt, (shipped + "\n").encode())
    if not guidance.exists() or "`agent-orchestration`" not in guidance.read_text():
        with guidance.open("a") as stream:
            stream.write(("\n\n" if stream.tell() else "") + rule + "\n")
    run(*configure, "--apply", stdout=subprocess.DEVNULL)
    commands.mkdir(parents=True, exist_ok=True)
    for name, src in links.items():
        dst = commands / name
        if dst.is_symlink():
            if dst.resolve() != src:
                parser.error(f"changed command {dst}")
        else:
            dst.symlink_to(src)
    if migrate and legacy.is_symlink() and legacy.readlink() == old_target:
        legacy.unlink()
    os.environ["PATH"] = str(commands) + os.pathsep + os.environ["PATH"]
    for root, family in projects.items():
        run(PROJECT, "--ensure", root)
        if family == "rodas":
            # Untracked links make tests/run-changed select every native fixture.
            run(PROJECT, "--add-excludes", root)
        run(PROJECT, "--check", root)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"Bootstrap stopped: {error}")
