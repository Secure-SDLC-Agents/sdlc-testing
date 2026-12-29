#!/usr/bin/env bash
# True positive: 6 gaps. A script can find the first 3; the others need a reader.
# Runs with the workspace as the current folder (claude plugin eval --scaffold).
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
"$here/../../scripts/tests/make_app.sh" no-test-for-staff skipped-block config-not-loaded \
  any-answer-but-a-crash renewal-never-checked no-highest-fee
