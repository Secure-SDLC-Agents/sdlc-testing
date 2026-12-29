# Controls owned by this plugin

Every control ID listed here must exist in the `sdlc-core` catalog (`catalog/<domain>.yaml`) with the same title, level and references.

| ID | Title | Phase | Level | Applies when | Verified by | Enforced in |
|---|---|---|---|---|---|---|
| TEST-010 | Every functional and security requirement has a passing test that names it, or a recorded other check | implementation | standard | always | testing-check, testing/test-reviewer | review:gate |
| TEST-020 | Test coverage meets the targets of the test strategy, and no source file is left out | implementation | standard | always | testing-check | review:gate |

TEST-001 (lint, types and unit tests on every pull request) is checked by [`sdlc-guardrails`](https://github.com/Secure-SDLC-Agents/sdlc-guardrails).

## What `testing-check` checks

| Control | Fails when |
|---|---|
| Both | no test run is recorded, or a source or test file changed since |
| TEST-010 | there are no requirements; a test failed; an `FR` or `SEC` requirement has no passing test that names it and no row under "Other checks" in the strategy |
| TEST-020 | the strategy has no target; lines or branches are below it; the run has no coverage, or no branches; a source file is not in the coverage report and not listed under "Not measured" with a reason |

- **Source files** are code files that Git tracks, or that are new and not ignored, without tests, type declarations and settings of tools (`*.config.js`).
- **NFR requirements** are not traced: most need a load test or a restore test, which `sdlc-qa` and operations cover.
- Percentages are rounded down: 79.96 % is not 80 %.
- **Tools that cannot measure branches**, such as the one of Go: write `Branch coverage target: none, <reason>` into the strategy.
- **Files that hold only types** have nothing to run and are not in a coverage report. List them under "Not measured", for example `src/*types.ts`. In these patterns `*` also matches `/`.
- An app at the `baseline` level gets `not-applicable`.
- A pass means that a passing test names the requirement. Whether the test is good is the reviewer's judgement and yours.
