#!/usr/bin/env bash
set -euo pipefail
recording_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
recording_sandbox="$(mktemp -d)"
trap 'rm -rf "$recording_sandbox"' EXIT
cd "$recording_sandbox"
source "$recording_root/git-splice/docs/05-comparisons/scrut-setup.sh"
fish --private --no-config --init-command "source \"$recording_root/talks/recordings/terminal.fish\""
