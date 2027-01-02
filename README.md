# sdlc-testing

Claude Code plugin `testing` of [SDLC Agents](https://github.com/Secure-SDLC-Agents). It agrees on a test strategy with you, writes missing tests, and records the result of a test run so that a gate can check it: each requirement has a passing test that names it, and the coverage reaches your targets.

Design and limits: [spec](https://github.com/Secure-SDLC-Agents/sdlc-hub/blob/main/docs/specs/sdlc-testing.md). Controls: [docs/CONTROLS.md](docs/CONTROLS.md).

## Commands

Only you can start them.

| Command | What it does |
|---|---|
| `/testing:strategy` | Agrees with you on levels, targets, the test command and other checks; writes `docs/sdlc/04-test-strategy.md` |
| `/testing:gaps [requirement or file]` | Runs the tests, records the result, and shows missing and weak tests |
| `/testing:write <requirement or file>` | Writes the missing tests and shows that each one can fail |

A normal order: `/testing:strategy` once, then `/testing:gaps`, `/testing:write` for each gap, `/testing:gaps` again, `/sdlc:gate implementation`.

**The link between a requirement and its test is the test's name:** `SEC-003: a customer cannot read the order of another customer`, or a group with that name around several tests. Where names cannot have a hyphen, `test_sec_003_...` works too.

## Install

Needs Claude Code 2.1.334 or later, Python 3.9 or later, and an app that is linked with `/sdlc:init` ([`sdlc-core`](https://github.com/Secure-SDLC-Agents/sdlc-core)). Run this in the app's folder:

```bash
claude plugin install testing@sdlc-hub --scope project
```

`sdlc` 0.1.0 does not have TEST-010 and TEST-020 in its catalog yet, so its gate does not list them. Until a later version of `sdlc` does, run `testing-check` to see their result.

## Helpers

Python scripts without dependencies. They print JSON.

| Helper | Use |
|---|---|
| `testing-record --results REPORT... [--coverage LCOV...]` | Stores a test run. Reads JUnit XML, the JSON report of Vitest and Jest, and LCOV. Exit code 2: nothing was stored |
| `testing-check` | Decides both controls and lists the gaps. Exit code 0: pass, 1: fail, 2: the app is not linked or a file cannot be used |

## What it does not do

- A passing test that names a requirement can still be weak. The reviewer reads the tests, and you decide.
- A recorded result is evidence, not protection against somebody who writes the file by hand. [`sdlc-guardrails`](https://github.com/Secure-SDLC-Agents/sdlc-guardrails) runs the tests again on every pull request.
- Load, end-to-end and accessibility tests, mutation tests and contract tests are not part of this version.

## Data

Nothing leaves your machine except your normal Claude Code session. The committed `docs/sdlc/reports/testing/results.json` has numbers, requirement ids and file paths. Raw reports in `.sdlc/testing/` can contain test data and the name of your computer: `/testing:strategy` makes Git ignore them.

## Develop

```bash
claude plugin validate --strict .
python3 -m unittest discover -s scripts/tests
claude --plugin-dir .
```

**Evals** call a model and count toward your Claude plan, so they run on your machine and never in CI. `strict` cases must pass 3 of 3 runs, `lenient` ones 2 of 3.

```bash
claude plugin eval . --judge-model sonnet --scaffold --ablation none --no-publish --max-cost-usd 15 -j 2 --allow-tools Write Edit "Bash(testing-check *)" "Bash(testing-record *)" "Bash($PWD/bin/testing-check *)" "Bash($PWD/bin/testing-record *)" "Bash(npm run test:report)" "Bash(npm test *)" "Bash(node --test *)"
```

Add `--case <name> --runs 1` to try one case. `--judge-model sonnet` is on purpose: the smaller default judge failed some answers that met the criterion.

## License

Apache-2.0
