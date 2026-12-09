#!/usr/bin/env bash
# Usage: docs-shell.sh <docs page.md> <script>
# Runs the script, the commands of the page's scrut blocks before an
# example, in a sandbox, as scrut does with the page, then hands over to
# the recording's fish. Variables the commands set are exported, so the
# example sees them as scrut would.
set -euo pipefail
recording_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
recording_page="$recording_root/$1"
recording_script="$recording_root/$2"
TESTDIR="$(dirname "$recording_page")"
TESTFILE="$(basename "$recording_page")"
export TESTDIR TESTFILE
# scrut runs without a terminal, so Git pages nothing; neither does the
# recording, or a long output would wait in a pager.
export GIT_PAGER=cat PAGER=cat
recording_sandbox="$(mktemp -d)"
trap 'rm -rf "$recording_sandbox"' EXIT
cd "$recording_sandbox"
set +eu
recording_names() { (set -o posix; set) | sed -n 's/^\([A-Za-z_][A-Za-z0-9_]*\)=.*/\1/p'; }
recording_variables="$(recording_names)"
# shellcheck source=/dev/null
source "$recording_script" >/dev/null 2>&1
# Not set -a: it exports functions too, like the setup's git wrapper.
for recording_variable in $(recording_names | grep -vxF "$recording_variables"); do
  export "$recording_variable" 2>/dev/null
done
fish --private --no-config --init-command "source \"$recording_root/talks/recordings/terminal.fish\""
