# Frontend map

Updated 2026-11-24 · source: listing of `frontend/src/`, `frontend/package.json`. Rules: `.claude/rules/frontend.md`.
Next.js 16.2.10 App Router, React 19.2.4, TanStack Query 5, zustand 5, axios, Tailwind 4, zod, tiptap.
Scripts: `dev`, `build`, `start`, `lint`, `test:unit` (node --test `tests/unit/*.test.mjs`), `verify:pwa`.

## Routes (`src/app/`)
- `(auth)/`: login, register, forgot-password, reset-password
- `(dashboard)/` (student): dashboard, kurse (`/kurse/[level]`), lektion (`/lektion/[lessonId]/[kompetenz]`),
  courses/lessons (old player), angebote, vizu-pay, vizu-multilevel, vorbereitung, woerterbuch, groups,
  calendar, certificates, notifications, informationen, settings (`/support` was removed 2026-12-06: redirect to `/ustozga-savol`),
  my-teacher (catalog, `[teacherId]` profile, `meine-kurse`, `live` special lessons)
- `admin/`: achievements, analytics, angebote, books, certificates, global-chat, groups, kurse, languages, lehrer-marktplatz, lessons,
  levels, listening, lms, media, media-management (`hoeren-a1`, `a2/lesson-4/hoeren`), mock-exams, modules,
  notifications, page-management, payments, premium-users, settings, speaking, support, teacher-assignments, team,
  users, vizu-multilevel, werbung-banner, writing
- `teacher/`: dashboard, profil, meine-kurse, spezialstunden, bewertungen (My Teacher), students (+ `[studentId]`), groups, kurse, unterricht, aufgaben, hausaufgaben, pruefungen (→ schreiben, sprechen), materialien,
  nachrichten, kontroll (+ `[studentId]`), einstellungen — sidebar shell `components/teacher/teacher-shell.tsx` · `api/admin` (route handlers) · `offline/` (PWA)
- `(meeting)/video-room/[roomId]`: full-screen group video lesson or free special lesson (client only, own login guard `MeetingGuard`); admin `video-rooms`

## Code
| Path | Contents |
|---|---|
| `src/services/api.ts` | axios instance (auth header, refresh) |
| `src/features/<f>/` | `services/` (API), `hooks/`, `components/`, `types/`: auth, profile, lessons, lms, courses, dashboard, vizu-pay, vizu-multilevel, vorbereitung, assessment, global-chat, groups, teacher, teacher-market (My Teacher: catalog, profile, courses, special lessons, admin page), video-rooms, activity (heartbeat tracker, time formats, stacked day bars), notifications, calendar, information, woerterbuch, books, certificates, achievements, support, pwa |
| `src/features/admin/` | admin `components/` (certificates, dashboard, language, lesson-results, lesson-skills, lms, lms-course, loesung, managers, media-management, mock-exam, page-management, payments), `services/` (one per area), `constants/endpoints.ts` |
| `src/components/lesson-player/` | student player per skill: common, grammar, listening, navigation, quiz, reading, results, skill-test, speaking, video, vocabulary, writing |
| `src/components/lms/` | LMS cards, competency nav/content, audio player, lock, purchase modal |
| `src/components/dashboard/` | student shell: `sidebar.tsx` (language switcher on top), `mobile-nav.tsx` (drawer, switcher on top), `languages/language-switcher.tsx` (variants default / sidebar / drawer / compact / segmented), `home/dashboard-welcome.tsx` (greeting), `home/dashboard-hub.tsx` (ONE grid of 12 equal cards, 2026-12-23: courses, online-courses, my-teacher, dictionary, media, prep, ai-teacher, ask-teacher, games, multilevel, medals, purchase; each with an animated SVG picture from `home/hub-art.tsx` + `hub-art.module.css`; the quick buttons, learning-tools and wallet widget were removed), `home/advertisement-banner.tsx` (+ lazy `home/new-year-penguin.tsx` / `.module.css`: transparent SVG + CSS penguin behind the banner, 2026-12-08, local only) |
| `src/features/games/` · `src/app/(games)/` | Spiele hub (`/spiele`, `components/games-hub.tsx`, `games-shell.tsx`, `games.css`) and VIZU Dame (`checkers/`: `lib/board.ts` pure helpers → `tests/unit/checkers-board.test.mjs`, `hooks/use-checkers-match.ts` polling, `components/` board / lobby / match-view / leaderboard / replay / profile card, `admin/checkers-admin.tsx`), service `checkers-service.ts`, i18n `lib/i18n/games-translations.ts`; Battle level panel `features/battle/components/level-panel.tsx`. Deployed 2026-12-06 (overlay 57) — `docs/GAMES_CHECKERS.md`. **Kreuzworträtsel (2026-12-07, deployed; part 2 Frankreich Reise: overlay 82, deployed 2026-12-07):** `features/games/crossword/` (`lib/grid.ts`, `sound.ts`, `music.ts` pure → `tests/unit/crossword-*.test.mjs`; `lib/map-cities.json` / `map-cities-fr.json` pins per part; `components/` map (part tabs `cw-part-tab-{n}`, per-part map image, pins, legs, list) / room / play / grid / completion; `admin/` tabs, part select `cw-new-part`), routes `app/(games)/spiele/kreuzwortraetsel/{,[number]}`, `app/admin/games/crossword`, service `features/admin/services/crossword-admin-service.ts` — `docs/GAMES_CROSSWORD.md` |
| `src/features/coin/` | VIZU Coin (2026-12-07, deployed; wallet economy extension deployed, overlay 81): student `components/` (wallet-view = 3-tab shell, how-view, shop-view, withdraw-view, coin-nav, wallet-chip, cosmetics), `components/dashboard/home/wallet-widget.tsx`, `hooks/use-wallet-summary.ts`, `lib/format.ts`, `lib/cosmetics.ts`, `admin/` (`economy-admin.tsx` tab shell, `tabs-money.tsx`, `tabs-ops.tsx`, `ui.tsx`), `services/coin-service.ts`, `features/admin/services/economy-admin-service.ts`; routes `(dashboard)/wallet`, `wallet/withdraw`, `coin-shop` (redirect to `/wallet?tab=shop`), `app/admin/economy`; i18n `lib/i18n/coin-translations.ts` — `docs/VIZU_COIN.md` |
| `src/features/medien/` | Medienwelt student side: `components/` (film-player, subtitle-overlay, subtitle-menu, word-popup, global-audio-player, pdf-reader (scroll / single page, preview paywall), book-payment (payment window, buy button), download-pdf-button …), `hooks/use-film-subtitles.ts`, `lib/subtitles.ts` (pure helpers, `tests/unit/medien-subtitles.test.mjs`), `services/medien-service.ts`, `store/` |
| `src/features/video-rooms/` | group video lessons on LiveKit (`livekit-client` 2.25.0 + `@livekit/components-react` 2.9.25, pinned): `video-rooms-service.ts`, pure `video-room-utils.ts` (`tests/unit/video-rooms.test.mjs`), `components/` (video-room-page, meeting-view, video-grid, video-tile, meeting-controls, participant-list, meeting-chat, raise-hand-panel, teacher-controls, device-settings, connection-status, video-lessons-tab + LiveBanner used by the group views) — `docs/group-video-lessons.md` |
| `src/components/admin/` | `admin-ui` (AdminButton, AdminPageHeader, AdminInput, …), `confirm-dialog` |
| `src/lib/i18n/` | `translations.ts` (uz/de), `translations-extra.ts` + `extra/part1–10.ts` (en/ru as `[en, ru]` per key, German fallback), `use-translation.ts`; languages list `src/constants/languages.ts` (uz, de, en, ru) |
| `src/providers`, `src/store`, `src/hooks`, `src/types`, `src/constants` | app-wide |
| `tests/unit/` | `a2-audio-import`, `reply-preview`, `reply-swipe`, `i18n-extra` (en/ru parity, one namespace per part file) |
| `scripts/deploy-frontend.sh` | production slot deploy (see deployment-map) |

E2E (`e2e/tests/`): admin, auth, student-panel, global-chat, global-chat-reply, a2-audio-manager,
a2-lesson4-hoeren, a2-audio-processing, screenshots; helpers in `helpers.ts`.
