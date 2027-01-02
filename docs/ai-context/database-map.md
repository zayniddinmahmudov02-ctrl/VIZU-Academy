# Database map

Updated 2026-11-28 · source: `backend/app/models/*.py` (`__tablename__`), `backend/alembic/versions/`.
PostgreSQL; connection from settings `DATABASE_HOST/PORT/NAME/USER/PASSWORD` (names only).

## Migrations

- Linear history, one head. **Head (production, overlay 83) = `f2c9a4e7d1b6`** (2026-12-07, Coin Shop promo codes: 5 `PROMO` rows in `coin_shop_products`, no schema change; applied 2026-12-07 15:06; downgrade removes them when unordered; `test_coin_shop_promo_migration`). Before: `e7c2a5d9b1f4` (overlay 82) (2026-12-07, Kreuzworträtsel part 2: `crossword_rooms.part` INTEGER NOT NULL DEFAULT 1 + CHECK `ck_crossword_rooms_part` (part ≥ 1), 10 published France rooms (numbers 11–20) + 70 A2 words + their stored layouts; downgrade REFUSES when part-2 rooms have progress / attempts, else deletes them and drops the column; `test_crossword_migration`). Before: **`d4b7f1a9c6e2`** (2026-12-07, VIZU Wallet economy, overlay 81, applied on production 11:31: tables `coin_activity_progress`, `coin_vc_offers`; 11 inactive official reward rules + 15 cosmetic products seeded, no wallet / entry created); `b5e1c8a2d7f3` (VIZU Coin, overlay 79) (2026-12-07, VIZU Coin, applied on production 04:28); `a9d4e7c1b3f6` (Kreuzworträtsel, production 02:53); `f2a8c4d6e1b9` since 2026-12-06 (overlay 59); `e1f6b3a9c8d4` since overlay 58, `d7a3c5e9b1f2` since overlay 57
- `a7c3e9d2b5f8` (2027-01-02, head, on top of `c7e1a4b9f2d6`, NOT deployed yet): `broadcast_notifications.translations` JSONB (backfills `de`), `users.preferred_language`
  default `uz`.
- `f3a9c1d7e2b4` (2026-12-30, deployed): book audio, additive: table `media_book_tracks` (book FK CASCADE, position, title, file_key, content_type, file_size, duration_ms). Downgrade drops it (`test_book_tracks_migration`).
- `e4b7a1c9d3f5` (2026-12-30): Telegram bot sign-in, additive: table `telegram_logins` (telegram_id, user FK CASCADE, one-time `token_hash` + expiry; each of the three unique). Downgrade drops it (`test_telegram_login_migration`).
- `c9a5e2d7f4b8` (2026-12-27): study reminders — three new tables, nothing existing touched: `push_subscriptions` (user CASCADE, `endpoint` unique), `reminder_settings` (unique user; switches, zone, `times` JSONB, `active_since`, `app_synced_at`), `reminder_sends` (journal, unique user + local date + slot). Downgrade drops the three.
- `e5b7c9d1f3a2` (2026-12-23, **current head** once deployed): E-books — `media_books.access_type` may be `COURSE` (checks `ck_media_books_access` / `ck_media_books_paid_price` replaced, new `ck_media_books_course_level`, partial unique index `uq_media_books_course_level` on `level` where COURSE); downgrade refuses while COURSE books exist.
- `d1f6a3c9e8b2` (2026-12-23; local DBs are migrated): VIZU-Teacher voice chat, one new table `ai_teacher_voice_usage` (user CASCADE, Tashkent `day`, `seconds_used`, `turns`; unique `uq_ai_teacher_voice_usage_user_day`, CHECKs >= 0). Nothing existing touched; downgrade drops the table (`test_ai_teacher_voice_chat_migration`: up / down / up).
- `e8c4a1f7b3d6` (2026-12-11, previous head): `mock_reward_rules` / `mock_reward_entitlements` CHECK constraints (`ck_mock_reward_rules_product`, `ck_mock_reward_ent_product`) also allow `'GOETHE_A2'`, the A2 rule (`course_level = 'A2'`, product NULL, disabled) now points at it. No new table or column; downgrade sets `GOETHE_A2` back to NULL and restores the old constraints (`test_mock_reward_a2_migration`).
- `d5a1f7c3e9b2` (2026-12-10, previous head, deploy = overlay 100, applied 16:26): mandatory verification part 2, additive: `phone_verification_challenges.delivery_status` / `delivery_checked_at` and the append-only table `phone_verification_overrides` (admin, user, masked phone, reason; DB trigger forbids UPDATE / DELETE). Downgrade drops exactly these (`test_phone_verification_hardening_migration`). Settings (limits, channels) live in `app_settings` key `phone_verification`.
- `c4e8b2a7d915` (2026-12-10, deploy = overlay 99, applied): phone verification, additive: table `phone_verification_challenges` (user FK CASCADE, phone, channel sms / telegram, status, `code_hash` / `token_hash` HMAC only, telegram_user_id, expires_at, attempts, resend_count, ip_hash; partial unique `uq_pv_challenges_token_hash`) and `users.phone_verified_number` / `phone_verified_at` / `phone_verification_method` with partial unique index `uq_users_phone_verified_number`. Downgrade drops exactly these (`test_phone_verification_migration`).
- `b1f7c3a9d2e5` (2026-12-26): Goethe B1 modules are scored 0-100 — the three CHECKs of `mock_attempt_sections` (score / auto_score / override_score) are dropped and recreated as 0-100 under their old `…_0_75` names; no data changes. Downgrade restores 75 (fails while a higher score exists).
- `a6c3e9f2b8d1` (2026-12-09, deploy = overlay 95): new table `study_group_level_access` (group_id, user_id, level, starts_at, ends_at; unique per group + student + level, check ends_at > starts_at, index user + ends_at, both FKs CASCADE): the video-course window of a group member, written on joining / group save, read by `vizu_pay.access.group_level_windows`. Additive; downgrade drops the table. Data: `app.scripts.group_level_access` plan / apply.
- `d9a3f6b1c8e2` (2026-12-09, applied on production 2026-12-09 16:5x, overlay 94): data only, one row in `coin_reward_rules` (`dialog_completed`, 10 VC, active, repeatable; event reference per student and topic); downgrade removes it when it has paid nothing.
- `e7b3d1a94c25` (2026-12-09, **applied on production 2026-12-09 09:2x, overlay 91**): additive `subscription_orders.previous_status` (String(20), nullable): the status before the last review (`APPROVED` on an approval an admin rejected later; also set for PENDING -> REJECTED and APPROVED -> REFUNDED). Old rows stay NULL; a REJECTED row with `previous_status = APPROVED` does not count toward `MAX_REJECTIONS`. Downgrade drops the column (audit log keeps the history). `test_order_previous_status_migration`.
- `b5e1c8a2d7f3` (2026-12-07, applied on production 04:28, backup `pre-vizucoin-20261207-042210`): VIZU Coin — 22 new `coin_*` tables, nothing existing touched: `coin_wallets` (user_id unique, no FK, status / kyc_status CHECKs), `coin_ledger_accounts` (kind USER / SYSTEM, code, cached `balance` CHECK ≥ 0 for user accounts), `coin_ledger_transactions` (unique `reference` + `idempotency_key`, unique `reversal_of`), `coin_ledger_entries` (D / C legs; deferred constraint trigger: each transaction balances), immutability triggers on transactions / entries / `coin_audit_logs`, `coin_reward_rules` (+ `coin_reward_events` unique user + event_type + event_ref), `coin_packages`, `coin_purchase_orders`, `coin_payment_events`, `coin_shop_products`, `coin_shop_orders`, `coin_user_items`, `coin_redemption_requests` / `_items` / `_payouts` (partial unique: one open attempt per request), `coin_payout_accounts`, `coin_exchange_rates`, `coin_feature_settings`, `coin_admin_permissions`, `coin_risk_flags`, `coin_reconciliation_runs`, `coin_audit_logs`; seeds 7 **inactive** reward rules. Downgrade drops the tables (all VC history lost; backup first, never automatic). `test_coin_migration`: up / down / up + trigger checks.
- `a9d4e7c1b3f6` (2026-12-07, local): Kreuzworträtsel — six new tables, nothing existing touched: `crossword_audio_tracks`, `crossword_rooms` (unique number + slug, status draft/published, `layout` JSONB without letters, FK music track SET NULL), `crossword_words` (room CASCADE, unique room+position, clue_type CHECK), `crossword_progress` (unique user+room), `crossword_attempts` (state JSONB; partial unique `uq_crossword_attempts_one_active`), `crossword_settings`; seeds 10 published rooms + 60 words. Downgrade drops the six tables (all crossword progress lost; backup first, never automatic). `test_crossword_migration`: up / down / up.
- `c4e8f1a6d2b9` (2026-12-05): AI Teacher + Ustozga Savol — 4 new tables, no existing table touched: `ai_teacher_usage` (user, Tashkent `day`, `used`; unique `uq_ai_teacher_usage_user_day`, CHECK used ≥ 0), `ai_teacher_messages` (user, role, content, level; index user + created_at), `teacher_questions` (student, assigned teacher, title, body, level, category, status, content_hash, attachment_*, first_answered_at, closed_at, reply_count; indexes on student/day, status, teacher) and `teacher_question_replies` (question CASCADE, author, author_role, body). Downgrade drops the four tables (`test_ai_teacher_questions_migration`: up / down / up). The Goethe A1 product needs no table (`user_entitlements` row, `app_settings` key).
- `b9d3e6a2f8c4` (2026-12-05): teacher reviews from groups / colleagues — additive on `teacher_reviews`: `course_id` nullable, `source` (COURSE / GROUP / PEER, CHECKs: COURSE ⇔ a course, reviewer ≠ teacher), partial unique `uq_teacher_reviews_reviewer_teacher_direct` (reviewer, teacher) WHERE course_id IS NULL, index `ix_teacher_reviews_reviewer`. Downgrade refuses while course-free reviews exist (`test_teacher_review_sources_migration`).
- `a8c2d5f1e7b3` (2026-12-05): table `mock_speaking_teil_scores` (section, Teil 1.1 / 1.2 / 2 / 3, points, max, feedback, evaluator, role; unique per section + Teil; CHECK 0 ≤ points ≤ max); historical sections get no rows (`scripts/multilevel_speaking_teile`).
- `f1d2e8a7c9b4` (2026-12-01): A1 package price row (49 000; original 100 000, discount 51 %).
- `e1a7c4b9f2d6` (2026-11-29): Online Kurslar — additive: `teacher_courses.lesson_count` (CHECK 1–500), `sales_closed_at`,
  `archived_at`, `teacher_materials_allowed` (default true); `advertisements.course_id` (FK `teacher_courses` SET NULL, indexed); new table
  `teacher_course_materials` (CASCADE with the course; files in `protected_storage/course-materials`). Downgrade drops exactly these
  (`test_online_courses_migration`).
- `d8f3a2b6c4e1` (2026-11-29): new tables `payment_transactions` (verified provider callbacks, unique provider / tx / event),
  `video_room_invitations`, `video_room_invitees`; additive, downgrade drops them (`test_payment_invitations_migration`).
- `c7f4a1e9d3b2` (2026-11-28): Multilevel scoring trail — additive on `mock_attempt_sections`: nullable `auto_score`, `override_score` (CHECK 0–75
  each), `score_source`, `ai_status` (index `ix_mock_attempt_sections_ai_status`), `ai_raw`, `ai_raw_max` (numeric 6,2), `ai_claimed_at`, `ai_runs`
  (int NOT NULL DEFAULT 0). AI runs + Super Admin overrides are rows of the existing `ai_evaluations` (kind `ML_SECTION`, submission_id = section id).
  Downgrade drops index, checks, columns (`test_multilevel_scoring_migration`). Old rows → `multilevel_rescore` plan / apply.
- `b6e3d9a2c5f8` (2026-11-28): Multilevel groups — additive: `study_groups.mock_exam_level_id` (nullable uuid, FK `fk_study_groups_mock_exam_level_id`
  → `mock_exam_levels.id` ON DELETE SET NULL, index `ix_study_groups_mock_exam_level_id`). Downgrade drops index, FK, column
  (`test_group_multilevel_migration`).
- `a4c9e1f7b2d6` (2026-11-28): course access reminder — additive: `subscription_orders.expiry_reminder_sent_at` (nullable timestamptz, set once
  per order by `vizu_pay/expiry_reminders.py`). Downgrade drops the column (`test_order_expiry_reminder_migration`).
- `f3b8d2a6c9e1` (2026-11-25): teacher's own career figure — additive: `teacher_profiles.students_taught_total` (nullable int, CHECK
  `ck_teacher_profiles_students_taught` 0 … 1 000 000). Downgrade drops check + column (`test_students_taught_migration`).
- `e2a7c4f9b1d3` (2026-11-25): Admin who also teaches — additive: `teacher_profiles.teaches` (bool NOT NULL, server default false; only
  meaningful for a SUPER_ADMIN account, TEACHER accounts always teach). Downgrade drops the column (`test_admin_teaches_migration`).
- `d9e4a1c7b3f5` (2026-11-24): My Teacher / Teacher Marketplace — additive: `teacher_profiles` public columns (photo_path, headline, bio,
  experience_years CHECK 0–70, teaching_since, specialization, methodology, exam_prep / languages / levels JSONB, profile_updated_at) + admin flags
  (catalog_hidden, profile_disabled, verified, `verified_at`, `verified_by`) + stored rating (rating_avg Numeric(3,2), rating_count CHECK ≥ 0); new tables
  `teacher_certificates`, `teacher_courses` (group_id → study_groups SET NULL), `teacher_course_enrollments` (partial unique
  `uq_teacher_course_enrollments_live` = one PENDING_PAYMENT / ACTIVE row per course + student), `teacher_course_interests`, `teacher_reviews`
  (unique student + course, rating 1–5), `teacher_review_reports`, `special_lessons` (duration 15–90, max 2–500, `announcement_message_id` plain UUID
  without FK), `special_lesson_signups`; `video_rooms.group_id` nullable + `special_lesson_id` (FK CASCADE, unique) + `hard_end_at` +
  `students_camera_allowed`, CHECK `ck_video_rooms_owner` (exactly one of group / lesson); `video_room_participants.can_video`;
  `subscription_orders.teacher_course_id` (SET NULL). Downgrade deletes the special-lesson rooms, restores `group_id NOT NULL` and drops exactly
  these (`test_teacher_market_migration`). Rules: `services/teacher_market/`, `docs/teacher-marketplace.md`.
- `c8d3f5a1e7b2` (2026-11-23): Team / Kontroll / activity / Bibliothek categories — additive: `users.must_change_password` (bool, default false);
  `teacher_profiles` (unique user_id CASCADE, `can_access_student_control` default false, control_changed_at / _by, created_by SET NULL);
  `student_sessions` (server-credited active time, `day` = Tashkent date, partial unique `uq_student_sessions_open` = one open session per user,
  `tabs` JSONB); `student_activity_events` (area CHECK COURSE / WORTSCHATZ / MUSIC / FILM / BOOK / EXAM, `ref_id`, seconds, last media `position`,
  session FK SET NULL). Data: BOOK categories Literatur, Historisch, Beruflich, Sonstige (was "Sonstige Bücher", same slug / id),
  Prüfungsvorbereitung, Wortschatz in this order; books of Lektüren / Zertifikatsbücher / Grammatik move to Literatur / Prüfungsvorbereitung /
  Sonstige and those three become inactive (no row deleted). Downgrade drops the tables / column, restores names / order, sets Historisch /
  Beruflich inactive (`test_team_kontroll_migration`). Rules: `services/activity/tracker.py`, `services/teacher/team.py`.
- `b7e4c2a9d6f1` (2026-11-21): Group video lessons (LiveKit) — additive: `video_rooms` (group FK CASCADE, `room_name` unique, status CHECK scheduled/live/ended/cancelled, partial unique index `uq_video_rooms_one_live_per_group`, room-wide chat / screen / mic switches), `video_room_participants` (unique room + user, role / connection CHECKs, per-participant mic / screen / chat, hand, removed / blocked), `video_room_events` (column `metadata` JSONB). Downgrade drops exactly these (`test_video_rooms_migration`). The earlier attempt `c1v7d3e9a5b2` was never applied anywhere but locally and its file is deleted (`docs/group-video-lessons.md` §1).
- `a6c2e8f4b9d1` (2026-11-19): VIZU Battle text questions — additive: new table `battle_questions` (level, kind vocab / grammar, format, topic, prompt, hint, answer, `wrong` JSONB, explanation, `norm_key` unique per level `uq_battle_questions_level_norm_key`, `seed_id` unique, `ref` = asked lemma, status draft / published / disabled, source seed / admin / import, `entry_id` → dictionary_entries SET NULL, created_by / updated_by → users SET NULL, index `ix_battle_questions_pool` (level, status, kind)). Picture tables untouched. Downgrade drops exactly this table (`test_battle_questions_migration`).
- `f3b9d1a6c4e8` (2026-11-19): Subtitle agents — additive: `film_subtitle_jobs.auto_approve` (boolean, NOT NULL, server default false → old jobs keep making drafts). Downgrade drops exactly this (`test_medien_subtitle_auto_approve_migration`).
- `e8a3c5f1b7d2` (2026-11-19): Musik bulk upload — additive: `songs.sha256` (nullable, index `ix_songs_sha256`, not unique: a deliberate copy stays possible). Older songs get it from `app/scripts/medien_song_hashes.py`. Downgrade drops exactly these (`test_medien_song_hash_migration`).
- `d5f1b8e3a9c7` (2026-11-19): Film AI subtitles — additive: `film_subtitles.status` (DRAFT / APPROVED, default APPROVED → existing tracks stay visible), `source` (UPLOAD / AI / TRANSLATION, default UPLOAD), `source_language`, `ai_model`, `approved_at`, `approved_by_id` (users SET NULL), `edited_at`; new table `film_subtitle_jobs` (kind TRANSCRIBE / TRANSLATE, status PENDING / PROCESSING / COMPLETED / FAILED, language, detected_language, source / result subtitle FKs SET NULL, film FK CASCADE, translate_to / partial / stats JSONB, progress, attempts, error, heartbeat; partial unique `uq_film_subtitle_jobs_active` = one active job per film + kind + language). Downgrade drops exactly these (`test_medien_subtitle_ai_migration`).
- `a7c4e2f9b1d8` (2026-11-16): Multilevel Modelltest Premium + promo approval — additive: new table `user_entitlements` (product access that is not a course level, e.g. `MULTILEVEL_MODELLTEST_PREMIUM`; source PAYMENT / PROMO, order / promo / granted_by FKs SET NULL, user FK CASCADE, `revoked_*` on refund, partial unique `uq_user_entitlements_active` = one active row per user + product); `promo_codes.product_category` (COURSES / PACKAGES / MULTILEVEL, CHECK), `approval_status` (PENDING / APPROVED / ACTIVE / REJECTED / DISABLED, CHECK, default PENDING), `approved_by_id`, `approved_at`, `review_note`, `assigned_user_id` (personal code, user FK CASCADE) — existing codes backfilled ACTIVE / DISABLED + approved by their creator (they were in use); `promo_code_requests.kind` (CODE_APPROVAL / COURSE_REQUEST) + `message`, `promo_code_id` nullable (CHECK: only a course request may have none), partial unique = one pending course request per user + package; `subscription_orders.paid_at`, `no_receipt`, `student_note`, `admin_note`. Downgrade drops exactly these and deletes course requests without a code (`test_multilevel_premium_migration`).
- `e6d2b9a4c8f3` (2026-11-16): Multilevel shared Hören audio — additive: `kompetenzen.audio_file_id` (nullable FK `audio_files`, ON DELETE SET NULL, indexed) = the one audio of a Hören section in shared mode (Modelltest 1). Downgrade drops exactly this (`test_multilevel_shared_audio_migration`).
- `d4b9e2a7c3f1` (2026-11-16): Multilevel answer key + section length — additive: `mock_questions.answer_key` (the key as typed, nullable), `mock_attempt_sections.duration_seconds` (granted length; existing rows filled from `deadline_at - started_at`). Downgrade drops exactly these (`test_multilevel_keys_migration`).
- `c2f7a9d1e4b6` (2026-11-15): Bibliothek reader + book payments + song metadata — additive: `media_books.preview_pages_count` (default 10) / `page_count`, `media_progress.scroll_position` / `last_opened_at`, `songs.audio_format / bitrate_kbps / metadata_status / metadata_note`, `media_purchases.payment_request_id`, new table `book_payment_requests` (status check, amount > 0, partial unique index = one PENDING per user + book; user FK cascades, book FK sets NULL and `book_title` stays). Downgrade drops exactly these (`test_medien_books_payments_migration`).
- `b6e2d9f4a1c8` (2026-11-15): Medienwelt film player — additive: `films.video_duration_ms`, `film_subtitles.cue_count / last_ms / source_format / original_name / file_size / warnings`, `media_progress.player_state` (JSONB), new tables `film_renditions` (extra video qualities, unique film + label) and `media_player_prefs` (one row per user, subtitle settings JSONB). Downgrade drops exactly these (`test_medien_player_migration`).
- `f4c8a1e6b9d2` (2026-11-15): VIZU Medienwelt — `media_categories` (seeded 7 book + 8 film categories), `media_books`, `songs`, `playlists` (owner NULL = official), `playlist_songs`, `user_favorite_songs`, `films`, `film_subtitles`, `media_purchases` (request → GRANTED by Super Admin), `media_progress` (book page / film second), `media_play_history` (`test_medien_migration`). Separate from the course `books` / lesson `videos` tables. (see `current-state.md` for production).
- `e8b4d2f6a1c3` (2026-11-15): `audio_files` (ORIGINAL / TRIMMED rows of the central audio service, private files in
  the lesson-listening storage, `source_id` → original is kept) + nullable `listening_contents.audio_file_id`
  (Multilevel Hören Teil → its audio; `audio_url` carries the marker `mlaudio:<id>`) (`test_multilevel_audio_migration`).
- `c7e1f3a9b2d5` (2026-11-14): `course_packages` (seeded: A1/A2 keep the price in force, B1 100 000/60 d, A1–B1
  200 000/180 d, A1–C1 400 000/365 d, B2/C1/B2–C1 COMING_SOON), `subscription_orders.included_levels`,
  `promo_codes.requires_approval`, `promo_code_requests` (`test_course_packages_migration`; history only since 2026-12-27, feature removed).
- Latest: `f3a8c1d5e7b2` Global Chat `reply_to_id` → `a6d2f9c4e8b1` `a2_audio_assets` → `b8e3d1a7c5f2` `listenings.task_key` →
  `c4f7a9e2d6b3` `a2_audio_transcripts` → `d7e2b4f8a1c6` A2 module separation (`writings.competency` + CHECK, vocabularies
  grammar fields + `dictionary_entry_id` + `data_sources`, `vocabulary_user_words`, `student_writing_versions`,
  `ai_evaluations.attempt_number`) → `e5a9c3f1b7d2` Battle: 7 new `battle_*` tables (additive; `battle_words.entry_id` →
  `dictionary_entries` ON DELETE SET NULL) → `f2b6d8a4c1e9` `app_releases` (Android APK releases; additive, partial unique
  index = one `is_latest` per platform) → `a3c9e7b5d1f4` Multilevel exam mode: `mock_attempt_sections` (per-section
  deadline, raw points, 0–75 score CHECK, level, grader), `mock_test_attempts.result_level/result_rule`, unique
  (attempt, question/task) on `mock_question_answers` / `mock_writing_submissions` / `mock_speaking_submissions`
  (`test_multilevel_exam_migration`).
- **Production since 2026-12-06 (overlay 57):** `d7a3c5e9b1f2` (head) — VIZU Dame: `checkers_players`, `checkers_matches` (board string, ply, clock, `rating_applied`,
  unique room code), `checkers_moves` (unique `(match_id, ply)`, `word_id`), `checkers_rating_history` (unique `(user_id, match_id)`), `checkers_queue`,
  `checkers_reports`, `checkers_words` (60 seeded), `checkers_settings`; plus index `ix_battle_points_ledger_created_at`. Additive; downgrade drops exactly these
  (`test_checkers_migration`). Battle levels need no migration (mapping only).
- **Production since 2026-12-06 (overlay 58):** `e1f6b3a9c8d4` (revises `d7a3c5e9b1f2`) — medal rewards: `mock_reward_rules` (`course_level` unique, `achievement_id` SET NULL, `product`, `is_enabled`, `grant_existing`, `enabled_at`, `valid_days`),
  `mock_reward_entitlements` (unique `uq_mock_reward_user_level`, status ACTIVE|REVOKED, source AUTO|BACKFILL|ADMIN, `expires_at`, `details` JSONB), `mock_reward_events` (append-only); seeds 5 inactive medals `level-a1..c1` + 5 disabled rules. Additive; downgrade drops the tables and the seeded medals nobody earned (`test_mock_rewards_migration`). See `docs/MEDAL_MOCK_REWARDS.md`.
- **Production since 2026-12-06 (overlay 59):** `f2a8c4d6e1b9` (head, revises `e1f6b3a9c8d4`) — Shashka: `checkers_matches.time_minutes` (3/5/7, NULL = first edition), `bot_level` (1-3, CHECK `ck_checkers_matches_bot_level`), `checkers_queue.minutes` (NOT NULL, default 5), `ck_checkers_matches_mode` now `rated|friendly|bot` (bot: `black_id` NULL). Downgrade deletes bot matches, restores the old constraint, drops the columns (`test_shashka_migration`).
- Status strings without a migration (2026-11-30): `mock_test_attempts.status` also `CANCELLED` (replaced Modelltest, no result);
  replaced versions are `model_tests` rows with status ARCHIVED and title ending "(alte Version)" (`multilevel_new_version`).
- Migration tests (upgrade → downgrade → upgrade): `test_global_chat_reply_migration`,
  `test_listening_task_key_migration`, `test_a2_audio_transcripts_migration`, `test_a2_module_separation`
  (`TestModuleSeparationMigration`), `test_battle_migration`, `test_app_releases_migration`. Rules: `.claude/rules/database.md`.

## Tables by area (model file in parentheses when it differs)

- **VIZU Coin (2026-12-07):** `coin_wallets`, `coin_ledger_accounts`, `coin_ledger_transactions`, `coin_ledger_entries`, `coin_audit_logs`, `coin_reward_rules`, `coin_reward_events`, `coin_packages`, `coin_purchase_orders`, `coin_payment_events`, `coin_shop_products`, `coin_shop_orders`, `coin_user_items`, `coin_redemption_requests`, `coin_redemption_items`, `coin_redemption_payouts`, `coin_payout_accounts`, `coin_exchange_rates`, `coin_feature_settings`, `coin_admin_permissions`, `coin_risk_flags`, `coin_reconciliation_runs` (all in `models/coin.py`; user ids are plain UUIDs without FK)
- **Checkout VC (2026-12-09, local only, head would become `a3d8f5b2c7e1`):** `subscription_orders.vc_amount` and `vc_discount_amount` (Integer NOT NULL, default 0); VC debit = ledger SPEND key `order-vc:<order id>`, give-back = REFUND reversal. Production head stays `f2c9a4e7d1b6` (or the later overlay-86 value in `current-state.md`) until deployed.
- **VIZU Dialog (feature REMOVED 2026-12-23, tables kept with their data, no code uses them):** `dialog_topics`, `dialog_turns`, `dialog_sessions` (partial unique index: one active session per user + topic; `state` / `report` JSON), `dialog_attempts` (unique `(session_id, request_id)` + stored `result`; no audio), `dialog_pronunciation_assessments`, `dialog_progress`, `dialog_settings` (all in `models/dialog.py`; additive, downgrade drops only these 7 tables; on a code rollback leave the tables in place).
- **Users/auth:** users, telegram_logins (`telegram_login.py`), phone_verification_challenges, refresh_tokens, login_history, auth_rate_limit_events, user_languages, user_tags, audit_logs, app_settings
- **Course structure:** languages, language_settings, courses, modules, lessons, kompetenzen,
  lesson_competencies, learning_resources, student_competency_progress (lms), b1_book_answers (B1 book pages: cells + hand-in of Lesen / Hören per user + lesson, migration d7a2e9c4b1f6, LOCAL only), lesson_feedback (Mein-Weg note: stars + text per user + lesson, migration a9c4e7d2b6f1), account_deletion_requests (Play data deletion: user_id nullable SET NULL, source app/web, identifier, status pending/completed/rejected, migration b4d8f2a6c1e9), content_imports, managed_pages, managed_page_audits
- **Lesson content:** videos, video_upload_sessions, video_progress, vocabularies, grammars, readings, reading_questions,
  reading_options, reading_contents, listenings, listening_questions, listening_options, listening_audio_tracks,
  listening_audio_archives, listening_contents, skill_exercises, skill_exercise_questions, skill_exercise_options (lesson_skill),
  writings, speakings, media_assets, a2_audio_assets, a2_audio_transcripts, books
- **Learner activity:** lesson_skill_attempts, ai_evaluations, answer_key_reviews, student_progress, student_writings,
  student_writing_versions (student_writing), vocabulary_user_words (vocabulary), student_speakings, student_quizzes,
  learning_activity, homeworks, homework_submissions, enrollments, certificates, student_sessions + student_activity_events (student_activity:
  usage time for Medien statistics / Kontroll — never feeds the Lernserie or lesson progress)
- **Competency of a written task:** `writings.competency` NULL/SCHREIBEN · GRAMMATIK · WORTSCHATZ · LESEN
  (`models/writing.py:writing_competency_filter`).
- **Quiz/legacy exams:** quizzes, quiz_questions, quiz_options, answers, exams, exam_parts, exam_providers, exam_sessions,
  certification_providers
- **Assessment engine:** assessments, assessment_sections, assessment_tasks, assessment_attempts, assessment_results,
  section_results, task_attempts, task_questions, task_options, task_audio, teile, writing_tasks, writing_submissions,
  writing_evaluations, writing_rubric_criteria, speaking_tasks, speaking_submissions, speaking_evaluations
- **Vorbereitung (mock exams):** mock_exam_levels, model_tests, mock_questions, mock_question_options, mock_question_answers,
  mock_test_attempts, mock_attempt_sections, mock_writing_submissions, mock_speaking_submissions; scoring settings in
  `app_settings["multilevel_scoring"]`
- **VIZU-Multilevel:** vizu_mock_attempts, vizu_mock_audios, vizu_mock_tasks, vizu_mock_questions, vizu_mock_options,
  vizu_mock_answers, vizu_mock_writing_tasks, vizu_mock_writing_rubric_criteria, vizu_mock_writing_submissions,
  vizu_mock_writing_criterion_scores, vizu_multilevel_speaking_tasks, vizu_multilevel_speaking_submissions,
  vizu_multilevel_discarded_attempts
- **Payments:** subscription_orders (also the Multilevel Premium: `plan = ML_PREMIUM`), promo_codes, promo_code_redemptions,
  promo_code_requests, course_packages, user_entitlements (Multilevel Premium access); Premium price / sale in
  `app_settings["multilevel_premium"]`
- **Mobile app:** app_releases (APK files in `app/protected_storage/app-releases`)
- **Community:** global_chat_messages, global_chat_message_edits, global_chat_restrictions, global_chat_moderation_actions,
  global_chat_reads, study_groups, study_group_courses, study_group_members, study_group_level_access, study_group_join_codes, study_group_messages,
  study_group_announcements, study_group_tasks, study_group_audit_logs,
  video_rooms (group lesson or special lesson), video_room_participants, video_room_events, teacher_assignments,
  teacher_profiles (Kontroll permission + public My Teacher profile + stored rating)
- **My Teacher (teacher_market):** teacher_certificates, teacher_courses, teacher_course_enrollments, teacher_course_interests, teacher_reviews,
  teacher_review_reports, special_lessons, special_lesson_signups, teacher_course_materials; paid course orders = subscription_orders `plan = TEACHER_COURSE` +
  `teacher_course_id`; admin setting `app_settings["teacher_market"]`
- **Engagement/ops:** notifications, broadcast_notifications, broadcast_notification_reads, support_tickets + support_messages (**orphans since 2026-12-06**: no model / code, rows kept, see `docs/HILFSFRAGEN_REMOVAL_REPORT.md`),
  advertisements, advertisement_events, achievement_categories, achievements, user_achievements, dictionary_entries,
  dictionary_user_words

## Cascades that matter

- `listenings` → questions, options, tracks, **`lesson_skill_attempts` (CASCADE)**; `listening_audio_archives` is RESTRICT.
- `a2_audio_assets.listening_id` SET NULL. `global_chat_messages.reply_to_id` SET NULL.
- `teacher_courses` → enrollments, interests, reviews (→ reports) CASCADE; `special_lessons` → signups and its `video_rooms` (→ participants, events)
  CASCADE; deleting a TEACHER user cascades all of them (accounts are deactivated, never deleted, in normal operation).
- `student_writing_versions` CASCADE from `student_writings` / `writings`; `vocabulary_user_words` CASCADE from
  `vocabularies`; `vocabularies.dictionary_entry_id` SET NULL.
