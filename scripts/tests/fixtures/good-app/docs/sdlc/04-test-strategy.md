# Test strategy: lending-desk

- Line coverage target: 80 %
- Branch coverage target: 70 %
- Report command: `npm run test:report`
- Reports: `.sdlc/testing/junit.xml`, `.sdlc/testing/lcov.info`

## Levels

| Level | What it proves | Tool | Where it runs |
|---|---|---|---|
| Unit | Rules of loans, fees and sign-in | `node:test` | Every pull request |
| API | Sessions, roles, input and answers of each route, and reading a request, without a network | `node:test` | Every pull request |

## Other checks

| Requirement | How it is checked | When |
|---|---|---|
| SEC-005 | The release check scans the public address | Each release |

## Not measured

| Path | Reason |
|---|---|
| src/main.js | It only reads the settings and connects the parts to a port; the smoke test after a deploy signs in and lists the books |
