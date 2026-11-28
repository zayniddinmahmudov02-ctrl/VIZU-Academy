#!/usr/bin/env bash
# VIZU-DEUTSCH production deploy of one commit of origin/main (GitHub push → .github/workflows/deploy-production.yml → SSH forced command
# /usr/local/bin/vizu-deploy-gate → this script, taken from the commit itself). Also runnable by hand as root on the server:
#
#   server-deploy.sh --check  <sha>   read-only: what would change, and would anything local be overwritten?
#   server-deploy.sh --deploy <sha>   backup → files → pip → migration (preview, additive only) → backend → frontend (A/B slots) → smoke
#
# Safety (owner, 2026-11-28: never reset production blindly, never lose local changes, keep the A/B frontend, no automatic DB downgrade):
# * Every path that differs between HEAD, the working tree and the target is classified: already at the target (fine), still the HEAD version
#   (updated), or anything else = a local change nobody committed → STOP before touching anything (exit 3). Untracked files that are not in
#   the target (logs, uploads, stray files) are never touched.
# * Backup first: pg_dump + restore check into a scratch DB (snapshot-aware counts), Hören / mock-exam source storage tars, SHA256SUMS, a tar
#   of every file that will be replaced. No backup → no deploy.
# * Migrations: exactly one head; the SQL preview must not contain DROP TABLE / COLUMN / INDEX / CONSTRAINT, DELETE or TRUNCATE, else the
#   files are put back and the deploy stops. Never a downgrade.
# * Frontend only through frontend/scripts/deploy-frontend.sh (it keeps the live slot until the new one is healthy).
# * The Telegram bots (nano_bot, telegram-cours2026) are never touched; they are only checked to be still active.
# Secrets are never printed: DB settings are read into env vars inside the script.
set -euo pipefail

REPO="${REPO:-/opt/vizu/VIZU-Academy}"
BACKUP_ROOT="${BACKUP_ROOT:-/var/backups/vizu}"
LOCK="/var/lock/vizu-deploy.lock"
BOT_SERVICES=(nano_bot telegram-cours2026)

mode="${1:-}"; target="${2:-}"
case "$mode" in --check|--deploy) ;; *) echo "usage: $0 --check|--deploy <commit sha>" >&2; exit 2 ;; esac
[[ "$target" =~ ^[0-9a-f]{40}$ ]] || { echo "ERROR: full 40-character commit sha required" >&2; exit 2; }

exec 9>"$LOCK"
flock -n 9 || { echo "ERROR: another deploy is running" >&2; exit 4; }
cd "$REPO"
git cat-file -e "$target^{commit}" 2>/dev/null || { echo "ERROR: commit $target not fetched" >&2; exit 2; }
prev="$(git rev-parse HEAD)"
echo "repo HEAD ${prev:0:8} → target ${target:0:8} ($mode)"

blob() { git rev-parse -q --verify "$1:$2" 2>/dev/null || echo "-"; }
work() { if [ -f "$2" ] || [ -L "$2" ]; then git hash-object -- "$2"; else echo "-"; fi; }

# ---------------------------------------------------------------- classify
paths_file="$(mktemp)"
{
  git diff --name-only "$prev" "$target"                 # what the deploy changes
  git diff --name-only "$prev"                           # local edits / deletions of tracked files
  comm -12 <(git ls-files --others --exclude-standard | sort) <(git ls-tree -r --name-only "$target" | sort)  # untracked here, tracked there
} | sort -u > "$paths_file"

same=0; update=0; conflict=0
update_list="$(mktemp)"; conflict_list="$(mktemp)"
while IFS= read -r p; do
  [ -n "$p" ] || continue
  c="$(work x "$p")"; h="$(blob "$prev" "$p")"; t="$(blob "$target" "$p")"
  if [ "$c" = "$t" ]; then same=$((same + 1))
  elif [ "$c" = "$h" ]; then update=$((update + 1)); echo "$p" >> "$update_list"
  else conflict=$((conflict + 1)); printf '%s\t(here %s, HEAD %s, target %s)\n' "$p" "${c:0:8}" "${h:0:8}" "${t:0:8}" >> "$conflict_list"
  fi
done < "$paths_file"
echo "paths: $(wc -l < "$paths_file") · already at target: $same · to update: $update · local changes that differ from the target: $conflict"
if [ "$conflict" -gt 0 ]; then
  echo "STOP: these files were changed on the server and the target commit has something else — nothing was touched:" >&2
  head -50 "$conflict_list" >&2
  exit 3
fi
changed_backend=0; changed_frontend=0; changed_reqs=0; changed_lock=0; changed_migrations=0
grep -q '^backend/' "$update_list" "$paths_file" 2>/dev/null && changed_backend=1 || true
grep -q '^frontend/' "$update_list" 2>/dev/null && changed_frontend=1 || true
git diff --name-only "$prev" "$target" | grep -q '^frontend/' && changed_frontend=1 || true
git diff --name-only "$prev" "$target" | grep -q '^backend/' && changed_backend=1 || true
git diff --name-only "$prev" "$target" | grep -q '^backend/requirements.txt$' && changed_reqs=1 || true
git diff --name-only "$prev" "$target" | grep -q '^frontend/package-lock.json$' && changed_lock=1 || true
git diff --name-only "$prev" "$target" | grep -q '^backend/alembic/versions/' && changed_migrations=1 || true
echo "backend: $changed_backend (requirements $changed_reqs, migrations $changed_migrations) · frontend: $changed_frontend (package-lock $changed_lock)"
if [ "$mode" = "--check" ]; then
  echo "would update:"; sed 's/^/  /' "$update_list" | head -100
  echo "CHECK_OK (read-only, nothing changed)"
  exit 0
fi

# ---------------------------------------------------------------- backup
out="$BACKUP_ROOT/pre-deploy-${target:0:8}-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$out"; chmod 700 "$out"; umask 077
echo "backup: $out"
cd "$REPO/backend"
mapfile -t DB < <(.venv/bin/python -c '
from app.core.config import settings as s
print(s.DATABASE_HOST); print(s.DATABASE_PORT); print(s.DATABASE_NAME); print(s.DATABASE_USER); print(s.DATABASE_PASSWORD)' 2>/dev/null | tr -d '\r')
export PGHOST="${DB[0]}" PGPORT="${DB[1]}" PGDATABASE="${DB[2]}" PGUSER="${DB[3]}" PGPASSWORD="${DB[4]}"
q() { psql -XAtq "$@"; }
declare -A BEFORE
for t in $(q -c "select tablename from pg_tables where schemaname='public' order by 1"); do BEFORE[$t]=$(q -c "select count(*) from \"$t\""); done
pg_dump -Fc --no-owner --file "$out/db.dump"
scratch="vizu_restore_check_$$"
cp "$out/db.dump" "/tmp/$scratch.dump"; chmod 644 "/tmp/$scratch.dump"
pq() { sudo -u postgres psql -XAtq -p "$PGPORT" "$@"; }
pq -c "create database \"$scratch\""
sudo -u postgres pg_restore -p "$PGPORT" --no-owner --exit-on-error -d "$scratch" "/tmp/$scratch.dump"
rm -f "/tmp/$scratch.dump"
diffs=0; tables=0
for t in $(q -c "select tablename from pg_tables where schemaname='public' order by 1"); do
  tables=$((tables + 1)); a=$(q -c "select count(*) from \"$t\""); b=$(pq -d "$scratch" -c "select count(*) from \"$t\"" 2>/dev/null || echo MISSING)
  if [ "$a" != "$b" ] && ! { [[ "$b" =~ ^[0-9]+$ ]] && [ -n "${BEFORE[$t]:-}" ] && [ "${BEFORE[$t]}" -le "$b" ] && [ "$b" -le "$a" ]; }; then
    echo "count differs: $t before=${BEFORE[$t]:-?} live=$a restored=$b"; diffs=$((diffs + 1))
  fi
done
pq -c "drop database \"$scratch\""
echo "restore check: $tables tables, $diffs differing" | tee "$out/restore-check.txt"
[ "$diffs" = 0 ] || { echo "STOP: restore check failed — nothing deployed" >&2; exit 5; }
for S in app/protected_storage/lesson-listening app/protected_storage/mock-exam-sources; do
  [ -d "$S" ] && tar -cf "$out/$(basename "$S").tar" -C app/protected_storage "$(basename "$S")"
done
cd "$REPO"
[ -s "$update_list" ] && tar -cf "$out/originals.tar" -T <(while read -r p; do [ -e "$p" ] && echo "$p"; done < "$update_list") 2>/dev/null || true
cp "$update_list" "$out/updated-paths.txt"
echo "$prev" > "$out/previous-head.txt"
(cd "$out" && sha256sum db.dump $(ls *.tar 2>/dev/null) > SHA256SUMS && sha256sum -c --quiet SHA256SUMS && echo "SHA256SUMS ok")

# ---------------------------------------------------------------- files
restore_files() {
  echo "putting the previous files back" >&2
  git reset -q --mixed "$prev"
  while read -r p; do
    if [ "$(blob "$prev" "$p")" = "-" ]; then rm -f -- "$p"; else git checkout -q "$prev" -- "$p"; fi
  done < "$update_list"
}
owner="$(stat -c %U:%G backend/app/main.py)"
git reset -q --mixed "$target"
while read -r p; do
  if [ "$(blob "$target" "$p")" = "-" ]; then rm -f -- "$p"; else git checkout -q "$target" -- "$p"; chown "$owner" "$p" 2>/dev/null || true; fi
done < "$update_list"
echo "files: HEAD now $(git rev-parse --short HEAD), $update updated, $same already there"

# ---------------------------------------------------------------- backend
cd "$REPO/backend"
if [ "$changed_reqs" = 1 ]; then .venv/bin/pip install -q -r requirements.txt; echo "pip: requirements installed"; fi
heads="$(.venv/bin/python -m alembic heads 2>/dev/null | grep -c head || true)"
cur="$(.venv/bin/python -m alembic current 2>/dev/null | tail -1 | awk '{print $1}')"
head="$(.venv/bin/python -m alembic heads 2>/dev/null | tail -1 | awk '{print $1}')"
if [ "$heads" != 1 ]; then echo "STOP: $heads Alembic heads" >&2; cd "$REPO"; restore_files; exit 6; fi
if [ "$cur" != "$head" ]; then
  .venv/bin/python -m alembic upgrade "$cur:$head" --sql 2>/dev/null > "$out/migration-preview.sql"
  if grep -Eiq '\b(DROP (TABLE|COLUMN|INDEX|CONSTRAINT|SCHEMA)|DELETE FROM|TRUNCATE)\b' "$out/migration-preview.sql"; then
    echo "STOP: destructive SQL in the migration preview ($out/migration-preview.sql) — needs a manual, reviewed deploy" >&2
    cd "$REPO"; restore_files; exit 6
  fi
  .venv/bin/python -m alembic upgrade head 2>&1 | tail -3 | tee "$out/migration-apply.log"
  echo "alembic: $cur → $(.venv/bin/python -m alembic current 2>/dev/null | tail -1 | awk '{print $1}')"
else
  echo "alembic: $cur (no migration)"
fi
.venv/bin/python -c "import app.main" >/dev/null 2>&1 || { echo "STOP: backend does not import — previous files back, migration (if any) stays" >&2; cd "$REPO"; restore_files; exit 7; }
since="$(date '+%Y-%m-%d %H:%M:%S')"
if [ "$changed_backend" = 1 ] || [ "$cur" != "$head" ]; then
  systemctl restart vizu-backend
  code=""; for i in $(seq 1 60); do code=$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8000/api/v1/health || true); [ "$code" = 200 ] && break; sleep 1; done
  echo "backend health $code"
  [ "$code" = 200 ] || { echo "STOP: backend unhealthy. Code rollback: git reset --mixed $prev && git checkout $prev -- \$(cat $out/updated-paths.txt) && systemctl restart vizu-backend (DB: never downgraded automatically)" >&2; exit 8; }
fi

# ---------------------------------------------------------------- frontend
cd "$REPO"
if [ "$changed_frontend" = 1 ]; then
  owner_user="$(stat -c %U frontend/package.json)"
  args=(); [ "$changed_lock" = 1 ] && args+=(--install)
  if [ "$owner_user" = root ]; then bash frontend/scripts/deploy-frontend.sh "${args[@]}" > "$out/frontend-deploy.log" 2>&1
  else sudo -u "$owner_user" bash frontend/scripts/deploy-frontend.sh "${args[@]}" > "$out/frontend-deploy.log" 2>&1; fi \
    || { tail -20 "$out/frontend-deploy.log" >&2; echo "STOP: frontend deploy failed — the previous slot keeps serving" >&2; exit 9; }
  tail -1 "$out/frontend-deploy.log"
fi

# ---------------------------------------------------------------- smoke
fail=0
for u in /api/v1/health; do c=$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:8000$u"); echo "$u $c"; [ "$c" = 200 ] || fail=1; done
for u in /api/v1/notifications /api/v1/lms/levels /api/v1/admin/vizu-pay/orders; do c=$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:8000$u"); echo "$u $c (anonymous)"; [ "$c" = 401 ] || fail=1; done
for u in / /login /dashboard /kurse; do c=$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:3000$u"); echo "$u $c"; [ "$c" = 200 ] || fail=1; done
for s in vizu-backend vizu-frontend nginx postgresql "${BOT_SERVICES[@]}"; do st=$(systemctl is-active "$s" || true); echo "service $s $st"; [ "$st" = active ] || fail=1; done
errors=$(journalctl -u vizu-backend --since "$since" --no-pager 2>/dev/null | grep -Eci 'traceback|error' || true)
echo "backend log errors since restart: $errors"
{ echo "target $target"; echo "previous $prev"; echo "smoke_fail $fail"; echo "log_errors $errors"; } > "$out/deploy-result.txt"
[ "$fail" = 0 ] || { echo "SMOKE FAILED — see $out" >&2; exit 10; }
echo "DEPLOY_OK ${target:0:8} (backup $out)"
