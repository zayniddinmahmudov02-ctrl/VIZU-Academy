# Deployment map

Updated 2026-11-29 · verified on the server 2026-11-29. Procedure: skill `vizu-deploy`. No secrets here.

| | |
|---|---|
| Server | `217.76.62.208`, checkout `/opt/vizu/VIZU-Academy` (git, branch `main`, LF) |
| Checkout state | HEAD `673f87f9` = GitHub `main`, no tracked changes (2026-11-30, deploy 39; 2 old stray files at the repo root left alone). The overlay era (1–37) ended: deploy through the push path (`scripts/deploy/server-deploy.sh --check` first). Backup of deploy 39: `/var/backups/vizu/pre-deploy-673f87f9-20261129-195649` |
| Auto-deploy (2026-11-28) | push to `main` → `.github/workflows/deploy-production.yml` (tests) → SSH key restricted by `command="/usr/local/bin/vizu-deploy-gate"` (only `check <sha>` or `deploy <sha>` of a commit on origin/main) → `scripts/deploy/server-deploy.sh` from that commit (3-way file check, backup + restore check, additive migrations only, A/B frontend, smoke). Private key `D:\vz_keys\github_actions_deploy\` (local, never in the repo); secrets `PROD_SSH_KEY`, `PROD_SSH_HOST`, `PROD_SSH_KNOWN_HOSTS` set by the owner. Runbook `docs/github-auto-deploy.md`. Server git access: read-only deploy key `/root/.ssh/github_deploy_key` (fetch works) |
| Access | SSH `root`, key `~/.ssh/claude_vizu_new` |
| Services | `vizu-backend` (uvicorn, `127.0.0.1:8000`, health `/api/v1/health`), `vizu-frontend` (Next.js `:3000`) |
| Do not touch | `nano_bot.service`, `telegram-cours2026.service` and their code/DBs |
| LiveKit (group video lessons) | `livekit.service` (user `livekit`, `/usr/local/bin/livekit-server` v1.13.11, config `/etc/livekit/livekit.yaml` 640 with the keys — never print), signaling `127.0.0.1:7880` behind nginx `location /livekit/` (= `wss://vizu-deutsch.com/livekit`, no access log), ICE TCP 7881, ICE UDP 7882, TURN UDP 3478 (relay 30000–40000). No TURN/TLS (needs a DNS-only host + cert, BLOCKED). Runbook + rollback: `docs/group-video-lessons.md` |
| Backend env | `backend/.env` (never print), venv `backend/.venv` (Python 3.12) |
| systemd memory budget | `vizu-backend` drop-in `/etc/systemd/system/vizu-backend.service.d/30-memory.conf` (2026-12-06): `MemoryHigh=1536M` (soft), `MemoryMax=2560M` (hard); server = 3.9 GB RAM + 4 GB swap shared with frontend (~200 MB), PostgreSQL, LiveKit, 2 bots; backend normally ~260 MB. Applied by `daemon-reload` (no restart). Revert: delete the file + `daemon-reload` |
| systemd PATH | `vizu-backend` has a drop-in `/etc/systemd/system/vizu-backend.service.d/10-path.conf` (2026-11-15) that adds `/usr/bin` to `PATH` (FFmpeg / ffprobe live there; the unit used to have the venv only = cause of "Audioverarbeitung nicht verfügbar"). Revert: delete the file + `systemctl daemon-reload` + restart. The code also searches the system folders itself (`audio_files.service.find_tool`) |
| Frontend slots | `frontend/.next-a` / `.next-b`; active in `frontend/.deploy/active.env` (`NEXT_DIST_DIR`, `NEXT_DEPLOYMENT_ID`), previous in `active.env.prev` |
| Frontend deploy | `cd frontend && bash scripts/deploy-frontend.sh` (build inactive slot → switch → restart → health) — `docs/deploy-frontend.md` |
| Private storage | `backend/app/protected_storage/lesson-listening` (Hören audio, 50 files on 2026-10-30); `…/app-releases/<random>.apk` (Android releases: 1.0.0, 1.0.1 since 2026-11-24). Uploaded release files waiting for the script: `/root/vizu-apk/` (700) |
| Cloudflare and `.apk` | Cloudflare edge-stores `…/latest.apk` but revalidates it every time (origin sends `no-cache`), and it rewrites the browser header to `max-age=14400` (4 h). That is why `download_url` carries `?v=<versionCode>`. Setting Browser Cache TTL to "Respect existing headers" would remove the rewrite (owner, Cloudflare dashboard) |
| Backups | `/var/backups/vizu/<name>-<stamp>/` (700): `db.dump`, `db.toc`, `lesson-listening.tar`, `lesson-listening.sha256`, CSV metadata, `SHA256SUMS`, script reports. Latest verified: `/var/backups/vizu/pre-banner-responsive-20261129-165843` (overlay 37); before: `/var/backups/vizu/pre-dashboard-buttons-20261129-024326` (overlay 36); before: `/var/backups/vizu/pre-enroll-window-20261129-022157` (overlay 35); before: `/var/backups/vizu/pre-online-courses-20261129-012856` (overlay 34); before: `/var/backups/vizu/pre-ml-scoring-20261128-150314` (overlay 31; snapshot-aware 180-table restore check: counts before the dump ≤ restored ≤ now, because live Battle / exam writes made exact counts fail), full list in `current-state.md`; earlier: `/var/backups/vizu/pre-brand-logo-20261124-051816` (172-table restore check, 0 differing, SHA256SUMS OK; overlay 24 / 24b originals incl. deleted files, frontend deploy log, `app-releases-before-14d86c2ac48a.json`); before: `pre-android-app-20261123-235957` (overlay 23 / 23b originals, `app-releases-before-16fb3e19b202.json`), `pre-team-kontroll-20261123-183235` (overlay 22 originals, migration preview, library categories plan / row copy), `pre-lesen-regrade-20261123-051421` (JSON row copy of the regraded Lesen attempts), `pre-lesen-keys-20261123-040549`, `pre-student-stats-20261121-154113` |
| DB | PostgreSQL 16, 180 tables; production Alembic `e1a7c4b9f2d6` (2026-11-29; history in `deploy-history.md`) |
| Background workers (backend process) | special-lesson scheduler + course-expiry reminders (`teacher_market/scheduler.py`, advisory lock 7302411), Multilevel AI grading (`mock_exam/multilevel_ai.py`, lock 7302412, setting `MULTILEVEL_AI_ENABLED`); both hold their lock on a connection of their own |
| Book audio for scripts | `/root/a2-book-audio/` (A2 7. Unterricht Text 2) |
| Logs | `journalctl -u vizu-backend` / `-u vizu-frontend` / `-u livekit`; known line `SUPER_ADMIN_VERIFICATION_PASSWORD is not set` |
| Runbooks | `docs/lms-deploy-runbook.md`, `docs/deploy-frontend.md`, reports `docs/a2-production-deployment.md`, `docs/audit/production-deploy-2026-10-29.md` |

Not installed on the server: `httpx`/`httpx2` (no TestClient), `openpyxl`.

## Host facts (2026-11-21)

- Ubuntu 24.04.4 LTS, 2 vCPU, 3.8 GiB RAM, ~212 GiB free. UFW inactive, `iptables` INPUT ACCEPT (no host firewall); from outside TCP 7881 and
  UDP 3478 answer, TCP 7880 does not (loopback only). `vizu-deutsch.com` is Cloudflare-proxied (WebSockets pass); media goes to the origin IP.
- TLS certificate (Let's Encrypt, apex + `www`) expires 2027-02-18. No `meet.` / `turn.` DNS records exist (not needed for signaling).
- Backend venv got `livekit-api==2.0.1` (+ aiohttp, protobuf, PyJWT, livekit-protocol …; `pip check` clean); `pip-freeze-before.txt` is in the backup.
