"""Shareable invitation links to ONE video room (group video lesson or special lesson).

* Who creates / sees / revokes: the room's host only — the group's teacher or a SUPER_ADMIN, or the special lesson's teacher / SUPER_ADMIN
  (permissions.moderate_room; others 404 / 403). A teacher lists only invitations of rooms they host; a SUPER_ADMIN lists all.
* The link token is HMAC-SHA256(SECRET_KEY, random nonce) — unguessable, never an id, never stored (only its hash is); the host can copy it
  again. A room id is not an authorization: access is checked on every join.
* A signed-in user with a valid link sees the lesson (title, teacher, description, validity) and accepts it; acceptance is recorded once per
  user and opens that room only. Accept refuses revoked / expired links, a finished or unavailable lesson and a full invitation
  (max_participants, counted under a row lock). Preview / accept / create are rate limited.
* Revoking (or expiry) ends the access it gave; a revoked guest who is inside the live room is removed from LiveKit."""

import base64
import hashlib
import hmac
import secrets
from datetime import timedelta
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.study_group import GROUP_ACTIVE, GROUP_BLOCKED, StudyGroup
from app.models.user import User
from app.models.video_invitation import VideoRoomInvitation, VideoRoomInvitee
from app.models.video_room import CONN_JOINING, CONN_REMOVED, ONLINE, ROOM_LIVE, ROOM_SCHEDULED, VideoRoom, VideoRoomParticipant
from app.services.study_groups.access import audit, display_name, is_super_admin, now
from app.services.video_rooms import livekit_service as lk
from app.services.video_rooms.permissions import moderate_room
from app.services.video_rooms.service import error, event, limit, participant

ACTIVE, EXPIRED, REVOKED, FULL, LESSON_ENDED, UNAVAILABLE = "ACTIVE", "EXPIRED", "REVOKED", "FULL", "LESSON_ENDED", "UNAVAILABLE"
DEFAULT_HOURS = 72
MAX_HOURS = 24 * 30
LINK_PREFIX = "/video-invite/"
OPEN_ROOMS = (ROOM_SCHEDULED, ROOM_LIVE)


# ---------- token ----------

def _token(nonce: str) -> str:
    mac = hmac.new(settings.SECRET_KEY.encode(), f"video-invite:v1:{nonce}".encode(), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(mac).rstrip(b"=").decode()


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


# ---------- the room behind an invitation ----------

def _lesson_of(db: Session, room: VideoRoom):
    if room.special_lesson_id is None:
        return None
    from app.models.teacher_market import SpecialLesson

    return db.get(SpecialLesson, room.special_lesson_id)


def _group_of(db: Session, room: VideoRoom) -> StudyGroup | None:
    return db.get(StudyGroup, room.group_id) if room.group_id else None


def _teacher_name(db: Session, room: VideoRoom) -> str:
    lesson = _lesson_of(db, room)
    if lesson is not None:
        return display_name(lesson.teacher)
    group = _group_of(db, room)
    return display_name(db.get(User, group.teacher_id)) if group is not None and group.teacher_id else display_name(room.creator)


def _room_available(db: Session, room: VideoRoom) -> bool:
    if room.special_lesson_id is not None:
        from app.models.teacher_market import SL_APPROVED

        lesson = _lesson_of(db, room)
        return lesson is not None and lesson.status == SL_APPROVED
    group = _group_of(db, room)
    return group is not None and group.status == GROUP_ACTIVE


def accepted_count(db: Session, invitation_id) -> int:
    return db.scalar(select(func.count()).select_from(VideoRoomInvitee).where(VideoRoomInvitee.invitation_id == invitation_id)) or 0


def status_of(db: Session, inv: VideoRoomInvitation) -> str:
    """The link's own state (not counting seats): revoked, expired, lesson over / unavailable, else active."""
    if inv.revoked_at is not None:
        return REVOKED
    if inv.expires_at <= now():
        return EXPIRED
    if inv.room.status not in OPEN_ROOMS:
        return LESSON_ENDED
    return ACTIVE if _room_available(db, inv.room) else UNAVAILABLE


def _invitation_out(db: Session, inv: VideoRoomInvitation) -> dict:
    group = _group_of(db, inv.room)
    count = accepted_count(db, inv.id)
    status = status_of(db, inv)
    if status == ACTIVE and inv.max_participants is not None and count >= inv.max_participants:
        status = FULL
    return {
        "id": inv.id, "status": status, "created_at": inv.created_at, "expires_at": inv.expires_at, "max_participants": inv.max_participants,
        "accepted_count": count, "created_by": display_name(inv.creator), "revoked_at": inv.revoked_at,
        "path": LINK_PREFIX + _token(inv.nonce),
        "room": {"id": inv.room.id, "title": inv.room.title, "status": inv.room.status, "scheduled_at": inv.room.scheduled_at,
                 "group_name": group.name if group else None, "special_lesson": inv.room.special_lesson_id is not None},
    }


def _hosted_room_condition(user: User):
    from app.models.teacher_market import SpecialLesson

    own_groups = select(StudyGroup.id).where(StudyGroup.teacher_id == user.id, StudyGroup.status != GROUP_BLOCKED)
    own_lessons = select(SpecialLesson.id).where(SpecialLesson.teacher_id == user.id)
    return or_(VideoRoom.group_id.in_(own_groups), VideoRoom.special_lesson_id.in_(own_lessons))


# ---------- host ----------

def invitable_rooms(db: Session, user: User) -> list[dict]:
    """Scheduled / live lessons the caller hosts (a SUPER_ADMIN: all of them)."""
    query = select(VideoRoom).where(VideoRoom.status.in_(OPEN_ROOMS))
    if not is_super_admin(user):
        query = query.where(_hosted_room_condition(user))
    rooms = db.scalars(query.order_by(VideoRoom.status.asc(), VideoRoom.scheduled_at.asc().nulls_first()).limit(200))
    out = []
    for room in rooms:
        if not _room_available(db, room):
            continue
        group = _group_of(db, room)
        out.append({"id": room.id, "title": room.title, "status": room.status, "scheduled_at": room.scheduled_at,
                    "group_name": group.name if group else None, "special_lesson": room.special_lesson_id is not None})
    return out


def create(db: Session, user: User, room_id: UUID, expires_in_hours: int | None, max_participants: int | None, ip: str | None) -> dict:
    room, group = moderate_room(db, user, room_id)
    if room.status not in OPEN_ROOMS:
        raise error(409, "INVITE_ROOM_CLOSED")
    if not _room_available(db, room):
        raise error(409, "INVITE_ROOM_UNAVAILABLE")
    limit(db, user, "invite_create", ip)
    nonce = secrets.token_urlsafe(32)
    inv = VideoRoomInvitation(room_id=room.id, created_by=user.id, nonce=nonce, token_hash=_hash(_token(nonce)),
                              expires_at=now() + timedelta(hours=expires_in_hours or DEFAULT_HOURS), max_participants=max_participants)
    db.add(inv)
    db.flush()
    event(db, room, user.id, "invitation_created", {"invitation_id": str(inv.id)})
    if group is not None:
        audit(db, group.id, user.id, "video_invitation_created", "video_room", room.id, {"invitation_id": str(inv.id)})
    db.commit()
    db.refresh(inv)
    return _invitation_out(db, inv)


def list_mine(db: Session, user: User, room_id: UUID | None = None, limit_rows: int = 200) -> list[dict]:
    query = select(VideoRoomInvitation).join(VideoRoom, VideoRoom.id == VideoRoomInvitation.room_id)
    if room_id is not None:
        query = query.where(VideoRoomInvitation.room_id == room_id)
    if not is_super_admin(user):
        query = query.where(_hosted_room_condition(user))
    rows = db.scalars(query.order_by(VideoRoomInvitation.created_at.desc()).limit(limit_rows)).unique()
    return [_invitation_out(db, inv) for inv in rows]


def _managed(db: Session, user: User, invitation_id: UUID, lock: bool = False) -> VideoRoomInvitation:
    query = select(VideoRoomInvitation).where(VideoRoomInvitation.id == invitation_id)
    if lock:
        query = query.with_for_update(of=VideoRoomInvitation)
    inv = db.scalar(query)
    if inv is None:
        raise error(404, "INVITATION_NOT_FOUND")
    moderate_room(db, user, inv.room_id)  # not the host: 404 / 403
    return inv


def invitees(db: Session, user: User, invitation_id: UUID) -> list[dict]:
    inv = _managed(db, user, invitation_id)
    rows = db.scalars(select(VideoRoomInvitee).where(VideoRoomInvitee.invitation_id == inv.id).order_by(VideoRoomInvitee.accepted_at.asc()))
    out = []
    for row in rows:
        p = participant(db, inv.room_id, row.user_id)
        out.append({"user_id": row.user_id, "name": display_name(row.user), "accepted_at": row.accepted_at,
                    "connection_status": p.connection_status if p else None, "joined_at": p.joined_at if p else None})
    return out


def _has_own_access(db: Session, user: User, room: VideoRoom) -> bool:
    """Access without any invitation (group member / manager)."""
    if room.group_id is None:
        return True  # special lessons are open to every active user anyway
    from app.services.study_groups.access import require_view

    try:
        require_view(db, user, room.group_id)
    except Exception:  # noqa: BLE001 — any refusal means: no access of their own
        return False
    return True


def revoke(db: Session, user: User, invitation_id: UUID) -> dict:
    inv = _managed(db, user, invitation_id, lock=True)
    if inv.revoked_at is not None:
        return _invitation_out(db, inv)
    room = inv.room
    inv.revoked_at, inv.revoked_by = now(), user.id
    db.flush()
    guests = list(db.scalars(select(VideoRoomInvitee.user_id).where(VideoRoomInvitee.invitation_id == inv.id)))
    removed = []
    for uid in guests:
        guest = db.get(User, uid)
        if guest is None or _has_own_access(db, guest, room):
            continue
        still_invited = db.scalar(select(VideoRoomInvitee.id).join(VideoRoomInvitation, VideoRoomInvitation.id == VideoRoomInvitee.invitation_id)
                                  .where(VideoRoomInvitee.user_id == uid, VideoRoomInvitation.room_id == room.id,
                                         VideoRoomInvitation.revoked_at.is_(None), VideoRoomInvitation.expires_at > now()).limit(1))
        p = participant(db, room.id, uid)
        if still_invited is None and p is not None and p.connection_status in (*ONLINE, CONN_JOINING):
            p.connection_status, p.removed_at, p.removed_by, p.hand_raised_at = CONN_REMOVED, now(), user.id, None
            removed.append(str(uid))
    event(db, room, user.id, "invitation_revoked", {"invitation_id": str(inv.id), "removed": len(removed)})
    if room.group_id is not None:
        audit(db, room.group_id, user.id, "video_invitation_revoked", "video_room", room.id, {"invitation_id": str(inv.id)})
    db.commit()
    if removed and room.status == ROOM_LIVE and lk.configured():
        for identity in removed:
            try:
                lk.gateway.remove(room.room_name, identity)
            except lk.LiveKitUnavailable:
                pass  # the webhook also removes anyone who may not stay
    db.refresh(inv)
    return _invitation_out(db, inv)


# ---------- guest (the link) ----------

def _by_token(db: Session, token: str, lock: bool = False) -> VideoRoomInvitation:
    query = select(VideoRoomInvitation).where(VideoRoomInvitation.token_hash == _hash(token))
    if lock:
        query = query.with_for_update(of=VideoRoomInvitation)
    inv = db.scalar(query)
    if inv is None:
        raise error(404, "INVITATION_NOT_FOUND")
    return inv


def _accepted(db: Session, inv: VideoRoomInvitation, user: User) -> bool:
    return db.scalar(select(VideoRoomInvitee.id).where(VideoRoomInvitee.invitation_id == inv.id, VideoRoomInvitee.user_id == user.id)) is not None


def preview(db: Session, user: User, token: str, ip: str | None) -> dict:
    limit(db, user, "invite_preview", ip)
    db.commit()  # the attempt counts even when the token is wrong
    inv = _by_token(db, token)
    room = inv.room
    status, joined = status_of(db, inv), _accepted(db, inv, user)
    if status == ACTIVE and not joined and inv.max_participants is not None and accepted_count(db, inv.id) >= inv.max_participants:
        status = FULL
    return {"status": status, "title": room.title, "description": room.description, "teacher": _teacher_name(db, room),
            "room_status": room.status, "scheduled_at": room.scheduled_at, "expires_at": inv.expires_at, "already_joined": joined,
            # the room page: only once the link was accepted and is still valid
            "room_id": room.id if joined and status == ACTIVE else None}


def accept(db: Session, user: User, token: str, ip: str | None) -> dict:
    limit(db, user, "invite_accept", ip)
    db.commit()
    inv = _by_token(db, token, lock=True)
    room = inv.room
    status = status_of(db, inv)
    if status != ACTIVE:
        raise error(409, f"INVITATION_{status}")
    p = participant(db, room.id, user.id)
    if p is not None and p.blocked:
        raise error(403, "VIDEO_ROOM_REMOVED")
    if not _accepted(db, inv, user):
        if inv.max_participants is not None and accepted_count(db, inv.id) >= inv.max_participants:
            raise error(409, "INVITATION_FULL")
        db.add(VideoRoomInvitee(invitation_id=inv.id, user_id=user.id, accepted_at=now()))
        try:
            db.flush()
        except IntegrityError:  # a second click at the same moment
            db.rollback()
            return {"room_id": room.id, "room_status": room.status}
        event(db, room, user.id, "invitation_accepted", {"invitation_id": str(inv.id)})
    db.commit()
    return {"room_id": room.id, "room_status": room.status}
