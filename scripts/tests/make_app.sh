#!/usr/bin/env bash
# Copy the example app into the current, empty folder and plant the named gaps. Used by the eval scaffolds.
# Usage: make_app.sh [gap ...]   (names: see plant.py)
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
cp -R "$here/fixtures/good-app/." .
mv gitignore .gitignore
python3 -B "$here/plant.py" "$@"
git init -q -b main
