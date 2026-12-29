import { createApi } from "../src/api.js";
import { createLoans } from "../src/loans.js";
import { createSignIn } from "../src/signin.js";

export const MINUTE = 60 * 1000;
export const DAY = 24 * 60 * MINUTE;

/** An app with one book, two members and one member of staff. `clock.now` moves the time. */
export function startApp() {
  const clock = { now: Date.UTC(2026, 11, 1) };
  const signIn = createSignIn(() => clock.now);
  const loans = createLoans(() => clock.now);
  const api = createApi({ loans, signIn });
  const book = loans.addBook("Momo");

  function person(id, role) {
    signIn.addPerson({ id, card: `card-${id}`, pin: `pin-of-${id}`, role });
    let token;
    return (method, path, content) => {
      token ??= api.handle({ method: "POST", path: "/sessions", body: { card: `card-${id}`, pin: `pin-of-${id}` } }).body.token;
      return api.handle({ method, path, token, body: content });
    };
  }

  return { api, clock, book, ada: person("ada", "member"), ben: person("ben", "member"), staff: person("sam", "staff") };
}
