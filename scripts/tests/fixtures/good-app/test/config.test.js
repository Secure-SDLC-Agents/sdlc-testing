import assert from "node:assert/strict";
import { test } from "node:test";
import { readConfig } from "../src/config.js";

test("settings have safe defaults", () => {
  assert.deepEqual(readConfig({}), { port: 8080, largestBody: 10_000 });
});

test("a wrong setting stops the start", () => {
  for (const wrong of [{ PORT: "0" }, { PORT: "65536" }, { PORT: "http" }, { LARGEST_BODY: "99" }, { LARGEST_BODY: "big" }]) {
    assert.throws(() => readConfig(wrong), /must be a number/);
  }
});
