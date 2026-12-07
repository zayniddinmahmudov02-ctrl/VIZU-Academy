"""The VIZU Coin ledger: the only code that moves VC. Everything else (rewards, purchases, shop, cash-out, admin) calls `post()` / `reverse()`.

Rules
* Double entry: a transaction is a list of legs; the sum of debits equals the sum of credits (checked here AND by a deferred database trigger). Account balance = credits - debits.
* Idempotent: `idempotency_key` is unique; posting the same key again returns the original transaction (`applied=False`), also when two requests race (unique violation).
* No negative user balance: user accounts are row-locked (ordered by id, so concurrent posts cannot deadlock) and the new balance is checked before it is written; a CHECK
  constraint backs it up. System accounts (ISSUE_*, SHOP, REDEEMED, FEES, EXPIRED) keep no cached balance (their totals come from the entries) so they never become a hot lock.
* Nothing here commits: `post()` flushes inside the caller's transaction (callers commit, or roll back everything together). Completed rows are never edited or deleted (database
  triggers); a correction is `reverse()`, a new transaction that mirrors the original and points at it (`reversal_of`, unique: one reversal per transaction)."""

from dataclasses import dataclass
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.coin import CoinLedgerAccount, CoinLedgerEntry, CoinLedgerTransaction
from app.services.coin import config

DEBIT, CREDIT = "D", "C"
USER_CODES = {"EARNED", "PURCHASED", "PROMO", "RES_EARNED", "RES_PURCHASED", "RES_PROMO"}
SYSTEM_CODES = {"ISSUE_EARNED", "ISSUE_PURCHASED", "ISSUE_PROMO", "SHOP", "COURSES", "REDEEMED", "FEES", "EXPIRED"}


@dataclass(frozen=True)
class Leg:
    code: str
    direction: str
    amount: int
    user_id: UUID | None = None  # None = a system account


def debit(code: str, amount: int, user_id=None) -> Leg:
    return Leg(code, DEBIT, amount, user_id)


def credit(code: str, amount: int, user_id=None) -> Leg:
    return Leg(code, CREDIT, amount, user_id)


def _err(status: int, code: str) -> HTTPException:
    return HTTPException(status_code=status, detail=code)


def _reference() -> str:
    return "VCT-" + uuid4().hex[:16].upper()


def _validate(legs: list[Leg]) -> None:
    if len(legs) < 2:
        raise _err(500, "LEDGER_NEEDS_TWO_LEGS")
    debits = credits = 0
    for leg in legs:
        if not isinstance(leg.amount, int) or isinstance(leg.amount, bool) or leg.amount <= 0:
            raise _err(500, "LEDGER_AMOUNT_INVALID")
        if leg.direction not in (DEBIT, CREDIT):
            raise _err(500, "LEDGER_DIRECTION_INVALID")
        if leg.user_id is None and leg.code not in SYSTEM_CODES:
            raise _err(500, "LEDGER_ACCOUNT_INVALID")
        if leg.user_id is not None and leg.code not in USER_CODES:
            raise _err(500, "LEDGER_ACCOUNT_INVALID")
        if leg.direction == DEBIT:
            debits += leg.amount
        else:
            credits += leg.amount
    if debits != credits:
        raise _err(500, "LEDGER_UNBALANCED")


def _system_account_id(db: Session, code: str) -> UUID:
    row = db.scalar(select(CoinLedgerAccount.id).where(CoinLedgerAccount.user_id.is_(None), CoinLedgerAccount.code == code))
    if row is None:
        db.execute(pg_insert(CoinLedgerAccount).values(id=uuid4(), kind="SYSTEM", code=code, user_id=None, balance=0).on_conflict_do_nothing())
        row = db.scalar(select(CoinLedgerAccount.id).where(CoinLedgerAccount.user_id.is_(None), CoinLedgerAccount.code == code))
    return row


def ensure_user_accounts(db: Session, user_id, codes=tuple(sorted(USER_CODES))) -> None:
    existing = set(db.scalars(select(CoinLedgerAccount.code).where(CoinLedgerAccount.user_id == user_id, CoinLedgerAccount.code.in_(codes))))
    for code in codes:
        if code not in existing:
            db.execute(pg_insert(CoinLedgerAccount).values(id=uuid4(), kind="USER", code=code, user_id=user_id, balance=0).on_conflict_do_nothing())


def lock_user_accounts(db: Session, user_id, codes=tuple(sorted(USER_CODES))) -> dict[str, CoinLedgerAccount]:
    """Create-if-missing, then lock the user's accounts in id order and return them fresh from the database."""
    ensure_user_accounts(db, user_id, codes)
    rows = db.scalars(
        select(CoinLedgerAccount).where(CoinLedgerAccount.user_id == user_id, CoinLedgerAccount.code.in_(codes)).order_by(CoinLedgerAccount.id)
        .with_for_update().execution_options(populate_existing=True)
    ).all()
    return {r.code: r for r in rows}


def balances(db: Session, user_id) -> dict[str, int]:
    out = dict.fromkeys(sorted(USER_CODES), 0)
    for code, balance in db.execute(select(CoinLedgerAccount.code, CoinLedgerAccount.balance).where(CoinLedgerAccount.user_id == user_id)):
        out[code] = int(balance)
    return out


def get_by_key(db: Session, key: str) -> CoinLedgerTransaction | None:
    return db.scalar(select(CoinLedgerTransaction).where(CoinLedgerTransaction.idempotency_key == key))


def post(db: Session, *, tx_type: str, legs: list[Leg], idempotency_key: str, user_id=None, source_category: str | None = None, related_type: str | None = None,
         related_id=None, description_key: str | None = None, description: str | None = None, meta: dict | None = None,
         reversal_of=None) -> tuple[CoinLedgerTransaction, bool]:
    """Writes one balanced transaction. Returns (transaction, applied): applied=False means the idempotency key had been used before and nothing changed."""
    if len(idempotency_key) > 160 or not idempotency_key:
        raise _err(500, "LEDGER_KEY_INVALID")
    existing = get_by_key(db, idempotency_key)
    if existing is not None:
        return existing, False
    _validate(legs)
    total = sum(leg.amount for leg in legs if leg.direction == DEBIT)

    user_ids = {leg.user_id for leg in legs if leg.user_id is not None}
    accounts: dict[tuple, CoinLedgerAccount | UUID] = {}
    for uid in sorted(user_ids, key=str):  # one user in practice; sorted anyway so two-user posts lock in a fixed order
        locked = lock_user_accounts(db, uid, tuple(sorted({leg.code for leg in legs if leg.user_id == uid})))
        for code, row in locked.items():
            accounts[(uid, code)] = row
    system_ids = {leg.code: _system_account_id(db, leg.code) for leg in legs if leg.user_id is None}

    delta: dict[tuple, int] = {}
    for leg in legs:
        key = (leg.user_id, leg.code)
        delta[key] = delta.get(key, 0) + (leg.amount if leg.direction == CREDIT else -leg.amount)
    for key, change in delta.items():
        if key[0] is not None and accounts[key].balance + change < 0:
            raise _err(409, "INSUFFICIENT_BALANCE")

    tx = CoinLedgerTransaction(
        reference=_reference(), type=tx_type, user_id=user_id, amount=total, currency="VC", source_category=source_category, related_type=related_type,
        related_id=str(related_id)[:80] if related_id is not None else None, idempotency_key=idempotency_key, status="COMPLETED", description_key=description_key,
        description=description[:300] if description else None, reversal_of=reversal_of, meta=meta,
    )
    try:
        with db.begin_nested():
            db.add(tx)
            db.flush()
    except IntegrityError:
        existing = get_by_key(db, idempotency_key)
        if existing is not None:  # a parallel request with the same key won
            return existing, False
        raise
    for key, change in delta.items():
        if key[0] is not None:
            accounts[key].balance += change
    for leg in legs:
        account_id = accounts[(leg.user_id, leg.code)].id if leg.user_id is not None else system_ids[leg.code]
        db.add(CoinLedgerEntry(transaction_id=tx.id, account_id=account_id, direction=leg.direction, amount=leg.amount))
    db.flush()
    return tx, True


def reverse(db: Session, tx_id, *, reason: str, idempotency_key: str | None = None, description_key: str = "reversal", user_id=None,
            tx_type: str = "REVERSAL") -> tuple[CoinLedgerTransaction, bool]:
    """Mirrors an earlier transaction with opposite legs (type REVERSAL, or REFUND for a returned purchase). A reversal / refund itself cannot be reversed; a transaction is
    reversed at most once."""
    original = db.get(CoinLedgerTransaction, tx_id)
    if original is None:
        raise _err(404, "TRANSACTION_NOT_FOUND")
    if original.type in ("REVERSAL", "REFUND"):
        raise _err(409, "REVERSAL_CANNOT_BE_REVERSED")
    key = idempotency_key or f"reversal:{original.id}"
    existing = get_by_key(db, key)
    if existing is not None:
        return existing, False
    if db.scalar(select(CoinLedgerTransaction.id).where(CoinLedgerTransaction.reversal_of == original.id)) is not None:
        raise _err(409, "ALREADY_REVERSED")
    rows = db.execute(
        select(CoinLedgerAccount.code, CoinLedgerAccount.user_id, CoinLedgerEntry.direction, CoinLedgerEntry.amount)
        .join(CoinLedgerAccount, CoinLedgerAccount.id == CoinLedgerEntry.account_id).where(CoinLedgerEntry.transaction_id == original.id)
    ).all()
    legs = [Leg(code, CREDIT if direction == DEBIT else DEBIT, int(amount), uid) for code, uid, direction, amount in rows]
    return post(db, tx_type=tx_type, legs=legs, idempotency_key=key, user_id=user_id if user_id is not None else original.user_id, source_category=original.source_category,
                related_type="ledger_transaction", related_id=original.id, description_key=description_key, description=reason[:300] if reason else None,
                meta={"reverses": str(original.reference)}, reversal_of=original.id)


def is_reversed(db: Session, tx_id) -> bool:
    return db.scalar(select(CoinLedgerTransaction.id).where(CoinLedgerTransaction.reversal_of == tx_id)) is not None


def credit_user(db: Session, *, user_id, category: str, amount: int, tx_type: str, idempotency_key: str, **kwargs) -> tuple[CoinLedgerTransaction, bool]:
    """Creates `amount` VC of `category` for the user (counterparty: the ISSUE_<category> system account)."""
    return post(db, tx_type=tx_type, legs=[debit(config.ISSUE[category], amount), credit(category, amount, user_id)], idempotency_key=idempotency_key, user_id=user_id,
                source_category=category, **kwargs)
