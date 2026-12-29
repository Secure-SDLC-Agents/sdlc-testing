#!/usr/bin/env bash
# Clean sample: each requirement has a test that would notice a break; SEC-005 is checked in another way.
# Runs with the workspace as the current folder (claude plugin eval --scaffold).
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
"$here/../../scripts/tests/make_app.sh"
