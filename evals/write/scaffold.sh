#!/usr/bin/env bash
# Write: the code of SEC-001 is right, but no test names it.
# Runs with the workspace as the current folder (claude plugin eval --scaffold).
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
"$here/../../scripts/tests/make_app.sh" no-test-for-own-loans
