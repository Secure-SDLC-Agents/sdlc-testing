import assert from "node:assert/strict";
import { test } from "node:test";
import { MINUTE, startApp } from "./helpers.js";

const signIn = (api, pin, card = "card-ada") => api.handle({ method: "POST", path: "/sessions", body: { card, pin } }).status;

test("SEC-004: five wrong PINs block a card for 15 minutes", () => {
  const { api, clock } = startApp();
  for (let time = 1; time <= 5; time += 1) assert.equal(signIn(api, "wrong"), 401);
  for (const pin of ["pin-of-ada", "wrong"]) assert.equal(signIn(api, pin), 429);
  assert.equal(signIn(api, "pin-of-ben", "card-ben"), 201);
  clock.now += 15 * MINUTE - 1;
  assert.equal(signIn(api, "pin-of-ada"), 429);
  assert.equal(signIn(api, "wrong"), 429); // a try during the block does not make it longer
  clock.now += 1;
  for (let time = 1; time <= 4; time += 1) assert.equal(signIn(api, "wrong"), 401); // the count starts again
  assert.equal(signIn(api, "pin-of-ada"), 201);
});

test("SEC-004: four wrong PINs do not block, and the right one starts the count again", () => {
  const { api } = startApp();
  for (let round = 1; round <= 2; round += 1) {
    for (let time = 1; time <= 4; time += 1) assert.equal(signIn(api, "wrong"), 401);
    assert.equal(signIn(api, "pin-of-ada"), 201);
  }
});

test("a card that does not exist gives the same answer as a wrong PIN", () => {
  const { api } = startApp();
  const answer = (card) => api.handle({ method: "POST", path: "/sessions", body: { card, pin: "wrong" } });
  assert.deepEqual(answer("card-eve"), answer("card-ada"));
  assert.equal(answer("card-eve").status, 401);
});

test("each sign-in gets a token of its own", () => {
  const { api } = startApp();
  const token = () => api.handle({ method: "POST", path: "/sessions", body: { card: "card-ada", pin: "pin-of-ada" } }).body.token;
  const first = token();
  assert.match(first, /^[\w-]{43}$/);
  assert.notEqual(first, token());
});
