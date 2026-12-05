# Cache audit and cleanup (2026-12-06)

Local machine only. Production caches (frontend slots `.next-a` / `.next-b`, server `__pycache__`, Cloudflare) were **not** touched.
Method: sizes first (read-only), then deletion of confirmed disposable items by explicit path or by file age; no wildcards on
source, no `rm -rf` of unknown directories.

## Classification (before)

| Location | Size | Purpose | Decision |
| --- | --- | --- | --- |
| `frontend/.next-e2e` (local production build, ~0.14 GB) | ~130 MB | Output of the verification build | **Deleted** (rebuilt on demand, 41 s warm) |
| 253 × `__pycache__` in `backend/app`, `tests`, `alembic` | 11.9 MB | Python bytecode | **Deleted** (recreated on import) |
| `backend/.pytest_cache`, `e2e/test-results` | ~1 MB | Test run leftovers | **Deleted** |
| `frontend/node_modules/.cache`, `.turbo`, `.mypy_cache`, `.ruff_cache`, `*.tsbuildinfo`, `.eslintcache` | 0 | Not present | — |
| `mobile/android/.gradle` | 10.4 MB | Android build cache | **Kept** (speeds up the next APK build) |
| `D:\vz_tmp\windows-tmp` | 681 MB, 614 MB older than 14 days | `TEMP` | **Deleted files older than 14 days** (2 335 files) |
| `D:\vz_tmp\windows-temp` | 288 MB, 13 MB older than 14 days | `TEMP` | **Deleted files older than 14 days** (2 898 files) |
| `D:\vz_tmp\pw-results*`, `pw-gcr*` | 16 MB | Old Playwright outputs | **Deleted** |
| `D:\vz_tmp\npm-cache` | 5.9 GB | npm download cache | **`npm cache clean --force`** → 417 MB left (the next `npm ci` downloads again) |
| `D:\vz_tmp\pip-cache` | 544 MB | pip download cache | Kept (optional; wheels for the scratch venv) |
| `D:\vz_tmp\a1*_srv`, `a2_srv`, `a2`, `b1`, `book` | ~1.2 GB | Server snapshots / book sources of earlier work | **Kept** (not caches; the owner decides) |
| `D:\vz_tmp\whisper_models`, `whisper_venv`, `venv`, `pgtest2`, `ffbin`, `livekit`, `playwright-cache` | ~7 GB | Tools, models, the local test database | **Kept** (needed) |
| `D:\vz_tmp\claude-tmp` | 1.05 GB | Current session / transcripts of the assistant | **Kept** (no files older than 14 days beyond 1 MB; not the project's cache) |
| `backend/uploads` | test files (gitignored) | Created by the test suite | Kept (as agreed earlier) |

## Result

- Repository: 255 directories removed, **137.7 MB** freed.
- `D:\vz_tmp`: **642 MB** by age / name + npm cache 5.9 GB → 0.4 GB (≈ 5.5 GB).
- Nothing outside the listed paths was deleted. Not touched: source, `.env`, database files / WAL, uploads, user media, backups, signing keys (`mobile/keys`, `D:\vz_keys`), Claude Code / OmniRoute configuration, docs.

## Production recommendations (not executed)

- Frontend: the deploy script keeps two slots (`.next-a`, `.next-b`); the inactive one is the rollback target and is rebuilt on the next deploy. Do not delete either by hand.
- Check `df -h /` and `/var/backups/vizu` before the next deploy; old `pre-*` backup directories (each holds a full dump) are the only large growing item; remove old ones only after the owner confirms.
- `journalctl --vacuum-time=30d` is safe if the journal grows; not needed now (not measured here).
- Cloudflare serves HTML with `s-maxage=31536000` for static prerendered pages: purge the cache after a frontend deploy (the deploy script already switches the slot; verify the new build id is served).
