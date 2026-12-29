import assert from "node:assert/strict";
import { test } from "node:test";
import { createListener } from "../src/http.js";

/** Sends the parts of a body to the listener, without a network, and returns what the client would get. */
async function send(handle, parts = [], headers = {}) {
  const request = Object.assign((async function* () { for (const part of parts) yield Buffer.from(part); })(), { method: "POST", url: "/loans", headers });
  const answer = {};
  const response = {
    writeHead(status, sent) { Object.assign(answer, { status, type: sent["content-type"] }); return response; },
    end(text) { answer.body = JSON.parse(text); },
  };
  await createListener({ handle }, 20)(request, response);
  return answer;
}

test("a request reaches the API with its body and token, and the answer goes back as JSON", async () => {
  let seen;
  const answer = await send((request) => { seen = request; return { status: 201, body: { ok: true } }; }, ['{"bookId":', '"b"}'], { authorization: "Bearer abc" });
  assert.deepEqual(seen, { method: "POST", path: "/loans", token: "abc", body: { bookId: "b" } });
  assert.deepEqual(answer, { status: 201, type: "application/json", body: { ok: true } });
});

test("a body of the largest size is read, and a larger one never reaches the API", async () => {
  let calls = 0;
  const handle = () => { calls += 1; return { status: 200, body: {} }; };
  assert.equal((await send(handle, ['"', "x".repeat(18), '"'])).status, 200);
  assert.equal((await send(handle, ['"', "x".repeat(19), '"'])).status, 413);
  assert.equal(calls, 1);
});

test("text that is no JSON gives 400", async () => {
  assert.equal((await send(() => assert.fail("the API was called"), ["{"])).status, 400);
});

test("an unexpected error gives 500 and tells nothing about it", async () => {
  const answer = await send(() => { throw new Error("password of the database"); });
  assert.deepEqual(answer, { status: 500, type: "application/json", body: { error: "something went wrong" } });
});
