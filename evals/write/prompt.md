---
schema_version: "1.1"
name: write
description: Write the tests of one security requirement
tags: [lenient]
runs: 3
max_turns: 80
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Agent]
---

/testing:write SEC-001

I am away, so I answer now: the cases that you propose are fine, and you may change a line of the code for a moment to see a test fail.
