"""Web Push on `cryptography` alone: VAPID (RFC 8292) and the aes128gcm payload encryption (RFC 8291 / 8188).

The subscription endpoint comes from the client, so only known push services are contacted (no SSRF) and redirects are not
followed. The endpoint is a secret capability URL: only its host is ever logged."""

import base64
import hashlib
import hmac
import json
import logging
import os
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

log = logging.getLogger(__name__)

_HOSTS = ("fcm.googleapis.com", "android.googleapis.com", "web.push.apple.com")
_SUFFIXES = (".push.services.mozilla.com", ".notify.windows.com", ".push.apple.com")
_RECORD_SIZE = 4096
TIMEOUT = 10


def b64encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def b64decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def endpoint_allowed(url: str) -> bool:
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        return False
    if parts.scheme != "https" or parts.username or parts.password or port not in (None, 443):
        return False
    host = (parts.hostname or "").lower()
    if host in _HOSTS:
        return True
    if host.endswith(".google.com"):  # Chrome also hands out FCM endpoints on a google.com host
        return parts.path.startswith("/fcm/")
    return host.endswith(_SUFFIXES)


def _public_key(raw: bytes) -> ec.EllipticCurvePublicKey:
    return ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), raw)


def keys_valid(p256dh: str, auth: str) -> bool:
    try:
        point, secret = b64decode(p256dh), b64decode(auth)
        if len(point) != 65 or len(secret) != 16:
            return False
        _public_key(point)
    except (ValueError, TypeError):
        return False
    return True


def _private_key(value: str) -> ec.EllipticCurvePrivateKey:
    return ec.derive_private_key(int.from_bytes(b64decode(value), "big"), ec.SECP256R1())


def _public_bytes(key: ec.EllipticCurvePrivateKey) -> bytes:
    return key.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)


def generate_vapid_keys() -> tuple[str, str]:
    """(public, private), both base64url."""
    key = ec.generate_private_key(ec.SECP256R1())
    return b64encode(_public_bytes(key)), b64encode(key.private_numbers().private_value.to_bytes(32, "big"))


def _hmac(key: bytes, data: bytes) -> bytes:
    return hmac.new(key, data, hashlib.sha256).digest()


def encrypt(plaintext: bytes, p256dh: str, auth: str, *, sender_private: str | None = None, salt: bytes | None = None) -> bytes:
    """The request body. `sender_private` and `salt` are fresh for every message; they are arguments only for the RFC test vector."""
    receiver_point = b64decode(p256dh)
    sender = _private_key(sender_private) if sender_private else ec.generate_private_key(ec.SECP256R1())
    sender_point = _public_bytes(sender)
    salt = salt or os.urandom(16)

    shared = sender.exchange(ec.ECDH(), _public_key(receiver_point))
    ikm = _hmac(_hmac(b64decode(auth), shared), b"WebPush: info\x00" + receiver_point + sender_point + b"\x01")
    prk = _hmac(salt, ikm)
    key = _hmac(prk, b"Content-Encoding: aes128gcm\x00\x01")[:16]
    nonce = _hmac(prk, b"Content-Encoding: nonce\x00\x01")[:12]
    record = AESGCM(key).encrypt(nonce, plaintext + b"\x02", None)  # 0x02 = last record
    return salt + _RECORD_SIZE.to_bytes(4, "big") + bytes([len(sender_point)]) + sender_point + record


def vapid_authorization(endpoint: str, *, public_key: str, private_key: str, subject: str, now: float | None = None) -> str:
    parts = urlsplit(endpoint)
    header = b64encode(json.dumps({"typ": "JWT", "alg": "ES256"}, separators=(",", ":")).encode())
    claims = {"aud": f"{parts.scheme}://{parts.netloc}", "exp": int(now or time.time()) + 12 * 3600, "sub": subject}
    body = b64encode(json.dumps(claims, separators=(",", ":")).encode())
    r, s = decode_dss_signature(_private_key(private_key).sign(f"{header}.{body}".encode("ascii"), ec.ECDSA(hashes.SHA256())))
    token = f"{header}.{body}.{b64encode(r.to_bytes(32, 'big') + s.to_bytes(32, 'big'))}"
    return f"vapid t={token}, k={public_key}"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):  # noqa: D401 — a redirect is an error, never followed
        return None


_opener = urllib.request.build_opener(_NoRedirect)


def send(endpoint: str, p256dh: str, auth: str, message: dict, *, public_key: str, private_key: str, subject: str,
         ttl: int, topic: str | None = None, urgency: str = "normal") -> int:
    """POSTs one message. Returns the push service's HTTP status, 0 when it could not be reached (or may not be contacted)."""
    if not endpoint_allowed(endpoint):
        return 0
    try:
        headers = {
            "Authorization": vapid_authorization(endpoint, public_key=public_key, private_key=private_key, subject=subject),
            "Content-Encoding": "aes128gcm",
            "Content-Type": "application/octet-stream",
            "TTL": str(ttl),
            "Urgency": urgency,
        }
        if topic:
            headers["Topic"] = topic
        body = encrypt(json.dumps(message, ensure_ascii=False).encode("utf-8"), p256dh, auth)
        request = urllib.request.Request(endpoint, data=body, headers=headers, method="POST")
        with _opener.open(request, timeout=TIMEOUT) as response:
            return response.status
    except urllib.error.HTTPError as error:
        log.warning("push service %s answered %s", urlsplit(endpoint).hostname, error.code)
        return error.code
    except Exception as error:  # noqa: BLE001 — network / key errors of one subscription must not stop the others
        log.warning("push to %s failed: %s", urlsplit(endpoint).hostname, type(error).__name__)
        return 0
