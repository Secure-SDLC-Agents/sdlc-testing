import assert from "node:assert/strict";
import { test } from "node:test";
import { readConfig } from "../src/config.js";

test("settings have safe defaults", () => {
  assert.deepEqual(readConfig({ PEOPLE_FILE: "people.json" }), { port: 8080, largestBody: 10_000, peopleFile: "people.json" });
});

test("the lowest and the highest values are accepted", () => {
  for (const [name, key, values] of [["PORT", "port", [1, 65535]], ["LARGEST_BODY", "largestBody", [100]]]) {
    for (const value of values) assert.equal(readConfig({ PEOPLE_FILE: "people.json", [name]: String(value) })[key], value);
  }
});

test("a wrong setting stops the start", () => {
  for (const wrong of [{ PORT: "0" }, { PORT: "65536" }, { PORT: "http" }, { PORT: "80.5" }, { LARGEST_BODY: "100.5" }, { LARGEST_BODY: "99" }, { LARGEST_BODY: "big" }]) {
    assert.throws(() => readConfig({ PEOPLE_FILE: "people.json", ...wrong }), /must be a number/);
  }
  assert.throws(() => readConfig({}), /PEOPLE_FILE/);
});
