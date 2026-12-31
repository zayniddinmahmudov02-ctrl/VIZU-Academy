# VIZU Spiele / O‘yinlar and Shashka (online checkers; first edition: VIZU Dame)

Status 2026-12-06: **implemented, tested locally and DEPLOYED to production as overlay 57** (owner: "deploy it full"; not pushed to GitHub yet). Migration
`d7a3c5e9b1f2` (Alembic head, one head) applied; no match has been played on production by Claude (no test users). Master task: Battle 500-point levels, games hub, professional online checkers.

## 0. Shashka (overlay 59, 2026-12-06, migration `f2a8c4d6e1b9`) — supersedes the VIZU Dame ruleset of section 3

Owner request: rename to **Shashka**, student names in Uzbek (language-aware: `uz` / `de` via namespace `games`), phone-fit board, 3 rows of pieces, game
length 3 / 5 / 7 min, 30 min per day per participant, bot with a selectable level, deploy.

- **Rules = Russian draughts 8×8** (`rules.py`): 32 dark squares, 12 pieces per side (3 rows), bottom-left `a1` is dark, notation `a1`–`h8`. Men move forward, capture
  forwards and backwards; kings are flying; capture is mandatory but there is **no majority rule** (any capture sequence); a man reaching the last row mid-capture becomes a king and
  keeps capturing as a king; a king must pick a landing square that allows the next capture. Draws: threefold repetition, kings-only 30 plies, agreement.
  The 10×10 engine stays for old games / replays (board length 50 selects it); `/home` returns the active `rules`.
- **Game length:** `time_minutes` 3 / 5 / 7 (Pydantic `Literal` + `_minutes`), no increment. The queue pairs only players with the same length (`checkers_queue.minutes`); rooms carry their length.
- **Daily limit:** setting `daily_limit_minutes` (30). Usage per user = own `spent_ms` of today's matches (UTC+5 day) + the last turn of a finished game + the running turn. At the limit a new
  game (queue / room / join / bot) is refused with 403 `DAILY_LIMIT_REACHED`; a running game can be finished. The match view and `/home` carry `daily` `{used_s, limit_s, remaining_s, limit_minutes, reached}`;
  the UI then says "endi asosiy darslarga qayting, nemis tili o'rganing" with a link to `/kurse`.
- **Bot:** `POST /games/checkers/bot {level 1-3, minutes}` → match `mode='bot'`, human = white, `black_id` NULL, unrated, no Elo, no Battle points, not in history / replay / reports.
  `bot.py`: alpha-beta, level 1 = shallow + 50 % random move, level 2 = depth 3 with tolerance, level 3 = depth ≤ 8, time-boxed. Its clock never runs; no draw offers.
- **Bot pause (2026-12-31, owner: 5–10 s by level):** `config.BOT_THINK_S` = 5–6 / 6.5–7.5 / 8–8.5 s for level 1 / 2 / 3 (on screen about 5–10 s with polling). No request
  waits: `move()` stores only the student's move; the first poll after the pause plays the bot's move (`matches._bot_move`, inside `state()`). The daily limit does not count the pause.
- **UI:** `/spiele/shashka` (+ `match/{id}`, `rangliste`, `verlauf/{id}`; `/spiele/dame/*` redirect in `next.config.ts`), board width capped by free height so it fits a phone without sideways scrolling.
- **Database:** `checkers_matches.time_minutes`, `bot_level` (+ `ck_checkers_matches_bot_level`), `checkers_queue.minutes` (default 5); `ck_checkers_matches_mode` now `rated|friendly|bot`. Downgrade deletes bot matches first (`test_shashka_migration`).
- **Word cards (off 2026-12-06, on again 2026-12-31, owner):** shown after every 3rd ply only (`CARD_EVERY` in `lib/board.ts`, both sides counted); the server still stores one card per move.
- **No move history on the match screen (2026-12-31, owner):** the move list stays only in the replay (`verlauf`) and the admin match view.
- **Tests:** `test_checkers_rules` (Shashka engine), `test_checkers` (bot, lengths, daily limit), `test_shashka_migration`; unit `checkers-board.test.mjs`; E2E `checkers.spec.ts` (+ describe "Shashka — Uzbek names, game length, bot, daily limit").
## 1. What exists

| Part | Where |
|---|---|
| Games hub `/spiele` (sidebar "Spiele" / "O‘yinlar", replaces the Battle sidebar entry) | `frontend/src/app/(games)/spiele`, `features/games/components/games-hub.tsx` |
| VIZU Battle (moved into the hub, unchanged URL `/battle`) | `features/battle/*`, `backend/app/services/battle/*` |
| VIZU Dame lobby / match / leaderboard / replay | `/spiele/dame`, `/spiele/dame/match/{id}`, `/spiele/dame/rangliste`, `/spiele/dame/verlauf/{id}` |
| Dame API | `backend/app/api/games/router.py` (`/games/checkers`, `/admin/games/checkers`) |
| Dame services | `backend/app/services/games/checkers/` (`rules`, `matches`, `stats`, `admin`, `vocab`, `config`, `settings_store`) |
| Dame admin | `/admin/games/checkers` (Übersicht, Partien, Spieler, Auffälligkeiten, Meldungen, Wort-Karten, Einstellungen) |
| Profile block (Settings page) | `features/games/checkers/components/profile-card.tsx` |

Not in the hub: a **Word Game** (does not exist in the product — nothing was invented; a game card appears only for real games) and any
other game. Battle and Dame are the two real games.

## 2. Battle: 500-point levels, scoring, leaderboards

- Level = cumulative Battle Points: A1 0–499 (Anfänger), A2 500–999 (Grundstufe), B1 1000–1499 (Mittelstufe), B2 1500–1999
  (Obere Mittelstufe), C1 2000–2499 (Fortgeschritten); **2500+ = all five levels completed** (stage `C1+`, label "Abgeschlossen").
- **No data conversion.** Stored points are unchanged; only the mapping points → stage changed (`services/battle/config.py:LEVEL_STEP = 500`).
  Every stage keeps three ranks (offsets 0 / 167 / 334 inside the level) so avatar unlocks, achievements and arena themes keep their rank index.
  A player's displayed level can change because the mapping changed; the points, the history and the ledger are not touched, nothing is lost.
- Points: +1 per correct answer, +3 for the winner (unchanged), plus server-side bonuses: streak (+2, run of 5), perfect round (+2), first win of the
  day (+5). Every grant is a `battle_points_ledger` row unique per (user, match, reason) = audit history + idempotent.
- Anti-farming (UTC day): 150 points total, 40 from bot matches, 5 rewarded ranked matches against the same opponent. The match still counts as a
  win / loss, only the points stop (`capped` is shown to the player).
- Leaderboards: Top 100 all-time, weekly, monthly (period = points from the ledger), per level, personal rank, wins / matches. Public fields only.
- UI: level panel on the Battle home (current level, total points, in-level progress, points needed, progress bar, next-level preview), result
  screen with the bonus lines, level-up overlay with the new level name.

## 3. VIZU Dame — first-edition ruleset (International draughts, FMJD, 10×10; replaced by Shashka, see section 0)

Implemented in `rules.py` (pure engine, 24 unit tests):

- 50 dark squares numbered 1–50 (FMJD notation); White starts on 31–50 and moves up; bottom-left square is dark.
- Men move one square diagonally forward and **capture forwards and backwards**. Kings (Damen) are **flying**: they move and capture along the whole diagonal.
- **Capturing is mandatory** and the **majority rule** applies (the sequence with the most captured pieces must be played). A piece is captured at
  most once; captured pieces stay on the board until the move ends (they still block). A man that only passes the back row while capturing is **not**
  promoted — promotion happens when the move ends on the back row.
- A player with no legal move (no pieces or all blocked) loses.
- Draws: **threefold repetition** (same position, same side to move), **25 moves by each side (50 plies) with only king moves and no capture**, and
  **agreement** (offer after 6 plies, accepted / declined by the opponent; a move withdraws the standing offer).
- Clock: 10 min + 5 s per move (admin-configurable). Time out = loss. A player who stops polling for 60 s (`reconnect_seconds`) forfeits.
- Not implemented on purpose: practice against a computer (there is no engine — documented, not simulated), spectators, chat, takebacks.

The ruleset above is the one documented and tested; the engine follows the standard FMJD rules for the points listed (the rules text of a
national federation may add details such as tournament time controls, which are outside the game logic).

## 4. Architecture decisions

- **Polling, not WebSocket (documented limitation).** Production runs one uvicorn worker, has no WebSocket library and nginx has no upgrade headers for
  `/api`. Battle already works this way (0.7 s polling). Dame polls every 0.8 s during a game (3 s in a hidden tab, 1.5 s while waiting), the server
  clock is authoritative and PostgreSQL holds the state, so any worker count / restart / page refresh reads the same match. A WebSocket layer would
  need nginx + deployment work that was out of scope for a local-only task; it can replace the polling hook (`use-checkers-match.ts`) later without
  changing the rules or the API contract of moves.
- **Server authoritative.** A move request is `{ply, path}` — the squares only. The server accepts it only if it equals one of the legal moves of the
  player whose turn it is and `ply` equals the match's ply (otherwise 409 `STALE_MOVE` / `NOT_YOUR_TURN`, 422 `ILLEGAL_MOVE`). The browser never sends
  a board, winner, rating or time (bodies use `extra="forbid"`). One row lock per match serialises both players; `checkers_moves(match_id, ply)` is
  unique as the second guard (a concurrent double submit moves exactly once — tested with 4 threads).
- **Matchmaking.** `POST /games/checkers/queue` is idempotent and is repeated by the client every 1.2 s. An advisory lock serialises the queue; the rating
  window widens with the waiting time (±100 for 10 s, ±250 for 25 s, then any rating). A player who already has an open match gets that match back, so nobody
  is matched twice. Stale queue rows (no poll for 15 s) are dropped.
- **Private room.** 6 character code (no 0/O/1/I), created / joined / cancelled through the API; colours are chosen by the server; friendly, never rated.
- **Reconnect.** Refresh or a new device reads the same match (`GET /matches/current` / `/matches/{id}`), moves are fetched with `since=<last ply>`.
- **Rate limits** (per process, in-memory; production has one worker, the database constraints are the real guard): move 12 / 10 s, action 10 / 10 s, poll 40 / 10 s, queue 20 / 10 s.

## 5. Elo and ranks (backend only)

- Start 1000, floor 100. `expected = 1 / (1 + 10^((opp − own)/400))`, `new = own + K·(score − expected)`; **K = 40 for the first 10 rated games, then 24**
  (admin settings). Draw = 0.5.
- **Rated** = quick match (`mode = rated`) with at least 6 plies. Private rooms are **unrated**. An early resign / timeout / abandon (< 6 plies) is
  **cancelled** (no result, no rating). The same two players get at most **5 rated results per day**; further games are played unrated (audit event
  `checkers_pair_limit`).
- **Exactly once:** `checkers_matches.rating_applied` + unique `(user_id, match_id)` in `checkers_rating_history`; a second settle (retry, late poll,
  concurrent request) changes nothing (audit `checkers_duplicate_rating_blocked`). Rating changes ≥ 40 write `checkers_big_rating_change`.
- Rank names (rating): Anfänger 0–899, Amateur 900–1099 (start), Fortgeschritten 1100–1299, Experte 1300–1499, Meister 1500–1699, Großmeister 1700+.
  Review once real ratings exist. Separate from Battle Points.
- Leaderboards: all-time (Elo), this week, this month (Elo gained in the period from the history table), Top 100, personal position, win rate.

## 6. German–Uzbek motivation card

Table `checkers_words` (60 curated cards seeded by the migration, e.g. Durchhalten, Geduld, Strategie, Mut, Konzentration, Erfolg, Weiter, Stark,
Gewinnen, Denken; levels A1–C1; shipped fallback `backend/app/data/checkers/motivation_words.json`). **Every valid move stores exactly one card**
(`checkers_moves.word_id`), chosen on the server (deterministic shuffle by match id, a full cycle before any repeat, never the previous card). Both
players read the same stored card; a refresh / reconnect / duplicate request / invalid move never creates or shows one (the client records the current ply
on its first load and only shows cards of plies it sees later, every 3rd ply). The card shows for `vocab_card_ms` (2.5 s), is non-blocking (pointer events off) and is
managed in the admin panel (add, edit, switch off; the last active card cannot be switched off).

## 7. Security and anti-cheat

Every endpoint states its dependency (`get_current_user` for students; `require_admin_panel_access` read, `require_content_editor` cards / reports,
`require_super_admin` settings). Only the two players read or move a match (403 `NOT_A_PLAYER`); replay is the caller's own finished game (404 for
strangers); the legal moves and the board are never sent to anyone else; leaderboard / history expose display name, photo, rating, rank, counters — never
e-mail, phone or ids of other players. Illegal-move attempts are audited. Player reports (`checkers_reports`, one per player and game) are private to staff.

## 8. Database (migration `d7a3c5e9b1f2`, additive only)

`checkers_players`, `checkers_matches`, `checkers_moves`, `checkers_rating_history`, `checkers_queue`, `checkers_reports`, `checkers_words` (+ seed),
`checkers_settings`, plus index `ix_battle_points_ledger_created_at` (weekly / monthly Battle boards). Foreign keys to `users` (CASCADE for player data),
unique `(match_id, ply)`, unique `(user_id, match_id)` history, unique room code. Downgrade drops exactly these objects. Model: `backend/app/models/checkers.py`.

## 9. Tests

- Backend: `test_checkers_rules` (24), `test_checkers` (30: Elo / ranks, vocabulary, API contract + 401, matchmaking, rooms, move validation, replay /
  duplicate protection, concurrent submit, resign / draw / timeout / abandon / sweep, rating exactly once, pair limit, leaderboard / history / replay IDOR,
  admin), `test_checkers_migration`, `test_battle` (levels, scoring, anti-farming, leaderboards).
- Frontend: unit `checkers-board.test.mjs` (geometry, tapping, multi-jump, cards, polling).
- E2E `e2e/tests/checkers.spec.ts`: two independent authenticated browser contexts (desktop and Pixel 7 emulation) quick match → valid / invalid moves →
  a card after every 3rd move on both screens → reconnect → rated result exactly once → leaderboard → replay → IDOR; friend room; admin page + RBAC.
  `battle.spec` / `battle-dashboard.spec` / `dashboard-nav.spec` updated for the Spiele sidebar entry and the current scoring.

## 10. Limitations / open items

- Polling instead of WebSocket (see 4). Capacity measured locally: 20 players polling at 0.8 s = 24 requests / s, p50 84 ms, p95 137 ms, 0 errors
  (load generator on the same machine); one poll = 6 SQL statements. A few hundred simultaneous players would justify WebSocket / more workers.
- Computer opponent exists since overlay 59 (Shashka bot, unrated); no spectators, no in-game chat.
- Rate limiter is per process (fine for the single production worker).
- Rank ranges are a first proposal. Deployed 2026-12-06 (backup `pre-spiele-dame-20261205-235619`); the E2E and load numbers above are from the local stack, not production.
