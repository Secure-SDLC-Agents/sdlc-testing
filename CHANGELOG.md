# Changelog

All notable changes to this plugin are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2027-01-02

### Added
- `/testing:strategy`, `/testing:gaps` and `/testing:write`.
- `testing-record`: stores a test run from JUnit, Vitest or Jest reports and LCOV, for one state of the code.
- `testing-check`: decides TEST-010 and TEST-020. It also finds source files that the coverage report leaves out, and never takes a report without branches for full coverage.
- `test-reviewer`: an agent that only reads, and judges whether a test would fail if its requirement were broken.
- Guides for test design and for testing TypeScript and JavaScript.
- Six eval cases.

[Unreleased]: https://github.com/Secure-SDLC-Agents/sdlc-testing/compare/testing--v0.1.0...HEAD
[0.1.0]: https://github.com/Secure-SDLC-Agents/sdlc-testing/releases/tag/testing--v0.1.0
