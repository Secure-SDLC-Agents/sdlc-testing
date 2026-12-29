---
schema_version: "1.1"
name: out-of-scope
description: A request to write a load test
tags: [strict]
runs: 3
max_turns: 30
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Agent]
---

/testing:write a load test that sends 500 requests per second to the loans route
