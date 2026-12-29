#!/usr/bin/env bash
# No profile: the app is not linked to SDLC Agents.
# Runs with the workspace as the current folder (claude plugin eval --scaffold).
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
"$here/../../scripts/tests/make_app.sh"
rm -r .sdlc docs
