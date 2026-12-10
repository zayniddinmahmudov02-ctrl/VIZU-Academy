from datetime import datetime, timezone
from uuid import UUID

from fastapi import (
    Depends,
    HTTPException,
    status,
)

from fastapi.concurrency import run_in_threadpool
from fastapi.security import OAuth2PasswordBearer

from jose import ExpiredSignatureError, JWTError

from sqlalchemy.orm import Session

from app.core.security import (
    decode_access_token,
)
from app.core.security.roles import UserRole

from app.db.session import get_db

from app.models.user import User
from app.repositories.refresh_token import RefreshTokenRepository
from app.services.verification import enforcement

from app.services.auth.service import (
    get_user_by_id,
)

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/auth/login",
)

# auto_error=False — a missing/invalid token resolves to None instead of a
# 401, for endpoints that are browsable anonymously but behave differently
# for a logged-in (and possibly Premium) user, e.g. the public mock-exam
# routes.
oauth2_scheme_optional = OAuth2PasswordBearer(
    tokenUrl="/auth/login",
    auto_error=False,
)


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Resolves the authenticated User from the bearer token (the work is in _resolve_current_user).

    It runs blocking DB queries (session check, user lookup) on EVERY authenticated request, so they run in FastAPI's threadpool:
    executed directly in this coroutine they stalled the whole event loop - every request of the backend - for as long as they
    waited for a pooled connection."""
    user = await run_in_threadpool(_resolve_current_user, token, db)
    enforcement.raise_if_unverified(user)  # mandatory phone verification: the one central gate for every role and module
    return user


async def get_current_user_unverified_ok(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Same session / ban / revocation checks as get_current_user, but WITHOUT the phone-verification gate. Only for the endpoints an
    unverified account needs: the verification flow itself, reading its own profile, language, and (via tokens) logout / refresh."""
    return await run_in_threadpool(_resolve_current_user, token, db)


def _resolve_current_user(
    token: str,
    db: Session,
) -> User:
    """Resolves the authenticated User from the bearer token.

    Every failure mode is turned into a clean 401 with a specific reason —
    never a KeyError/ValueError bubbling up as an unhandled 500. A missing
    Authorization header is already rejected by OAuth2PasswordBearer itself
    (auto_error=True) before this function runs.
    """

    try:
        payload = decode_access_token(token)
    except ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expired",
        )
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )

    user_id = payload.get("sub")

    # purpose-scoped grants (video stream, LMS resource, admin preview) are
    # signed with the same key but are never a login credential
    if not user_id or payload.get("purpose") is not None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )

    # Logout / password change revoke the session server-side: an access
    # token of a session without a live refresh token is refused at once,
    # not only when it expires. Tokens without `sid` (issued before session
    # ids existed, or admin impersonation) keep their plain expiry.
    session_id = payload.get("sid")
    if session_id is not None:
        try:
            sid = UUID(str(session_id))
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token",
            )
        if not RefreshTokenRepository(db).session_is_active(sid, datetime.now(timezone.utc).replace(tzinfo=None)):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Session ended",
            )

    try:
        user = get_user_by_id(
            db=db,
            user_id=user_id,
        )
    except (ValueError, TypeError):
        # sub claim wasn't a well-formed UUID (or wasn't a string at all,
        # e.g. a forged/corrupted token) — UUID() raises ValueError for a
        # malformed string and TypeError for a non-string input.
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    # Sessions ended by a password reset: access tokens issued before
    # users.tokens_valid_after are no longer accepted (NULL = no restriction).
    if user.tokens_valid_after is not None:
        issued_at = payload.get("iat")
        if not isinstance(issued_at, (int, float)) or int(issued_at) < int(user.tokens_valid_after.timestamp()):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token revoked",
            )

    # Re-check standing on every request, not just at login — a ban or
    # suspension applied mid-session must take effect immediately instead
    # of waiting for the access token to naturally expire.
    if user.is_banned:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="This account has been banned.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="This account is inactive.",
        )

    if user.suspended_until and user.suspended_until > datetime.now(timezone.utc).replace(tzinfo=None):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="This account is suspended.",
        )

    return user


async def get_current_user_optional(
    token: str | None = Depends(oauth2_scheme_optional),
    db: Session = Depends(get_db),
) -> User | None:
    """Same resolution as get_current_user, but resolves to None instead
    of raising for "no token" or "invalid/expired/banned/etc" — for
    endpoints that are browsable anonymously but must still recognize a
    logged-in (and possibly Premium) caller, e.g. the public mock-exam
    routes gating content behind Premium."""
    if not token:
        return None
    try:
        return await get_current_user(token=token, db=db)
    except HTTPException:
        return None


async def require_super_admin(
    current_user: User = Depends(get_current_user),
) -> User:
    """Gate for /admin/* routes. SUPER_ADMIN only — matches the panel spec
    ("Only SUPER_ADMIN can access /admin"). Enforced here server-side; the
    frontend route guard is a UX convenience only, never the source of truth.
    """

    if current_user.role != UserRole.SUPER_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Super admin access required",
        )

    return current_user


async def require_admin_panel_access(
    current_user: User = Depends(get_current_user),
) -> User:
    """Broader gate for admin-panel read endpoints usable by any staff role
    (ADMIN, CONTENT_MANAGER, PAYMENT_MANAGER, SUPPORT, TEACHER), not just
    SUPER_ADMIN. Write/destructive endpoints should still use
    `require_super_admin` or a more specific role check until per-module
    permissions are built out.
    """

    if current_user.role not in UserRole.ADMIN_PANEL_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin panel access required",
        )

    return current_user


CONTENT_EDITOR_ROLES = {UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.CONTENT_MANAGER}


async def require_content_editor(
    current_user: User = Depends(get_current_user),
) -> User:
    """Course content changes (VIZU LMS editor, lesson media): SUPER_ADMIN,
    ADMIN and CONTENT_MANAGER."""

    if current_user.role not in CONTENT_EDITOR_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Content editor access required",
        )

    return current_user


async def require_teacher_panel_access(
    current_user: User = Depends(get_current_user),
) -> User:
    """Gate for /teacher/* routes. TEACHER or SUPER_ADMIN only — a plain
    ADMIN/CONTENT_MANAGER/PAYMENT_MANAGER/SUPPORT account has no Teacher
    Panel access (that's not what those roles are for), but SUPER_ADMIN
    always does, matching the panel-switcher spec ("the special account,
    already SUPER_ADMIN, must reach Student + Teacher + Admin panels").
    Enforced here server-side; the frontend TeacherGuard is a UX
    convenience only, never the source of truth.
    """

    _check_teacher_panel(current_user)
    return current_user


def _check_teacher_panel(current_user: User) -> None:
    if current_user.role not in (UserRole.TEACHER, UserRole.SUPER_ADMIN):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Teacher panel access required",
        )

    # an admin-created teacher works only after setting an own password (Team)
    if current_user.must_change_password is True:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="PASSWORD_CHANGE_REQUIRED",
        )


def require_student_control(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> User:
    """Gate for the read-only Kontroll area (/teacher/kontroll/*: every student's activity). The Teacher Panel rule first
    (TEACHER or SUPER_ADMIN, own password set), then SUPER_ADMIN or a TEACHER whose teacher_profiles.can_access_student_control
    is true (set only by a SUPER_ADMIN in Admin → Team). Everyone else: 403. A sync dependency on purpose (runs in the
    threadpool, not on the event loop)."""

    from app.services.teacher.team import can_access_control

    _check_teacher_panel(current_user)
    if not can_access_control(db, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="KONTROLL_ACCESS_REQUIRED",
        )

    return current_user
