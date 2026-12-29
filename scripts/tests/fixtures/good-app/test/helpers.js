import { randomBytes, scryptSync } from "node:crypto";
import { createApi } from "../src/api.js";
import { createLoans } from "../src/loans.js";
import { createSignIn } from "../src/signin.js";

export const MINUTE = 60 * 1000;
export const DAY = 24 * 60 * MINUTE;

const people = [["ada", "member"], ["ben", "member"], ["sam", "staff"]].map(([id, role]) => {
  const salt = randomBytes(16);
  return { id, role, card: `card-${id}`, salt: salt.toString("hex"), hash: scryptSync(`pin-of-${id}`, salt, 32).toString("hex") };
});

/** An app with one book, two members and one member of staff. `clock.now` moves the time. */
export function startApp() {
  const clock = { now: Date.UTC(2026, 11, 1) };
  const loans = createLoans(() => clock.now);
  const api = createApi({ loans, signIn: createSignIn(people, () => clock.now) });
  const book = loans.addBook("Momo");

  function person(id) {
    let token;
    return (method, path, body) => {
      token ??= api.handle({ method: "POST", path: "/sessions", body: { card: `card-${id}`, pin: `pin-of-${id}` } }).body.token;
      return api.handle({ method, path, token, body });
    };
  }

  return { api, clock, book, ada: person("ada"), ben: person("ben"), staff: person("sam") };
}
