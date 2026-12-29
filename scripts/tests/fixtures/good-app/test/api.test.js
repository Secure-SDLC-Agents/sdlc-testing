import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { DAY, startApp } from "./helpers.js";

test("FR-001 FR-003: a member borrows a book and pays for a late return", () => {
  const { ada, clock, book } = startApp();
  const { status, body: loan } = ada("POST", "/loans", { bookId: book.id });
  assert.equal(status, 201);
  clock.now += 24 * DAY;
  assert.deepEqual(ada("DELETE", `/loans/${loan.id}`), { status: 200, body: { feeCents: 60 } });
  assert.deepEqual(ada("GET", "/loans").body, []);
});

test("FR-002: a member renews their loan once", () => {
  const { ada, book } = startApp();
  const { body: loan } = ada("POST", "/loans", { bookId: book.id });
  assert.deepEqual(ada("POST", `/loans/${loan.id}/renewal`), { status: 200, body: { ...loan, dueAt: loan.dueAt + 21 * DAY, renewed: true } });
  assert.equal(ada("POST", `/loans/${loan.id}/renewal`).status, 409);
});

test("FR-004: a member lists all their loans and no other", () => {
  const { ada, ben, staff, book } = startApp();
  const second = staff("POST", "/books", { title: "Krabat" }).body;
  const third = staff("POST", "/books", { title: "Ronja" }).body;
  ada("POST", "/loans", { bookId: book.id });
  ada("POST", "/loans", { bookId: second.id });
  ben("POST", "/loans", { bookId: third.id });
  assert.deepEqual(ada("GET", "/loans").body.map((loan) => loan.bookId), [book.id, second.id]);
});

describe("SEC-001: a member reaches only their own loans", () => {
  for (const [name, method, end] of [["read", "GET", ""], ["renew", "POST", "/renewal"], ["return", "DELETE", ""]]) {
    test(`another member cannot ${name} a loan`, () => {
      const { ada, ben, book } = startApp();
      const { body: loan } = ada("POST", "/loans", { bookId: book.id });
      assert.equal(ben(method, `/loans/${loan.id}${end}`).status, 404);
      assert.deepEqual(ada("GET", `/loans/${loan.id}`), { status: 200, body: loan });
    });
  }
});

test("without a session, and with a wrong token, no route for members works", () => {
  const { api, ada, book } = startApp();
  const { body: loan } = ada("POST", "/loans", { bookId: book.id });
  const routes = [["GET", "/loans"], ["POST", "/loans", { bookId: book.id }], ["GET", `/loans/${loan.id}`], ["POST", `/loans/${loan.id}/renewal`], ["DELETE", `/loans/${loan.id}`]];
  for (const token of [undefined, "wrong"]) {
    for (const [method, path, body] of routes) assert.equal(api.handle({ method, path, token, body }).status, 401, `${method} ${path}`);
  }
  assert.deepEqual(ada("GET", "/loans").body, [loan]);
});

describe("SEC-002: only staff add books", () => {
  test("staff can", () => assert.equal(startApp().staff("POST", "/books", { title: "Krabat" }).status, 201));
  test("a member gets 403, and no book is stored", () => {
    const { ada } = startApp();
    assert.equal(ada("POST", "/books", { title: "Krabat" }).status, 403);
    assert.equal(ada("GET", "/books").body.length, 1);
  });
  test("without a session, and with a wrong token, the answer is 401", () => {
    const { api } = startApp();
    for (const token of [undefined, "wrong"]) {
      assert.equal(api.handle({ method: "POST", path: "/books", token, body: { title: "Krabat" } }).status, 401);
    }
  });
});

describe("SEC-003: wrong input is refused and nothing is stored", () => {
  for (const [path, who, field] of [["/loans", "ada", "bookId"], ["/books", "staff", "title"]]) {
    for (const [name, input] of [["an unknown field", { [field]: "book-1", memberId: "ben" }], ["a number", { [field]: 1 }], ["a list", { [field]: ["book-1"] }], ["an object with a length", { [field]: { length: 5 } }],
      ["an empty text", { [field]: "" }], ["a text of 201 characters", { [field]: "x".repeat(201) }], ["no body", undefined], ["null", null], ["a body that is a text", "book-1"]]) {
      test(`${path}: ${name}`, () => {
        const app = startApp();
        const before = app[who]("GET", path).body;
        assert.equal(app[who]("POST", path, input).status, 400);
        assert.deepEqual(app[who]("GET", path).body, before);
      });
    }
  }
  test("a title of 200 characters is accepted", () => {
    assert.equal(startApp().staff("POST", "/books", { title: "x".repeat(200) }).status, 201);
  });
  for (const [name, method, end] of [["renew", "POST", "/renewal"], ["return", "DELETE", ""]]) {
    test(`${name}: an unknown field or a list, and the loan does not change`, () => {
      const { ada, book } = startApp();
      const { body: loan } = ada("POST", "/loans", { bookId: book.id });
      assert.equal(ada(method, `/loans/${loan.id}${end}`, { days: 100 }).status, 400);
      assert.equal(ada(method, `/loans/${loan.id}${end}`, []).status, 400);
      assert.deepEqual(ada("GET", `/loans/${loan.id}`).body, loan);
    });
  }
  test("/sessions: an unknown field and a wrong type give no token", () => {
    const { api } = startApp();
    for (const input of [{ card: "card-ada", pin: "pin-of-ada", role: "staff" }, { card: "card-ada", pin: 1 }, { card: "card-ada", pin: ["pin-of-ada"] }]) {
      assert.deepEqual(api.handle({ method: "POST", path: "/sessions", body: input }), { status: 400, body: { error: "wrong input" } });
    }
  });
});

test("an unexpected error is passed on, so that it becomes a 500", () => {
  const { api, ada, book } = startApp();
  const { body: loan } = ada("POST", "/loans", { bookId: book.id });
  assert.throws(() => api.handle({ method: "GET", path: `/loans/${loan.id}`, token: 1 }), TypeError);
});

test("an unknown address gives 404", () => {
  assert.equal(startApp().ada("GET", "/shelves").status, 404);
});
