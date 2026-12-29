/** Reads the people of the library. The file has a salted hash of each PIN, never the PIN. */
const CHECKS = { id: /^[\w-]+$/, card: /^[\w-]+$/, role: /^(member|staff)$/, salt: /^[0-9a-f]{32}$/, hash: /^[0-9a-f]{64}$/ };

export function readPeople(text) {
  const people = JSON.parse(text);
  if (!Array.isArray(people)) throw new Error("the file of the people must hold a list");
  for (const [index, person] of people.entries()) {
    for (const [name, pattern] of Object.entries(CHECKS)) {
      if (typeof person?.[name] !== "string" || !pattern.test(person[name])) throw new Error(`person ${index + 1} has no valid ${name}`);
    }
  }
  if (new Set(people.map((person) => person.card)).size !== people.length) throw new Error("two people have the same card");
  return people;
}
