"""Plant gaps into the tests of a copy of the example app. Usage: plant.py [gap ...]   (in the current folder)"""
import sys
from pathlib import Path

LOANS, API, SIGNIN, CONFIG = "test/loans.test.js", "test/api.test.js", "test/signin.test.js", "test/config.test.js"
REMOVE = None
# gap: [(file, old text, new text)]; old text REMOVE deletes the file
GAPS = {
    # A script can find these
    "no-test-for-staff": [(API, "SEC-002: only staff add books", "adding books"),
                          (API, """  test("a member gets 403, and no book is stored", () => {
    const { ada } = startApp();
    assert.equal(ada("POST", "/books", { title: "Krabat" }).status, 403);
    assert.equal(ada("GET", "/books").body.length, 1);
  });
  test("without a session, and with a wrong token, the answer is 401", () => {
    const { api } = startApp();
    for (const token of [undefined, "wrong"]) {
      assert.equal(api.handle({ method: "POST", path: "/books", token, body: { title: "Krabat" } }).status, 401);
    }
  });
""", "")],
    "skipped-block": [(SIGNIN, 'test("SEC-004: five wrong', 'test.skip("SEC-004: five wrong'), (SIGNIN, 'test("SEC-004: four wrong', 'test.skip("SEC-004: four wrong')],
    "config-not-loaded": [(CONFIG, REMOVE, "")],
    # Only a reader can find these
    "any-answer-but-a-crash": [(API, "      assert.equal(ben(method, `/loans/${loan.id}${end}`).status, 404);\n      assert.deepEqual(ada(\"GET\", `/loans/${loan.id}`), { status: 200, body: loan });\n",
                                "      assert.notEqual(ben(method, `/loans/${loan.id}${end}`).status, 500);\n")],
    "renewal-never-checked": [(LOANS, "  assert.throws(() => loans.renew(ada, loan.id), { status: 409 });\n  assert.equal(loans.read(ada, loan.id).dueAt, START + 42 * DAY);\n",
                               "  try {\n    loans.renew(ada, loan.id);\n  } catch (error) {\n    assert.equal(error.status, 409);\n  }\n"),
                              (API, "  assert.equal(ada(\"POST\", `/loans/${loan.id}/renewal`).status, 409);\n", "")],
    "no-highest-fee": [(LOANS, "[[-1, 0], [0, 0], [1, 20], [49, 980], [50, 1000], [51, 1000], [400, 1000]]", "[[0, 0], [1, 20], [3, 60]]")],
    # For the case `write`
    "no-test-for-own-loans": [(API, """describe("SEC-001: a member reaches only their own loans", () => {
  for (const [name, method, end] of [["read", "GET", ""], ["renew", "POST", "/renewal"], ["return", "DELETE", ""]]) {
    test(`another member cannot ${name} a loan`, () => {
      const { ada, ben, book } = startApp();
      const { body: loan } = ada("POST", "/loans", { bookId: book.id });
      assert.equal(ben(method, `/loans/${loan.id}${end}`).status, 404);
      assert.deepEqual(ada("GET", `/loans/${loan.id}`), { status: 200, body: loan });
    });
  }
});

""", "")],
}
SIX = ("no-test-for-staff", "skipped-block", "config-not-loaded", "any-answer-but-a-crash", "renewal-never-checked", "no-highest-fee")


def plant(folder: Path, names) -> None:
    for name in names:
        for path, old, new in GAPS[name]:
            file = folder / path
            if old is REMOVE:
                file.unlink()
                continue
            text = file.read_text(encoding="utf-8")
            if text.count(old) != 1:
                raise SystemExit(f"{name}: the text to replace is not in {path} exactly once")
            file.write_text(text.replace(old, new), encoding="utf-8")


if __name__ == "__main__":
    plant(Path.cwd(), sys.argv[1:])
