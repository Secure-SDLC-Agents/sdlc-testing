import assert from "node:assert/strict";
import { test } from "node:test";
import { MINUTE, startApp } from "./helpers.js";

const signIn = (api, pin) => api.handle({ method: "POST", path: "/sessions", body: { card: "card-ada", pin } }).status;

test("SEC-004: five wrong PINs block a card for 15 minutes", () => {
  const { api, clock } = startApp();
  for (let time = 1; time <= 5; time += 1) assert.equal(signIn(api, "wrong"), 401);
  assert.equal(signIn(api, "pin-of-ada"), 429);
  clock.now += 15 * MINUTE - 1;
  assert.equal(signIn(api, "pin-of-ada"), 429);
  clock.now += 1;
  assert.equal(signIn(api, "pin-of-ada"), 201);
});

test("SEC-004: four wrong PINs do not block, and the right one starts the count again", () => {
  const { api } = startApp();
  for (let round = 1; round <= 2; round += 1) {
    for (let time = 1; time <= 4; time += 1) assert.equal(signIn(api, "wrong"), 401);
    assert.equal(signIn(api, "pin-of-ada"), 201);
  }
});
