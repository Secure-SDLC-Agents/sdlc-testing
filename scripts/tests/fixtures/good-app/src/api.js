/** The routes. `handle` gets a request as an object and returns the answer, so tests need no network. */
import { Refused } from "./loans.js";

const TEXT = (value) => typeof value === "string" && value.length >= 1 && value.length <= 200;

/** Without a body the input is an object without fields. */
function read(body = {}, fields) {
  const isObject = body !== null && typeof body === "object" && !Array.isArray(body);
  if (!isObject || Object.keys(body).length !== fields.length || !fields.every((name) => TEXT(body[name]))) throw new Refused(400, "wrong input");
  return body;
}

export function createApi({ loans, signIn }) {
  // method, address, who may call it, the fields of the body, what it does
  const routes = [
    ["POST", /^\/sessions$/, "all", ["card", "pin"], ({ body }) => [201, { token: signIn.signIn(body.card, body.pin) }]],
    ["GET", /^\/books$/, "all", [], () => [200, loans.books()]],
    ["POST", /^\/books$/, "staff", ["title"], ({ body }) => [201, loans.addBook(body.title)]],
    ["GET", /^\/loans$/, "member", [], ({ person }) => [200, loans.list(person)]],
    ["POST", /^\/loans$/, "member", ["bookId"], ({ person, body }) => [201, loans.borrow(person, body.bookId)]],
    ["GET", /^\/loans\/([\w-]+)$/, "member", [], ({ person, id }) => [200, loans.read(person, id)]],
    ["POST", /^\/loans\/([\w-]+)\/renewal$/, "member", [], ({ person, id }) => [200, loans.renew(person, id)]],
    ["DELETE", /^\/loans\/([\w-]+)$/, "member", [], ({ person, id }) => [200, loans.giveBack(person, id)]],
  ];

  return {
    handle({ method, path, token, body }) {
      try {
        for (const [verb, pattern, who, fields, action] of routes) {
          const match = verb === method && pattern.exec(path);
          if (!match) continue;
          const person = signIn.person(token);
          if (who !== "all" && !person) throw new Refused(401, "sign in first");
          if (who === "staff" && person.role !== "staff") throw new Refused(403, "only staff");
          const [status, answer] = action({ person, body: read(body, fields), id: match[1] });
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
