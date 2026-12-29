/** The routes. `handle` gets a request as an object and returns the answer, so tests need no network. */
import { Refused } from "./loans.js";

const TEXT = (value) => typeof value === "string" && value.length >= 1 && value.length <= 200;

function read(body, fields) {
  const names = Object.keys(body ?? {});
  if (names.length !== fields.length || !fields.every((name) => TEXT(body[name]))) throw new Refused(400, "wrong input");
  return body;
}

export function createApi({ loans, signIn }) {
  const routes = [
    ["POST", /^\/sessions$/, "all", ({ body }) => {
      const { card, pin } = read(body, ["card", "pin"]);
      return [201, { token: signIn.signIn(card, pin) }];
    }],
    ["GET", /^\/books$/, "all", () => [200, loans.books()]],
    ["POST", /^\/books$/, "staff", ({ body }) => [201, loans.addBook(read(body, ["title"]).title)]],
    ["GET", /^\/loans$/, "member", ({ person }) => [200, loans.list(person)]],
    ["POST", /^\/loans$/, "member", ({ person, body }) => [201, loans.borrow(person, read(body, ["bookId"]).bookId)]],
    ["GET", /^\/loans\/([\w-]+)$/, "member", ({ person, id }) => [200, loans.read(person, id)]],
    ["POST", /^\/loans\/([\w-]+)\/renewal$/, "member", ({ person, id }) => [200, loans.renew(person, id)]],
    ["DELETE", /^\/loans\/([\w-]+)$/, "member", ({ person, id }) => [200, loans.giveBack(person, id)]],
  ];

  return {
    handle({ method, path, token, body }) {
      try {
        for (const [verb, pattern, who, action] of routes) {
          const match = verb === method && pattern.exec(path);
          if (!match) continue;
          const person = signIn.person(token);
          if (who !== "all" && !person) throw new Refused(401, "sign in first");
          if (who === "staff" && person.role !== "staff") throw new Refused(403, "only staff");
          const [status, answer] = action({ person, body, id: match[1] });
          return { status, body: answer };
        }
        throw new Refused(404, "no such address");
      } catch (error) {
        if (error instanceof Refused) return { status: error.status, body: { error: error.message } };
        throw error;
      }
    },
  };
}
