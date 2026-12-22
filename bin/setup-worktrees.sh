#!/usr/bin/env bash
# Compatibility entry point. Never run setup over a list of implicit targets.
set -euo pipefail
if (( $# == 0 )); then
    echo 'Usage: setup-worktrees.sh PATH ... (preview only)'
    echo 'Use setup-project --ensure PATH to install or worktree-open PATH to open.'
    exit 0
fi
installer="$(dirname "$(realpath "$0")")/setup-project"
for tree in "$@"; do
    "$installer" -- "$tree"
done
