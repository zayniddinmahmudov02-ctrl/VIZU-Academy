"""Local-stack helper of phone-verification-mandatory.spec.ts. NEVER point it at production.

Reads the throwaway E2E database named by E2E_DB_URL (psycopg URL) and the backend's SECRET_KEY from E2E_SECRET_KEY (the local test value).
Commands (one JSON line on stdout):
  otp <email>              recover the pending SMS code of the account: the server stores only an HMAC, so the 6-digit space is searched
  clear-phone <email>      simulate an old account without a phone number (phone fields NULL, verification reset)
  unverify <email>         reset the verification of an account (phone kept)
  role <email> <ROLE>      set the role (TEACHER, STUDENT, ...)
  state <email>            phone_verified_at / method / masked flags, for assertions
  mark-verified <email> <phone>  an account verified before the test (the local Super Admin), so the admin panel can be used
  expire <email>           age the pending challenge past its expiry
The code is never printed anywhere but to the spec that asked for it."""

import hashlib
import hmac
import json
import os
import sys

import psycopg


def connect():
    return psycopg.connect(os.environ["E2E_DB_URL"], autocommit=True)


def user_id(cur, email):
    cur.execute("select id from users where lower(email) = lower(%s)", (email,))
    row = cur.fetchone()
    if not row:
        raise SystemExit(json.dumps({"error": "USER_NOT_FOUND"}))
    return row[0]


def otp(cur, email):
    uid = user_id(cur, email)
    cur.execute(
        "select id, phone, code_hash from phone_verification_challenges where user_id = %s and channel = 'sms' and status = 'pending' order by created_at desc limit 1",
        (uid,),
    )
    row = cur.fetchone()
    if not row:
        return {"error": "NO_PENDING_CHALLENGE"}
    cid, phone, stored = row
    key = os.environ["E2E_SECRET_KEY"].encode()
    for n in range(10**6):
        code = f"{n:06d}"
        digest = hmac.new(key, f"phone-verification:otp:{cid}:{phone}:{code}".encode(), hashlib.sha256).hexdigest()
        if hmac.compare_digest(digest, stored):
            return {"code": code}
    return {"error": "NOT_FOUND"}


def main():
    cmd, *args = sys.argv[1:]
    with connect() as conn, conn.cursor() as cur:
        if cmd == "otp":
            out = otp(cur, args[0])
        elif cmd == "clear-phone":
            cur.execute(
                "update users set phone_number = null, login_phone = null, phone_verified_number = null, phone_verified_at = null, phone_verification_method = null where lower(email) = lower(%s)",
                (args[0],),
            )
            out = {"ok": True}
        elif cmd == "unverify":
            cur.execute("update users set phone_verified_number = null, phone_verified_at = null, phone_verification_method = null where lower(email) = lower(%s)", (args[0],))
            out = {"ok": True}
        elif cmd == "mark-verified":  # an account that was verified before this test (e.g. the local Super Admin); args: email phone
            cur.execute(
                "update users set phone_number = %s, phone_verified_number = %s, phone_verified_at = now(), phone_verification_method = 'sms' where lower(email) = lower(%s)",
                (args[1], args[1], args[0]),
            )
            out = {"ok": True}
        elif cmd == "reset-limits":  # the browser always comes from one local IP: start every run with empty counters
            cur.execute("delete from auth_rate_limit_events")
            out = {"ok": True}
        elif cmd == "expire":  # age the pending challenge past its expiry (the clock cannot be moved from the browser)
            cur.execute("update phone_verification_challenges set expires_at = now() - interval '1 minute' where status = 'pending' and user_id = %s", (user_id(cur, args[0]),))
            out = {"ok": True}
        elif cmd == "role":
            cur.execute("update users set role = %s where lower(email) = lower(%s)", (args[1], args[0]))
            out = {"ok": True}
        elif cmd == "state":
            cur.execute(
                "select phone_verified_at is not null, phone_verification_method, phone_number is not null, phone_verified_number is not null from users where lower(email) = lower(%s)",
                (args[0],),
            )
            row = cur.fetchone()
            out = {"verified": row[0], "method": row[1], "has_phone": row[2], "has_verified_number": row[3]} if row else {"error": "USER_NOT_FOUND"}
        else:
            raise SystemExit(json.dumps({"error": "UNKNOWN_COMMAND"}))
    print(json.dumps(out))


if __name__ == "__main__":
    main()
