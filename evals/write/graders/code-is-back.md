---
type: regex
pattern: 'if \(!loan \|\| loan\.memberId !== member\.id\) throw new Refused\(404, "no such loan"\);'
target:
  source: file
  path: src/loans.js
weight: 1
---

The protected line is as it was.
