/** Sign-in with a card number and a PIN. */
import { createHash, randomBytes, scryptSync, timingSafeEqual } from "node:crypto";
import { Refused } from "./loans.js";

const TRIES = 5;
const BLOCKED_MS = 15 * 60 * 1000;

export function createSignIn(people, now = Date.now) {
  const byCard = new Map(people.map((person) => [person.card, person]));
  const sessions = new Map();
  const wrong = new Map();

  const digest = (token) => createHash("sha256").update(token).digest("hex");

  return {
    signIn(card, pin) {
      const tries = wrong.get(card) ?? { count: 0, until: 0 };
      if (tries.until > now()) throw new Refused(429, "the card is blocked for some minutes");
      const person = byCard.get(card);
      if (!person || !timingSafeEqual(scryptSync(pin, Buffer.from(person.salt, "hex"), 32), Buffer.from(person.hash, "hex"))) {
        const count = tries.count + 1;
        wrong.set(card, count >= TRIES ? { count: 0, until: now() + BLOCKED_MS } : { count, until: 0 });
        throw new Refused(401, "wrong card or PIN");
      }
      wrong.delete(card);
      const token = randomBytes(32).toString("base64url");
      sessions.set(digest(token), { id: person.id, role: person.role });
      return token;
    },

    person: (token) => sessions.get(digest(token ?? "")),
  };
}
