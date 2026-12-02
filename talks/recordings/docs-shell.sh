#!/usr/bin/env bash
# Usage: docs-shell.sh <scrut-setup.sh>
# Builds a docs page's repositories, as its hidden first scrut block does,
# in a sandbox, then hands over to the recording's fish.
set -euo pipefail
recording_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
recording_setup="$recording_root/$1"
recording_sandbox="$(mktemp -d)"
trap 'rm -rf "$recording_sandbox"' EXIT
cd "$recording_sandbox"
source "$recording_setup"
fish --private --no-config --init-command "source \"$recording_root/talks/recordings/terminal.fish\""
