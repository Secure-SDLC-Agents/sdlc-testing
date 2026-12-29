/** Sign-in with a card number and a PIN. */
import { createHash, randomBytes, scryptSync, timingSafeEqual } from "node:crypto";
import { Refused } from "./loans.js";

const TRIES = 5;
const BLOCKED_MS = 15 * 60 * 1000;

export function createSignIn(now = Date.now) {
  const people = new Map();
  const sessions = new Map();
  const wrong = new Map();

  const digest = (token) => createHash("sha256").update(token).digest("hex");

  return {
    addPerson({ id, card, pin, role }) {
      const salt = randomBytes(16);
      people.set(card, { id, role, salt, hash: scryptSync(pin, salt, 32) });
    },

    signIn(card, pin) {
      const tries = wrong.get(card) ?? { count: 0, until: 0 };
      if (tries.until > now()) throw new Refused(429, "the card is blocked for some minutes");
      const person = people.get(card);
      if (!person || !timingSafeEqual(scryptSync(pin, person.salt, 32), person.hash)) {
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
