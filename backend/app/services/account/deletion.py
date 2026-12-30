"""Account deletion requests (Google Play: a way to ask for the deletion of the account and its data, in the app and on the web).

Creating a request deletes NOTHING: it is stored, the super admins get a panel notification, and the team processes it with
`app/scripts/account_deletion.py` (plan -> backup -> `apply --confirm <plan id>`). Business rules only; the routers stay thin."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security.password import verify_password
from app.models.account_deletion_request import STATUS_PENDING, AccountDeletionRequest
from app.models.user import User
from app.services.auth import rate_limit
from app.services.teacher_market.common import notify_admins

TELEGRAM_EMAIL_DOMAIN = "telegram.local"  # accounts made through Telegram have no password the person knows
MAX_IDENTIFIER = 255
MAX_MESSAGE = 1000


class DeletionError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def needs_password(user: User) -> bool:
    """Telegram-created accounts have a generated password nobody knows: for them the signed-in session plus the typed confirmation is the check."""
    return not (user.email or "").lower().endswith("@" + TELEGRAM_EMAIL_DOMAIN)  # Mini App and bot sign-in accounts


def pending_for(db: Session, user_id) -> AccountDeletionRequest | None:
    return db.scalar(select(AccountDeletionRequest).where(AccountDeletionRequest.user_id == user_id, AccountDeletionRequest.status == STATUS_PENDING))


def status_for(db: Session, user: User) -> dict:
    row = pending_for(db, user.id)
    return {"pending": row is not None, "requested_at": row.created_at if row else None, "needs_password": needs_password(user)}


def request_from_account(db: Session, user: User, password: str | None, message: str | None) -> dict:
    """A signed-in person asks for the deletion of their own account (password re-entered unless the account has none the person knows)."""
    if needs_password(user) and not (password and verify_password(password, user.password_hash)):
        raise DeletionError("PASSWORD_INVALID")
    row = pending_for(db, user.id)
    if row is None:
        row = AccountDeletionRequest(user_id=user.id, source="app", message=(message or "").strip()[:MAX_MESSAGE] or None)
        db.add(row)
        notify_admins(db, "Konto-Löschung angefragt", "Ein Konto hat die Löschung beantragt (Google-Play-App / Einstellungen). Bitte prüfen und mit app/scripts/account_deletion.py verarbeiten.", "/admin")
        db.commit()
        db.refresh(row)
    return {"pending": True, "requested_at": row.created_at}


def request_from_web(db: Session, identifier: str, message: str | None, ip: str | None) -> None:
    """The public form: it says nothing about whether such an account exists. The team checks the identity by hand before anything is deleted."""
    identifier = (identifier or "").strip()
    if not 3 <= len(identifier) <= MAX_IDENTIFIER:
        raise DeletionError("IDENTIFIER_INVALID")
    rate_limit.check_and_record_deletion_request(db, ip)
    db.add(AccountDeletionRequest(source="web", identifier=identifier, message=(message or "").strip()[:MAX_MESSAGE] or None))
    notify_admins(db, "Konto-Löschung angefragt", "Über das öffentliche Formular wurde eine Konto-Löschung angefragt. Bitte die Identität prüfen und mit app/scripts/account_deletion.py verarbeiten.", "/admin")
    db.commit()
