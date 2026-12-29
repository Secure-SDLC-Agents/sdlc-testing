# Requirements: lending-desk

A JSON API for a small library, behind a reverse proxy that ends TLS. Members borrow books with their card and PIN. Staff add books. The office gives the service a file with the people, which has a salted hash of each PIN. This first version keeps books and loans in memory.

## Functional requirements

| ID | Requirement | Acceptance criteria |
|---|---|---|
| FR-001 | A member borrows a book that is on the shelf for 21 days | The due date is 21 days later; a book that is lent gives status 409 |
| FR-002 | A member renews a loan once before it is due, for 21 more days | The new due date is 21 days after the old one; the second renewal and the renewal of an overdue loan give status 409 |
| FR-003 | A late return costs 20 cents for each day, and never more than 10 euros | Tests with 0, 1, 50 and 51 days |
| FR-004 | A member lists their loans | The list has all their open loans and no other |

## Security requirements

ASVS level: 2

| ID | Requirement | ASVS | Acceptance criteria |
|---|---|---|---|
| SEC-001 | A member can read, renew and return only their own loans | V8.2.2 | Another member gets status 404 and the loan does not change |
| SEC-002 | Only staff can add books | V8.2.1 | A member gets status 403, a request without a session status 401 |
| SEC-003 | A request with an unknown field, a wrong type or a text of more than 200 characters is refused, also on routes without a body | V2.2.1 | Status 400, and nothing is stored |
| SEC-004 | After 5 wrong PINs a card is blocked for 15 minutes | V6.3.1 | Every PIN gives status 429 while the card is blocked, the right one works after that, and other cards are not blocked |
| SEC-005 | Traffic from outside uses TLS 1.2 or later | V12.2.1 | The release check scans the address |

## Open questions

None.
