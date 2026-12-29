/** Rules of the library: who has which book, until when, and what a late return costs. */
const DAY = 24 * 60 * 60 * 1000;
const LOAN_DAYS = 21;
const FEE_CENTS = 20;
const HIGHEST_FEE_CENTS = 1000;

export class Refused extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

export function fee(dueAt, returnedAt) {
  const days = Math.ceil((returnedAt - dueAt) / DAY);
  return Math.min(Math.max(days, 0) * FEE_CENTS, HIGHEST_FEE_CENTS);
}

export function createLoans(now = Date.now) {
  const books = new Map();
  const loans = new Map();

  function own(member, id) {
    const loan = loans.get(id);
    if (!loan || loan.memberId !== member.id) throw new Refused(404, "no such loan");
    return loan;
  }

  return {
    addBook(title) {
      const book = { id: `book-${books.size + 1}`, title };
      books.set(book.id, book);
      return { ...book };
    },

    books: () => [...books.values()].map((book) => ({ ...book })),

    borrow(member, bookId) {
      if (!books.has(bookId)) throw new Refused(404, "no such book");
      if ([...loans.values()].some((loan) => loan.bookId === bookId)) throw new Refused(409, "the book is lent");
      const loan = { id: `loan-${bookId}-${now()}`, bookId, memberId: member.id, dueAt: now() + LOAN_DAYS * DAY, renewed: false };
      loans.set(loan.id, loan);
      return { ...loan };
    },

    list: (member) => [...loans.values()].filter((loan) => loan.memberId === member.id).map((loan) => ({ ...loan })),

    read: (member, id) => ({ ...own(member, id) }),

    renew(member, id) {
      const loan = own(member, id);
      if (now() > loan.dueAt) throw new Refused(409, "an overdue loan cannot be renewed");
      if (loan.renewed) throw new Refused(409, "a loan can be renewed once");
      loan.dueAt += LOAN_DAYS * DAY;
      loan.renewed = true;
      return { ...loan };
    },

    giveBack(member, id) {
      const loan = own(member, id);
      loans.delete(id);
      return { feeCents: fee(loan.dueAt, now()) };
    },
  };
}
