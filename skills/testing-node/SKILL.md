---
name: testing-node
description: This skill should be used when writing, running or reporting tests of a TypeScript or JavaScript app - node:test, Vitest or Jest, HTTP routes, databases, JUnit reports and LCOV coverage.
user-invocable: false
---

# Testing TypeScript and JavaScript

Use the tool that the app has. Check options against its version. For a new small service, `node:test` needs no package. Vitest fits apps that are built with Vite, and React components.

## Reports for `testing-record`

It reads JUnit XML or the JSON report of Vitest and Jest, and LCOV. Write them to `.sdlc/testing/`, which Git ignores.

| Tool | Command |
|---|---|
| `node:test` | `mkdir -p .sdlc/testing && node --test --experimental-test-coverage --test-reporter=spec --test-reporter-destination=stdout --test-reporter=junit --test-reporter-destination=.sdlc/testing/junit.xml --test-reporter=lcov --test-reporter-destination=.sdlc/testing/lcov.info 'test/**/*.test.js'` |
| Vitest | `vitest run --reporter=default --reporter=junit --outputFile.junit=.sdlc/testing/junit.xml --coverage --coverage.reporter=lcov --coverage.reportsDirectory=.sdlc/testing` (needs `@vitest/coverage-v8` in the version of Vitest) |
| Jest | `jest --json --outputFile=.sdlc/testing/jest.json --coverage --coverageReporters=lcov --coverageDirectory=.sdlc/testing` |

Put the command into the package file as `test:report`, and keep `test` for the fast daily run.

Give `node --test` a pattern for the test files. Without one it also runs helpers in `test/` and reports each as a passed test.

**Files that no test loads** are missing from most coverage reports. `testing-check` lists them. Load the file in a test, or put it under "Not measured" in the strategy with a reason. The file that only starts the server is a typical one: keep it to a few lines. Files that hold only types are another: `src/*types.ts`.

## HTTP routes

- Export a function that builds the app, and start the server in another file.
- Listen on port 0 in the test and use `fetch`, or `app.inject()` in Fastify, or Supertest if the app has it. Close the server after the tests.
- Create two people with their own sessions in a helper. With them at hand, nobody forgets the test of the second person.

```js
test("SEC-003: a customer cannot read the order of another customer", async (t) => {
  const { url, signIn } = await startApp(t);
  const ada = await signIn("ada");
  const ben = await signIn("ben");
  const { id } = await (await ada.post(`${url}/orders`, order)).json();

  assert.equal((await ben.get(`${url}/orders/${id}`)).status, 404);
  assert.equal((await ada.get(`${url}/orders/${id}`)).status, 200); // the order exists, so the 404 has the right reason
});
```

The last line matters. Without it the test also passes when the route is broken for everybody.

## Database

- Test queries against the real kind of database, for example PostgreSQL in a container. A replacement in memory behaves differently.
- Give each test its own schema, or roll back a transaction. Run the real migrations.
- A test that needs Docker belongs to a separate command, so the fast tests run everywhere. `testing-record` accepts the reports of both.

## Traps

- `assert.rejects(...)` and `expect(...).rejects` return promises: without `await` they always pass.
- `node:assert` compares with `==`. Import `node:assert/strict`.
- In Vitest and Jest, `expect.assertions(n)` proves that the assertions ran.
- Fake timers and mocks stay active until you reset them: use `t.mock` in `node:test`, and `restoreMocks` in Vitest or Jest.
- TypeScript checks types only in `tsc`. The test tools remove the types and run the code.
