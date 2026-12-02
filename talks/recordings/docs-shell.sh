#!/usr/bin/env bash
# Usage: docs-shell.sh <docs page.md>
# Runs the page's hidden setup command, its first `$ source "$TESTDIR/…"`
# with any `>` lines continuing it, as scrut does, in a sandbox, then
# hands over to the recording's fish.
set -euo pipefail
recording_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
recording_page="$recording_root/$1"
TESTDIR="$(dirname "$recording_page")"
export TESTDIR
recording_setup="$(awk '
  started && /^> / { print substr($0, 3); next }
  started { exit }
  /^\$ source "\$TESTDIR\// { started = 1; print substr($0, 3) }
' "$recording_page")"
recording_sandbox="$(mktemp -d)"
trap 'rm -rf "$recording_sandbox"' EXIT
cd "$recording_sandbox"
set +eu
eval "$recording_setup" || exit
fish --private --no-config --init-command "source \"$recording_root/talks/recordings/terminal.fish\""
