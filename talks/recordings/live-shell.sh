#!/usr/bin/env bash
set -euo pipefail
recording_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
recording_sandbox="$(mktemp -d)"
trap 'rm -rf "$recording_sandbox"' EXIT
cd "$recording_sandbox"
fish --private --no-config --init-command "source \"$recording_root/talks/recordings/terminal.fish\""
