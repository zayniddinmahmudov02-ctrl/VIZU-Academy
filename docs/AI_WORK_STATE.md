# AI work state (handoff)

Updated 2026-12-06 (overlay 59). Overwrite at the end of each substantial task (<= 40 lines). Details live in the linked docs, not here.

## Current task

**Everything is DEPLOYED (overlays 52, 54-59).** Last: overlay 59 (2026-12-06, owner: "shashka deb nomlansin ... va oxirida deploy qil"): **Shashka**.
- VIZU Dame -> Shashka, Russian draughts 8x8 (3 rows = 12 pieces each, a1-h8), student texts Uzbek / German by language, board fits phones (width capped by free height).
- Game length 3 / 5 / 7 min (queue pairs equal lengths). Daily limit 30 min per player (setting `daily_limit_minutes`): new game refused with 403 `DAILY_LIMIT_REACHED`,
  UI says "go back to the main lessons" + link `/kurse`; a running game may be finished.
- Bot (`POST /games/checkers/bot`, levels 1-3, unrated, no history / Elo / Battle points). `/spiele/dame/*` redirects to `/spiele/shashka/*`; the 10x10 engine stays for old replays.
- 37 files (30 changed + 7 new) + 4 deleted, migration `f2a8c4d6e1b9` (additive + mode CHECK re-created) applied 03:21, backend restarted 03:21 (health 200, 0 tracebacks),
  frontend slot `.next-b` (`.next-a` kept for rollback). Backup `/var/backups/vizu/pre-shashka-20261206-031732` (restore check 200 tables, 0 differing).
  Docs: `docs/GAMES_CHECKERS.md` section 0, module-registry 26, api / database maps, `deploy-history.md`.
- Follow-up 2026-12-06 (owner: stop the words in Shashka): word-card layer removed from the match screen, frontend-only deploy, slot `.next-a` (`.next-b` for rollback), backup `pre-shashka-nowords-20261206-102953`; smoke 200 on both hosts, 0 tracebacks.
- AI Ustoz (2026-12-06): was 503 (production GEMINI_API_KEY invalid) -> replaced with the owner's key (old .env: /var/backups/vizu/pre-ai-failover-20261206-113845/env.backup) + provider failover. 13:33 owner: general AI chat -> scope limit + injection regex removed, refusal only for harmful requests, UI texts updated (backup pre-ai-general-20261206-133238); 13:53 Gemini broken-JSON fix: response schema + salvage parser (pre-ai-json-20261206-135226). 14:17 owner added the Groq key (GROQ_API_KEY in server .env, mode 600; model openai/gpt-oss-120b because llama-3.3-70b-versatile no longer exists on Groq; backup pre-groq-key-20261206-141651); backend restart waits for a quiet moment (log in that backup dir) - Groq is live only after it. Next keys one by one: Cerebras, OpenRouter, Mistral, GitHub Models, NVIDIA (model names unverified; list a provider's /models before relying on the default). 15:04 owner: header online counter = real + 50 (SITE_STATS_ONLINE_BASE), frontend .next-a live, backend restart still waits for a quiet moment (log in backup pre-online-base-20261206-150408; it also activates Groq). 15:59 owner: AI Ustoz saves all questions + resource balance - history bug fixed (frontend read a bare array, API returns {items}), paging, unanswered questions kept, 3000 msgs/student cap, AI gate (1 per student, 8 concurrent + 8 queued, 75 s), systemd MemoryHigh 1536M / MemoryMax 2560M (30-memory.conf), backup pre-ai-store-20261206-155940; DEPLOYED (frontend .next-b 16:00, backend restarted, memory limits live, 0 tracebacks).
- 2026-12-06 evening (owner): dashboard collapsible Top-15 learning-time panel (`GET /dashboard/learning-leaderboard`, `learning-leaderboard.tsx`), uz names Vorbereitung -> Tayyorlov, Xarid markazi -> Sotuv bo'limi, phone header "Menyu" next to the bars; backup `pre-lb-menu-20261206-174009`; DEPLOYED. Top 15 then switched to the Kontroll usage numbers (`activity/stats.py:usage_leaderboard`, `student_sessions`; backup `pre-lb-kontroll-20261206-182424`); backend restarted 18:07 and 18:45 on the owner's approval while exams / lessons were live (health 200, 0 tracebacks, read-only check: 15 rows, public fields only). 18:48: Sotuv bo'limi hides expired video accesses + finished / cancelled online courses (frontend only, slot `.next-a`, backup `pre-sotuv-expired-20261206-184813`).
- 2026-12-07: waiting grades re-run (`regrade_pending.py`): 21 of 28 graded; open: 12 NEEDS_ADMIN Modelltest sections (Super Admin scores them), 7 lesson Sprechen tasks with AI evaluation disabled (teacher). Backup `regrade-20261207-213318`.
- 2026-12-07 (owner: free AIs for ALL site AI jobs): `services/ai_failover.py` DEPLOYED (backend only, restarted 22:06, health 200, 0 tracebacks, backup `pre-ai-failover-all-20261206-220457`). Gemini failure -> free providers with a key (today only Groq) for lesson AI evaluation, Mock / Multilevel Schreiben + Sprechen grading (text), AI Ustoz; STT falls back to Groq Whisper. Next keys one by one: Cerebras (cloud.cerebras.ai), OpenRouter (openrouter.ai/keys), Mistral (console.mistral.ai), GitHub Models (GitHub token), NVIDIA (build.nvidia.com): list `/models`, live-test, set default model.
- 2026-12-07 00:51 (owner: AI Ustoz must know the project and the student): DEPLOYED (`ai_teacher/context.py`, backup `pre-ai-context-20261207-005006`, health 200). Free keys: Groq live; Mistral key is in the server .env but the account still answers HTTP 402 (owner must activate the free "Experiment" plan in console.mistral.ai, then re-test `ai_failover._post`); GitHub Models is retired (token removed); Cerebras is paid. Next candidate: NVIDIA (build.nvidia.com).
- Rollback: frontend `cp frontend/.deploy/active.env.prev frontend/.deploy/active.env && systemctl restart vizu-frontend`; code = `overlay-originals.tar` in the backup dir
  (new files can stay). The migration is never rolled back automatically (downgrade deletes bot matches).

## Waiting for the owner

1. **Push the local tree from GitHub Desktop** (git is not available to Claude): overlays 58 (dashboard tile) + 59 are not in origin yet; then `server-deploy.sh --check`.
2. Reward activation (medals, rules, backfill) from overlay 58 is still the owner's decision (production: 0 entitlements, medals inactive, rules disabled).
3. Open: known-issues #43 / #44 / #33 / #39 / #42; stale E2E specs `multilevel-premium` + `multilevel-open-tests`; `battle-dashboard` "profile photo rejected / replace /
   remove" fails locally (battle leaderboard player photo, not touched by overlay 59, not investigated); GitHub Actions auto-deploy secrets.
4. Optional: tune bot strength / the 30 min limit in Admin -> Spiele -> Einstellungen after real use; a real two-player game on production was NOT played (no test users).

## Last test results (2026-12-06)

Local: backend full run 1612 passed, 18 skipped, 3 failed (the known #33); frontend unit 151 / 151; tsc + eslint clean; E2E `checkers` 15 passed / 5 skipped (desktop + Pixel 7,
incl. Uzbek names, 3 / 5 / 7 length, bot, daily limit), `dashboard-layout`, `dashboard-nav`, `global-search` green. Server after install: drift check passed, 62 offline tests OK,
`import app.main` ok, migration preview = ALTER TABLE only (the mode CHECK is dropped and re-added). Production smoke: pages 200 on both hosts, `/spiele/dame` redirects, anonymous
games endpoints 401, new UI text in the build, `nano_bot` / `telegram-cours2026` active, no test users or games created on production.
