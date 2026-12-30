"""Processing of account deletion requests: `plan` (read-only) and `apply` (anonymise), run from `app/scripts/account_deletion.py`.

What `apply` does to a STUDENT account: the identity is erased (name, e-mail, username, phone numbers, Telegram id, photo reference), the
password is replaced by a random one, the account is closed, every session is revoked, and the login history, the phone verification attempts
and the personal notifications are deleted. What it keeps: payment / order records and the audit log (accounting and fraud duties), and the
learning results, submissions and chat posts WITHOUT any link to the person (they point to an anonymous closed account). Voice recordings and
payment receipt images are NOT touched here: `plan` counts them and the team removes the files by hand after the backup (see the report).
Staff accounts (any role except STUDENT) are never anonymised by this tool: the request is marked rejected with a note."""

import hashlib
import secrets
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from app.core.security.password import hash_password
from app.core.security.roles import UserRole
from app.models.account_deletion_request import STATUS_COMPLETED, STATUS_PENDING, STATUS_REJECTED, AccountDeletionRequest
from app.models.audit_log import AuditLog
from app.models.login_history import LoginHistory
from app.models.notification import Notification
from app.models.phone_verification_challenge import PhoneVerificationChallenge
from app.models.refresh_token import RefreshToken
from app.models.reminder import PushSubscription, ReminderSend, ReminderSetting
from app.models.speaking_submission import SpeakingSubmission
from app.models.student_speaking import StudentSpeaking
from app.models.telegram_login import TelegramLogin
from app.models.user import User
from app.services.auth.identifier import InvalidIdentifier, parse_identifier


def _now() -> datetime:
    return datetime.now(timezone.utc)


def find_user(db: Session, request: AccountDeletionRequest) -> User | None:
    """The account a request is about: the signed-in requester, or (public form) an exact match of what was typed. None = no match."""
    if request.user_id is not None:
        return db.get(User, request.user_id)
    raw = (request.identifier or "").strip()
    if not raw:
        return None
    conditions = [func.lower(User.email) == raw.lower(), func.lower(User.username) == raw.lower()]
    try:
        phone = parse_identifier(raw).value
        conditions += [User.login_phone == phone, User.phone_verified_number == phone, User.phone_number == phone]
    except InvalidIdentifier:
        pass
    matches = list(db.scalars(select(User).where(or_(*conditions))).unique())
    return matches[0] if len(matches) == 1 else None  # more than one account would be ambiguous: by hand


def _counts(db: Session, user_id) -> dict:
    return {
        "sessions": db.scalar(select(func.count()).select_from(RefreshToken).where(RefreshToken.user_id == user_id)) or 0,
        "login_history": db.scalar(select(func.count()).select_from(LoginHistory).where(LoginHistory.user_id == user_id)) or 0,
        "notifications": db.scalar(select(func.count()).select_from(Notification).where(Notification.user_id == user_id)) or 0,
        "speaking_recordings": (db.scalar(select(func.count()).select_from(SpeakingSubmission).where(SpeakingSubmission.user_id == user_id)) or 0)
        + (db.scalar(select(func.count()).select_from(StudentSpeaking).where(StudentSpeaking.user_id == user_id, StudentSpeaking.storage_path.is_not(None))) or 0),
    }


def plan(db: Session) -> dict:
    """READ-ONLY. Pending requests, the account each one resolves to (masked: no names, e-mails or numbers) and what would happen."""
    rows = list(db.scalars(select(AccountDeletionRequest).where(AccountDeletionRequest.status == STATUS_PENDING).order_by(AccountDeletionRequest.created_at)))
    items = []
    for r in rows:
        user = find_user(db, r)
        if user is None:
            action, user_id, counts = "NO_MATCH (check by hand, then reject or fix the identifier)", None, {}
        elif user.role != UserRole.STUDENT:
            action, user_id, counts = "STAFF_ACCOUNT (not touched; request is rejected)", user.id, {}
        else:
            action, user_id, counts = "ANONYMISE", user.id, _counts(db, user.id)
        items.append({"request_id": r.id, "source": r.source, "created_at": r.created_at, "user_id": user_id, "action": action, "counts": counts})
    digest = hashlib.sha256("|".join(f"{i['request_id']}:{i['user_id']}:{i['action'][:9]}" for i in items).encode()).hexdigest()[:12]
    return {"plan_id": digest, "requests": items}


def apply(db: Session, backup_dir: Path, confirm: str) -> dict:
    if not backup_dir.is_dir() or not any(backup_dir.iterdir()):
        raise RuntimeError("backup directory is missing or empty: take and verify a backup first")
    current = plan(db)
    if confirm != current["plan_id"]:
        raise RuntimeError(f"plan id mismatch (current plan {current['plan_id']}): run `plan` again and confirm that id")
    report = {"plan_id": current["plan_id"], "anonymised": 0, "rejected": 0, "details": []}
    for item in current["requests"]:
        req = db.get(AccountDeletionRequest, item["request_id"])
        if item["action"] == "ANONYMISE":
            _anonymise(db, db.get(User, item["user_id"]))
            req.status, req.note = STATUS_COMPLETED, "account anonymised"
            report["anonymised"] += 1
        else:
            req.status, req.note = STATUS_REJECTED, item["action"]
            report["rejected"] += 1
        req.processed_at = _now()
        report["details"].append({"request_id": str(req.id), "result": req.status})
    db.commit()
    return report


def _anonymise(db: Session, user: User) -> None:
    uid = user.id
    tag = uid.hex[:12] if hasattr(uid, "hex") else str(uid).replace("-", "")[:12]
    db.execute(delete(RefreshToken).where(RefreshToken.user_id == uid))
    db.execute(delete(LoginHistory).where(LoginHistory.user_id == uid))
    db.execute(delete(PhoneVerificationChallenge).where(PhoneVerificationChallenge.user_id == uid))
    db.execute(delete(TelegramLogin).where(TelegramLogin.user_id == uid))  # the bot sign-in no longer leads to the closed account
    db.execute(delete(Notification).where(Notification.user_id == uid))
    for model in (PushSubscription, ReminderSetting, ReminderSend):
        db.execute(delete(model).where(model.user_id == uid))
    user.email = f"deleted-{tag}@deleted.invalid"
    user.username = f"deleted-{tag}"
    user.password_hash = hash_password(secrets.token_urlsafe(32))
    user.first_name = "Deleted"
    user.last_name = None
    user.phone_number = None
    user.country = None
    user.profile_image = None
    user.telegram_id = None
    user.login_phone = None
    user.phone_verified_number = None
    user.phone_verified_at = None
    user.phone_verification_method = None
    user.is_active = False
    user.is_verified = False
    user.tokens_valid_after = _now()
    db.add(AuditLog(action="account_deleted_anonymised", target_user_id=uid, details="account anonymised on request (app/scripts/account_deletion.py)"))
