#!/usr/bin/env bash
# alembic upgrade (additive: shashka columns + mode constraint), then restart vizu-backend at the first moment nobody is writing
# an exam and no video lesson is live; max 90 minutes
set -u
export LC_ALL=C.UTF-8 PYTHONIOENCODING=utf-8
B=/var/backups/vizu/pre-shashka-20261206-031732
cd /opt/vizu/VIZU-Academy/backend
DEBUG=false .venv/bin/python -m alembic upgrade head > "$B/migration-apply.log" 2>&1; echo "alembic upgrade exit $?"; tail -3 "$B/migration-apply.log" | cut -c1-160
echo "alembic now: $(DEBUG=false .venv/bin/python -m alembic current 2>/dev/null | tail -1)"
busy() { DEBUG=false .venv/bin/python -c "
from sqlalchemy import text
from app.db.session import SessionLocal
db=SessionLocal()
live=db.execute(text(\"select count(*) from video_rooms where status='live' or (status='scheduled' and scheduled_at between now() - interval '30 minutes' and now() + interval '10 minutes')\")).scalar()
exam=db.execute(text('''select count(*) from mock_attempt_sections s where s.status='OPEN' and s.deadline_at > now() and greatest(s.started_at,
 coalesce((select max(a.updated_at) from mock_question_answers a where a.attempt_id=s.attempt_id), s.started_at),
 coalesce((select max(w.updated_at) from mock_writing_submissions w where w.attempt_id=s.attempt_id), s.started_at),
 coalesce((select max(r.updated_at) from mock_speaking_submissions r where r.attempt_id=s.attempt_id), s.started_at)) > now() - interval '4 minutes' ''')).scalar()
print(live + exam)" 2>/dev/null; }
for i in $(seq 1 180); do
  n=$(busy)
  if [ "$n" = 0 ]; then
    since="$(date '+%Y-%m-%d %H:%M:%S')"; echo "$since quiet: restarting"; echo "$since" > "$B/restart-since.txt"
    systemctl restart vizu-backend
    code=""; for j in $(seq 1 60); do code=$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8000/api/v1/health || true); [ "$code" = 200 ] && break; sleep 1; done
    echo "backend health $code"; [ "$code" = 200 ] || exit 1
    for u in games/home games/checkers/bot games/checkers/queue achievements/me; do echo "anon /$u -> $(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8000/api/v1/$u)"; done
    sleep 5; echo "log errors $(journalctl -u vizu-backend --since "$since" --no-pager | grep -Eci 'traceback' || true)"
    echo RESTART_DONE; exit 0
  fi
  [ $((i % 6)) = 1 ] && echo "$(date '+%T') busy ($n), waiting"
  sleep 30
done
echo "RESTART_NOT_DONE: still busy"; exit 1
