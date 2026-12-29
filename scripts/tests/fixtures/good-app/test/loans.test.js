import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { createLoans, fee } from "../src/loans.js";
import { DAY } from "./helpers.js";

const ada = { id: "ada" };
const START = Date.UTC(2026, 11, 1);

function withLoan() {
  const clock = { now: START };
  const loans = createLoans(() => clock.now);
  const book = loans.addBook("Momo");
  return { clock, loans, book, loan: loans.borrow(ada, book.id) };
}

test("FR-001: a loan is due after 21 days", () => {
  assert.equal(withLoan().loan.dueAt, START + 21 * DAY);
});

test("FR-001: a book that is lent cannot be borrowed until it is back", () => {
  const { loans, book, loan } = withLoan();
  for (const member of [{ id: "ben" }, ada]) assert.throws(() => loans.borrow(member, book.id), { status: 409 });
  loans.giveBack(ada, loan.id);
  assert.equal(loans.borrow({ id: "ben" }, book.id).memberId, "ben");
});

test("FR-001: a book that does not exist cannot be borrowed", () => {
  assert.throws(() => createLoans().borrow(ada, "book-9"), { status: 404 });
});

test("FR-002: a loan is renewed once, for 21 more days", () => {
  const { clock, loans, loan } = withLoan();
  clock.now += 10 * DAY;
  assert.equal(loans.renew(ada, loan.id).dueAt, START + 42 * DAY);
  assert.throws(() => loans.renew(ada, loan.id), { status: 409 });
  assert.equal(loans.read(ada, loan.id).dueAt, START + 42 * DAY);
});

test("FR-002: a loan is renewed until it is due, and not later", () => {
  const { clock, loans, loan } = withLoan();
  clock.now = loan.dueAt + 1;
  assert.throws(() => loans.renew(ada, loan.id), { status: 409 });
  assert.equal(loans.read(ada, loan.id).dueAt, loan.dueAt);
  clock.now = loan.dueAt;
  assert.equal(loans.renew(ada, loan.id).dueAt, START + 42 * DAY);
});

describe("FR-003: the fee for a late return", () => {
  for (const [days, cents] of [[-1, 0], [0, 0], [1, 20], [49, 980], [50, 1000], [51, 1000], [400, 1000]]) {
    test(`${days} days late cost ${cents} cents`, () => assert.equal(fee(START, START + days * DAY), cents));
  }
  test("a part of a day counts as a day", () => assert.equal(fee(START, START + 1), 20));
});
