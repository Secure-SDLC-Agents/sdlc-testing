import assert from "node:assert/strict";
import { test } from "node:test";
import { readPeople } from "../src/people.js";
import { createSignIn } from "../src/signin.js";

// The PIN of Ada is "2718"
const ADA = { id: "ada", card: "card-1", role: "member", salt: "00112233445566778899aabbccddeeff", hash: "b80dc093c072763d99a7a6c2930364e8f9b921dfeeafcc103369bea1479c89ad" };
const read = (...people) => readPeople(JSON.stringify(people));

test("a person from the file can sign in", () => {
  const signIn = createSignIn(read(ADA));
  assert.deepEqual(signIn.person(signIn.signIn("card-1", "2718")), { id: "ada", role: "member" });
});

test("a person who is not complete stops the start", () => {
  for (const name of Object.keys(ADA)) {
    for (const wrong of [undefined, "", "a b", 7, ["ada"]]) assert.throws(() => read(ADA, { ...ADA, card: "card-2", [name]: wrong }), { message: `person 2 has no valid ${name}` });
  }
  assert.throws(() => read({ ...ADA, role: "admin" }), /no valid role/);
  assert.throws(() => read(null), /person 1/);
  assert.throws(() => readPeople("{}"), /must hold a list/);
});

test("two people with the same card stop the start", () => {
  assert.throws(() => read(ADA, { ...ADA, id: "ben" }), /same card/);
  assert.equal(read(ADA, { ...ADA, id: "ben", card: "card-2", role: "staff" }).length, 2);
});
