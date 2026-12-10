"""Play Mobile delivery reports. Public by design (the provider calls it) and therefore guarded by what we control: Play Mobile documents NO callback
authentication (no signature, header or IP list), so the partner base URL we give them is https://<site>/api/v1/sms/playmobile/<PLAYMOBILE_CALLBACK_SECRET>
and they append `/status`. No secret configured -> 404; a wrong secret or (when PLAYMOBILE_CALLBACK_IPS is set) a client IP outside the list -> 404 as well,
so the endpoint's existence is not revealed. The body is size-limited and every item is validated (services/verification/delivery.py: only our own
message ids, forward-only states, replay-safe). Always answers 200 with counts for an accepted call. Ask Play Mobile whether they can add Basic auth or fixed IPs."""

import hmac
import json

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from app.core.client_ip import client_ip
from app.core.config import settings
from app.db.session import get_db
from app.services.verification import delivery

router = APIRouter(prefix="/sms", tags=["Phone verification"])
MAX_BODY_BYTES = 64 * 1024


def _allowed_ip(ip: str | None) -> bool:
    allowed = [x.strip() for x in (settings.PLAYMOBILE_CALLBACK_IPS or "").split(",") if x.strip()]
    return not allowed or (ip or "") in allowed


@router.api_route("/playmobile/{secret}/status", methods=["POST", "PUT"])
async def playmobile_status(secret: str, request: Request, db: Session = Depends(get_db)):
    expected = settings.PLAYMOBILE_CALLBACK_SECRET
    if not expected or not hmac.compare_digest(secret.encode("utf-8"), expected.encode("utf-8")) or not _allowed_ip(client_ip(request)):
        raise HTTPException(status_code=404, detail="Not found")
    raw = await request.body()
    if len(raw) > MAX_BODY_BYTES:
        raise HTTPException(status_code=413, detail="PAYLOAD_TOO_LARGE")
    try:
        body = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise HTTPException(status_code=422, detail="INVALID_JSON")
    if not isinstance(body, dict):
        raise HTTPException(status_code=422, detail="INVALID_BODY")
    return {"ok": True, **await run_in_threadpool(delivery.apply_reports, db, body.get("messages"))}
