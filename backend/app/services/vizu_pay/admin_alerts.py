"""A new payment request waits for the Super Admin: a push message on every device where they allow it, and a row under the bell.

Every checkout calls `new_payment` after its commit. The work then runs in a thread of its own with its own session, so the
student never waits for a push service and a failure here never touches the payment. The push uses the subscriptions and keys
of the study reminders (services/reminders); no database connection is held while the push services are contacted."""

import logging
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.reminder import PushSubscription
from app.models.user import User
from app.services.reminders import service as push
from app.services.teacher_market import common

log = logging.getLogger(__name__)

# admin pages a tap on the message opens: public/sw.js lets only these through
REQUESTS_LINK = "/admin/payments?tab=new-buyers"
BOOKS_LINK = "/admin/payments?tab=book-payments"
COINS_LINK = "/admin/economy"
TITLE = "Yangi to'lov / Neue Zahlung"
TEST_BODY = "Sinov xabari: push ishlayapti. / Testnachricht: Push funktioniert."
ICON = "/branding/icon-192.png"
TTL_SECONDS = 24 * 3600  # a phone that was off over night still gets it
_pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="payment-alert")


def new_payment(buyer: User, product: str, amount: int, link: str = REQUESTS_LINK, *, bell: bool = True) -> None:
    """Call after the payment is committed. Returns at once and never raises. `bell=False`: the caller wrote that row itself."""
    if settings.APP_ENV == "test":  # no background threads in tests, as with the scheduler round
        return
    try:
        money = f"{int(amount):,}".replace(",", " ")
        _pool.submit(_run, f"{common.display_name(buyer)}: {product} — {money} so'm", link, bell)
    except Exception:  # noqa: BLE001 — the payment is saved: an alert must never turn that into an error
        log.exception("payment alert not queued")


def _run(body: str, link: str, bell: bool) -> None:
    from app.db.session import WorkerSessionLocal

    try:
        with WorkerSessionLocal() as db:
            deliver(db, body, link, bell=bell)
    except Exception:  # noqa: BLE001
        log.exception("payment alert failed")


def deliver(db: Session, body: str, link: str, *, bell: bool = True, user_ids: list | None = None) -> dict:
    """The bell rows (committed first, so they exist even when push fails) and one push per browser of the Super Admins."""
    ids = common.super_admin_ids(db) if user_ids is None else user_ids
    if bell:
        for user_id in ids:
            common.notify(db, user_id, TITLE, body, link)
    db.commit()
    if not push.configured():
        return {"sent": 0, "failed": 0}
    found = list(db.scalars(select(PushSubscription).where(PushSubscription.user_id.in_(ids))).all())
    db.commit()  # the sessions keep loaded rows after a commit: the connection goes back to the pool while we send
    message = {"title": TITLE, "body": body, "url": link, "icon": ICON, "tag": f"vizu-payment-{uuid4().hex}"}  # own tag: none replaces another
    statuses = push.post_all([(s, message, None) for s in found], ttl=TTL_SECONDS, urgency="high")
    sent = sum([push.record_result(db, s.id, status) for s, status in zip(found, statuses)])
    db.commit()
    return {"sent": sent, "failed": len(found) - sent}


def send_test(db: Session, user_id) -> dict:
    """The admin page's test button: the same path, only to the Super Admin who pressed it, without a bell row."""
    if not push.configured():
        raise HTTPException(status_code=503, detail="REMINDERS_UNAVAILABLE")
    result = deliver(db, TEST_BODY, REQUESTS_LINK, bell=False, user_ids=[user_id])
    if not result["sent"] and not result["failed"]:
        raise HTTPException(status_code=409, detail="NO_DEVICE")
    return result
