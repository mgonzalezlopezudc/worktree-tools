# Open an INET, ARDORA or RODAS worktree

For a new installation, start with [Install on a new machine](#install-on-a-new-machine). The examples use the Bash variables defined there.

Use `worktree-open PATH` for development. It installs or checks the selected links, then opens a new VS Code window. For terminal work run `setup-project --ensure PATH` before starting Codex. Both commands require the worktree root. Start a fresh session after changing skills.

```bash
cd "$ardora"
git worktree add ../ardora-study -b study
worktree-open ../ardora-study
setup-project --check ../ardora-study
```

A plain Git checkout stays untouched. The compatibility command `setup-worktrees.sh` now prints usage or previews its explicit arguments. No hook, automatic direnv approval or archive copy runs.

Every registered profile uses `agent-orchestration` for delegation and independent review. Bootstrap installs the [shared skill](skills/agent-orchestration/SKILL.md) under `${CODEX_HOME:-$HOME/.codex}/skills` and adds a routing instruction to the user’s Codex `AGENTS.md` if absent. It preserves existing skill customizations. Without bootstrap, setup links to the shared skill in this repository when no user installation exists.

The canonical distribution lives in `worktree-tools/skills/agent-orchestration`. Bootstrap records its installed digest in `.worktree-tools-orchestration.sha256` under the Codex home. A later installation upgrades an unchanged managed copy and preserves a customized or unrecognized copy with a diagnostic. An identical existing copy receives a receipt. Keep the portable INET copy synchronized. The profile tests compare the two distributions.

Run `setup-project --ensure PATH` to refresh an existing worktree. This also replaces the managed `inet-agent-orchestration` link with `agent-orchestration` when that rename is the only selection change. Other selection changes require explicit repair.

Before upgrading, bootstrap checks active pinned worktrees in the current worktree-tools state directory, including trees omitted from the command. An active legacy coordinator or a conflicting pin on the shared skill stops preview and installation before any companions change. For each reported worktree, use the previous installer to run `setup-project --repair --mode live PATH`, then repeat bootstrap. This leaves the original snapshot intact.

Snapshots record the coordinator digest separately. Activation verifies the digest before linking the global skill. Older snapshots that contain a copy of `agent-orchestration` require a matching installed version. Snapshots that depend on the retired `inet-agent-orchestration` cannot be activated with this installer. Keep the original snapshot for reproduction with the old installer. For current work, create a new snapshot with `setup-project --snapshot NEW_ID PATH` and activate it with `setup-project --repair --mode pinned --pin NEW_ID PATH`.

## Install on a new machine

Use Linux with Git, Bash, GNU coreutils and Python 3.11 or newer. The installer uses `/usr/bin/python3` with PyYAML. The commands on `PATH` use `python3` with PyYAML and jsonschema. On Ubuntu 24.04 these dependencies are available through `sudo apt install git python3 python3-yaml python3-jsonschema`. Install VS Code's `code` command for `worktree-open`. Install `poppler-utils` for local PDF processing. Simulator builds, OMNeT++ test runners and document archives are separate.

Run the following in Bash. Choose an absolute workspace path. Point `inet` and `ardora` at existing project roots you trust. For RODAS, include `--rodas "$ws/rodas"` in `install_args`. Omit project flags for checkouts you do not use. Without project flags the bootstrap installs only the tools and collection configuration.

```bash
ws="$HOME/projects"
inet="$ws/inet"
ardora="$ws/ardora"
tools="$ws/worktree-tools"
mkdir -p "$ws"
git clone https://github.com/mgonzalezlopezudc/worktree-tools.git "$tools"
git -C "$tools" rev-parse HEAD
install_args=(--workspace "$ws" --bin-dir "$HOME/bin" --inet "$inet" --ardora "$ardora")
/usr/bin/python3 "$tools/bootstrap.py" "${install_args[@]}"
```

Record the printed Git revision. To reproduce a known installation, use `git -C "$tools" switch --detach REVISION` before previewing. Review the clone destinations, command links and project paths. Then install and check the selected projects.

```bash
/usr/bin/python3 "$tools/bootstrap.py" "${install_args[@]}" --apply
export PATH="$HOME/bin:$PATH"
setup-project --check "$inet"
setup-project --check "$ardora"
```

Use the printed `PATH` command if you chose another bin directory. The script leaves shell startup files alone. By default it installs companions beside this repository and commands in `~/bin`. Each new clone uses the exact detached commit recorded in [companions.json](companions.json). The script compares the portable copies before registration and refuses conflicting command paths or profile locations. Keep the same workspace and bin options for future runs. Independent installations need separate bin directories and separate `XDG_CONFIG_HOME` and `XDG_STATE_HOME` settings.

Place local archives under `$ws/ardora-standards` and `$ws/inet-standards` for standards work. Live ARDORA lookups support `ARDORA_STANDARDS_ROOT` and `ARDORA_STANDARDS_PROCESSOR` overrides. Snapshot creation requires every configured external input to exist. For a separate compatible INET build, include `--ardora-inet-root PATH` together with `--ardora`.

## Upgrade or roll back

Close active skill sessions. Save the current installer revision and keep the original installation arguments. Use a clean tools checkout and a reviewed full commit ID for `target`. Update the installer first so it reads the matching companion revisions.

```bash
previous=$(git -C "$tools" rev-parse HEAD)
echo "$previous"
git -C "$tools" fetch origin
git -C "$tools" switch --detach "$target"
/usr/bin/python3 "$tools/bootstrap.py" "${install_args[@]}" --update
/usr/bin/python3 "$tools/bootstrap.py" "${install_args[@]}" --update --apply
```

Review the preview before applying. To roll back, set `target="$previous"` and repeat from the fetch command. Both revisions must include the bootstrap. Only clean detached companions at the expected origin can switch versions. Preserve developer branches and local changes in their own clones. If a change alters the skill selection, inspect `setup-project --repair --dry-run PATH` before applying `--repair` in each affected worktree.

The shared command is now `process-standards`. Bootstrap replaces the old `inet_process_standards` link only when it points directly to the previous launcher in the selected workspace. Update custom scripts to call the new command. Recreate any standards snapshots that depend on the previous processor path.

Each repository updates separately. A failed transfer can leave a mixture of revisions. Repeat the same installation after fixing the reported problem or switch back to the recorded revision and repeat with `--update --apply`. Check the selected projects again before resuming work. Rolling back tools leaves archives, simulator builds and project history intact.

## Register additional checkouts

A regular linked worktree inherits its registration. To register another clone with existing tools, preview the command below and repeat with `--apply`. Existing profile paths and snapshot inputs are preserved.

```bash
/usr/bin/python3 "$tools/configure.py" --workspace "$ws" --inet "$inet" --ardora "$ardora"
```

The configuration lives at `~/.config/worktree-tools/config.json`. Commands in the selected bin directory link to this collection's `bin/`, the shared standards processor and INET's feature validator. Ownership records, journals and pins live in `~/.local/state/worktree-tools/`. The tools respect XDG configuration and state locations. Keep these records when relocating a checkout. Review a changed common Git directory before updating the registration.

If you move `ardora-skills` and `ardora-standards` to another disk, leave symlinks at their original locations under `$ws`. For a fresh registration, preview and apply `configure.py` as shown above before running bootstrap. The preview should show the resolved skills directory in `profiles.ardora-default` and the resolved archive directory in `inputs`. Bootstrap checks that the skills link still points to the registered checkout.

Existing registrations keep their settings. After a move, update those two paths in the configuration and run `setup-project --repair --dry-run PATH` followed by `setup-project --repair PATH` for each managed ARDORA worktree. The live lookup helper looks for `standards-tools` beside the relocated skills directory. Link it there or set `ARDORA_STANDARDS_PROCESSOR` to the processor executable.

### Register RODAS

The bundled `rodas-default` profile selects six shared simulation skills for conformance, fixture review, run checks, event logs, result analysis and plotting. RODAS supplies its own tracked skills and project instructions.

With the tools already installed, preview the registration and apply it once for the repository.

```bash
ws="$HOME/workspace"
python3 "$ws/worktree-tools/configure.py" --rodas "$ws/rodas"
python3 "$ws/worktree-tools/configure.py" --rodas "$ws/rodas" --apply
setup-project --ensure "$ws/rodas"
setup-project --add-excludes --dry-run "$ws/rodas"
```

Review the listed paths, then apply the exclusions once per clone. They cover
the managed links in every linked worktree. Without them, the untracked links
cause `tests/run-changed` to select every native fixture. The installer already
performs this step when you use `bootstrap.py --rodas PATH --apply`.

```bash
setup-project --add-excludes "$ws/rodas"
worktree-open "$ws/rodas"
```

For each linked worktree, run `worktree-open .` from its root.

## Routine operations

| Command with root path last | Effect |
|---|---|
| `setup-project PATH` | Preview the selection. |
| `setup-project --ensure PATH` | Install missing links for the selected profile. |
| `setup-project --check PATH` | Check installed paths and show separate tool warnings. |
| `setup-project --repair --dry-run PATH` | Inspect target changes. Remove `--dry-run` to reconcile. After a move, rebind first and inspect again. |
| `setup-project --recover PATH` | Inspect the pending transaction and undo unpublished work or finish committed cleanup. Stop on conflicts. |
| `setup-project --remove PATH` | Remove verified links before retiring a tree. Keep sources and local settings. |

Check after switching branches or rebasing. Leave tracked paths alone. If Git removed an ignored link, restore it with `--ensure` once the destination is vacant again. Stop other writers during setup. Installer locks coordinate installer processes only.

Links use absolute paths. Avoid staging them. Preview `setup-project --add-excludes --dry-run PATH` before choosing to add exact local Git ignore rules. The rules affect all worktrees of that repository. Use `--prune-excludes` separately to remove released rules. Existing user exclusions stay intact. If a managed marker or rule changed or appears twice, review the file and restore each owned pair to its original lines before retrying. Checks include nested skills in Git-ignored directories because Codex can discover them. The preview lists exact changes. If a Git negation keeps a managed path visible, the installer reports the conflicting rule and leaves the exclusion file untouched.

The default INET selection includes the shared simulation methods and omits specialist settings, JANUS and the optional walkthrough. To select the walkthrough use `--repair --reassign --profile inet-walkthrough` on an existing installation with the tracked analyzer files. ARDORA uses `ardora-default`. Missing runners require their own environment. Check the actual libraries before simulation. A sibling INET checkout can have different visualization features even at the expected revision.

## Retire a linked worktree

While the tree exists, run `setup-project --remove PATH` before `git worktree remove PATH`. Keep shared exclusions until you have reviewed the remaining trees.

If Git already removed the tree, use its original absolute path and an existing checkout of the same repository. The command retires only the ownership record. It refuses occupied or registered paths, a surviving private Git directory and pending changes. For a moved tree use `--repair` at its new location instead.

```bash
cd "$ardora"
old="$(dirname "$ardora")/ardora-study"
setup-project --retire-missing "$old" --dry-run .
setup-project --retire-missing "$old" .
setup-project --prune-excludes --dry-run .
```

Review the proposed rules before running `setup-project --prune-excludes .`.

## Simulation environments

For INET, activate OMNeT++ and the current checkout in the same shell as the tests. This host has `opp_repl` revision `6da59a87` from the INET CI branch `github_ci` installed in `~/omnetpp/.venv`. A shell without that environment can report missing runners.

```bash
cd "$inet"
source "$HOME/omnetpp/setenv" -q && source ./setenv -q
setup-project --check .
```

For ARDORA, use the worktree's helper. Current checkouts activate both dependencies through their own `setenv`. Start in a clean shell for the checkout defaults, or supply matching `OMNETPP_ROOT` and `INET_ROOT` paths. Older checkouts that require prior framework activation use the explicit `INET_ROOT`, registered dependency or sibling `inet`, in that order. If `ARDORA_ROOT` selects another checkout, unset it or pass `--root PATH` to the helper before the command to select that tree deliberately.

```bash
cd "$ardora"
run="$PWD/.agents/skills/ardora-simulation/scripts/with-ardora"
cd tutorials/maritime
env -u INET_ROOT "$run" ardora --release -u Cmdenv -c Step1 -r 0 --result-dir="$(mktemp -d)"
```

The legacy registration on this host uses separate release and debug libraries at INET revision `fc85ff93b4` with `VisualizationOsg` enabled. The main INET checkout keeps its own feature selection. To rebuild the separate dependency, activate OMNeT++ and source that clone's `./setenv -q` from its root, then run `make makefiles && make -j4 MODE=release && make -j4 MODE=debug`. To change the registration, preview the command below and repeat with `--apply`. The selection applies to all linked ARDORA worktrees. Check compatibility again when changing branches.

```bash
/usr/bin/python3 "$tools/configure.py" --workspace "$ws" --ardora "$ardora" \
    --ardora-inet-root "$HOME/.local/share/worktree-tools/inet-fc85ff93b4-osg"
```

Each ARDORA worktree needs its own build for the selected mode. From its root, with any inherited `INET_ROOT` cleared, verify debug operation with the following commands. For release, substitute `release` in both commands that set `MODE`.

```bash
run="$PWD/.agents/skills/ardora-simulation/scripts/with-ardora"
"$run" make -j4 MODE=debug
MODE=debug "$run" tests/run-test tests/unit/VdesSlotClock_1.test
```

## Snapshots

```bash
setup-project --snapshot study-v1 .
setup-project --repair --mode pinned --pin study-v1 .
setup-project --check .
setup-project --repair --mode live .
```

Snapshot creation copies selected resources and records digests of the configured external inputs. The digest excludes the top-level `.git` entry of each external input so that Git bookkeeping alone cannot invalidate a pin. It does not duplicate the archives. Restore matching inputs if they change. The check rejects a missing or changed manifest checksum, stale content and inherited standards overrides. A checksum detects accidental edits. Keep the snapshot and checksum in trusted storage. Recreate older snapshots without checksums from verified sources under a fresh ID. It runs at setup and check time. Preserve the selected input versions and record the simulator, Python environment, model builds, study configuration and personal skills separately. A pin alone cannot freeze the entire machine.

ARDORA snapshots require exactly one canonical input directory named `ardora-standards` and one named `standards-tools`. The copied lookup helper uses those paths even if the shell environment changes later. Clear standards overrides before `--check`. Recreate older ARDORA snapshots that lack bound paths under a new ID. Input content is verified at setup and check time. Run the check again before relying on an archive that may have changed.

## Rehearsal and rollback

If `--recover` reports an ambiguous addition, inspect the reported link and the worktree's pending journal. A crash may have occurred before the installer recorded ownership. Preserve the entry by moving it to a vacant backup location outside the managed directories after confirming its identity and checking Git status. Run `--recover` again, then inspect the preview before reinstalling. Never delete an uncertain entry or edit the journal to force recovery.

Use `python3 migrate-inet.py PATH --revision SHA` to compare a legacy deployment against its original inet-skills revision. With `--apply` the command archives the verified skills, scripts, references and schemas in the state directory on the same filesystem. Keep the printed backup path. It leaves local instructions, bindings, settings, tools and archives in place. If interrupted, inspect the backup record and restore the moved entries before retrying.

For rollback, remove managed links first. Preview `python3 migrate-inet.py PATH --restore BACKUP` and add `--apply` only after verifying the destination. The restore refuses unexpected entries. Never run the archived recursive setup script on a managed tree.

## Checks

From this directory run `python3 -B -m unittest discover -s tests -v`, `python3 discovery.py ../inet ../ardora` and `python3 sync-bundles.py`. The discovery check first verifies each managed installation, then queries the installed Codex app-server without starting a conversation. It checks each expected name against the resolved target of its workspace link and reports duplicate enabled names across the whole catalog with paths and file hashes. For task selection and completion checks, use the [skill evaluation cases](tests/skill-evaluations.md). Validate VS Code permissions independently. The sync check compares the processor and every skill declared in `simulation-skills/profile.json` against the portable INET copies. Edit shared methods in `simulation-skills` and keep project launchers, evidence boundaries and reporting rules in the consumer skills. Use `--apply` only on reviewed changes with clean destinations. The sync command stops on bundle-only files, staged changes and local deletions. Review those differences separately.

For an alternate workspace pass `--workspace "$ws"` to `sync-bundles.py`. The test suite expects the four sibling repositories beside `worktree-tools`.

The [GitHub Actions workflow](.github/workflows/validate.yml) runs the installer suite and portable copy comparison with pinned sibling repositories. Profile tests resolve both default selections against a temporary project guidance file. Simulator commands are optional for these checks. When updating a companion, review the workflow’s `ref` against the proposed revision.
