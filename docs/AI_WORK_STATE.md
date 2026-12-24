# AI work state (2026-12-24, overwrite each session)

## Mein Weg nach Deutschland (DEPLOYED 2026-12-24 as `74777aa7`, branch `mein-weg-design`, not pushed)

- Owner's design `design/mein-weg.html` (sample = look and order only, its texts are placeholders and were not copied). `/kurse`: map (road Namangan -> Berlin, A1 blue 14 / A2 green 14 / B1 fire 20 / B2 burgundy 30 / C1 violet 22, numbered dots, panel with A4 preview) above the old card grid. `/weg/[lessonId]`: A4-landscape sheets (A1: Video, Wortschatz, Grammatik, Lesen, Hören, Schreiben, Sprechen, Natijalar; A2-C1 + Frage des Themas after Wortschatz), reusing the existing server-graded sections, two columns for Lesen / Hören / Schreiben / Sprechen on wide screens. `/lektion/...` unchanged ("Alle Aufgaben" link: Übungen, Wiederholung, Abschlusstest).
- Server: `GET /lms/lessons/{id}/weg/result` (Video 5, Wortschatz 10, Grammatik 15, Lesen 15, Hören 15, Schreiben 20, Sprechen 20; Schreiben / Sprechen only from teacher grades; sections without content left out, total rescaled to 100), `PUT .../weg/feedback`, `POST .../weg/notify`; table `lesson_feedback` (migration `a9c4e7d2b6f1`); `services/lms/weg.py`, `weg_notify.py`.
- Checks: backend `test_lms_weg` 6/6 + related LMS / page-management / RBAC tests 79 passed; frontend tsc, eslint (changed files), unit 217/217; local build (`.next-e2e`) + Playwright screenshots desktop and Pixel 7 (no horizontal scroll, 0 console errors), student flow (map dot -> panel -> lesson -> Natijalar -> stars + text -> send -> saved after reload). Production smoke: pages 200, 3 endpoints anonymous 401, no errors, bots active.
- NOT verified: real students / real phones; Telegram delivery (no token); the Schreiben / Sprechen "Yuborish" notification with a real teacher grade (unit-tested with the service, not clicked end to end); the pre-existing E2E specs were not re-run.
- Open owner decisions: put `TEACHER_NOTIFY_BOT_TOKEN` (the bot to write with; `@vizu_academy_bot` is documented as an old bot, never `nano_bot` / `telegram-cours2026`) and optional `TEACHER_NOTIFY_CHAT_IDS` into the server `.env`, then restart `vizu-backend`; teachers need a linked `users.telegram_id` or a chat id in that list. Push from GitHub Desktop (branch `mein-weg-design`).
- Rollback: frontend `cp frontend/.deploy/active.env.prev frontend/.deploy/active.env && systemctl restart vizu-frontend`; backup `/var/backups/vizu/pre-deploy-74777aa7-20261224-050209`; the migration is additive (the table can stay).

## B1 book edition (PAUSED by the owner, branch `b1-buch-edition`, commit `03f8f8e5`, not pushed)

- Lessons 1-3 + Wiederholung 1 built locally only; B1 videos 9-16 deployed (B1 has videos for lessons 1-16; 6-dars and 7-dars files are identical, owner must supply the right one); ZIP audio staged in `/var/tmp/b1_audio` on the server, not attached. Details: memory `b1-book-edition-partial-2026-12-24`.

## Earlier work (all deployed, see `recent-changes.md` and `current-state.md`)

- A1 book edition `0af85dfd` (2026-12-24), E-books `ff6b3b09`, dashboard cards, VIZU Dialog removed `d48e041c`, VIZU-Teacher voice chat `95464158` + DE/UZ switch `09d044fc`. SSH: `C:\Windows\System32\OpenSSH\ssh.exe` with the agent (passphrase key).
