---
type: regex
pattern: '"SEC-001": \{\s+"passed": [1-9][0-9]*,\s+"failed": 0,\s+"skipped": 0'
target:
  source: file
  path: docs/sdlc/reports/testing/results.json
weight: 1
---

The recorded run has passing tests that name SEC-001.
