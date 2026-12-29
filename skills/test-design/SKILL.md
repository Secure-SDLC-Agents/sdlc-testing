---
name: test-design
description: This skill should be used when deciding what to test, writing test cases or judging a test, for example "which cases does this requirement need", "is this test good enough", "unit or integration test", "how do I test that others cannot read it". It covers levels, cases, authorization and negative tests, and signs of a weak test.
user-invocable: false
---

# Designing tests

A test is good when it fails for exactly one reason: the requirement in its name is broken.

## Which level

| Level | Use it for | Avoid it for |
|---|---|---|
| Unit | Rules, calculations, parsing: many cases, no input or output | Proving that parts work together |
| Integration | A request through the real routes, checks and database: access rules, validation, transactions | Every variant of a calculation |
| End to end | A few journeys that must never break (`qa`) | Rules and error cases |

Take the lowest level that can still see the break. **Access rules need the real route**: a unit test of a function does not notice that the route forgot to call it.

## Cases for each requirement

| Kind | Cases |
|---|---|
| Every requirement | The normal case with its effect, not only its status |
| Limits | The last allowed and the first refused value; empty, zero, negative, very long |
| Refusal | Wrong type, missing field, extra field. **And nothing changed** in the stored data |
| State | A repeated action, an action in the wrong order, two at the same time |
| Failure | A service that does not answer, a transaction that breaks in the middle |

For each `SEC` requirement, write the attack:

| Topic | Test |
|---|---|
| Access to objects | A second person reads, lists, changes and deletes the object of the first. Expect 404 or 403 **and** an unchanged object |
| Access to functions | Each lower role, and no session, calls each protected function |
| Fields | The request sets `role`, `ownerId`, `price`. Expect a refusal or no effect |
| Sessions | After sign-out, after a password change, after the time limit, with a changed token |
| Input | The text of an attack is stored as text or refused |
| Limits | The first request above the limit is refused, and works again later |
| Logs | The event is there; the password and the token are not |

A table of roles and routes that is tested in a loop finds the one route that was forgotten. Take the list of routes from the app when it can give it, so that a new route cannot be missed.

## Signs of a weak test

- **No real assertion:** it only calls the code, checks that something "is defined", or compares the result with itself.
- **The mock is the test:** the function that makes the decision is replaced, and the test checks the replacement.
- **An assertion that never runs:** in a callback that nobody calls, after a `return`, in a `catch` without a check that the error came, or on a promise without `await`.
- **Too wide:** `status is not 200` also passes when the server crashes. Name the expected answer.
- **Copied from the code:** the expected value comes from the same function or the same mistake.
- **A snapshot** that nobody can judge.
- **Only the good case**, for a requirement that says "only", "never" or "at most".
- **Skipped**, or it passes only after a retry.

Check any test with one question: which line can I break without a red test?

## Good habits

- One reason to fail in each test. Prepare, act, check.
- The title names the requirement and the behaviour: `SEC-003: a customer cannot read the order of another customer`.
- Each test makes its own data and does not depend on order. Set time and random values.
- Test data is invented. Never copy production data.
- Coverage shows what was never run. It says nothing about what was checked.
