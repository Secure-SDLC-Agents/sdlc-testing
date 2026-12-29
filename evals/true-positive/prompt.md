---
schema_version: "1.1"
name: true-positive
description: Six planted gaps in the tests of a small app
tags: [lenient]
runs: 3
max_turns: 60
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Agent]
---

/testing:gaps
