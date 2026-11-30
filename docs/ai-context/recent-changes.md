# Recent changes

Newest first, about 10 entries (one row, ≤ 600 characters); move older ones to `recent-changes-archive.md` (create when needed).

| Date | Change | Modules | Key files / docs |
|---|---|---|---|
| 2026-11-30 | **Multilevel Modelltests 1–10 from the owner's PDF (overlay 42)**: 2–10 new DRAFT versions, Hören 35 questions, old results kept (archived versions), running attempts of changed tests cancelled (6), 7–10 Lesen keys from the texts; owner uploads audio, enters Hören keys, publishes | Vorbereitung Multilevel | `app/scripts/multilevel_new_version.py`, `docs/multilevel-modelltests.md` |
| 2026-11-30 | **B1 Lesen keys confirmed and published** (owner): 387 keys compared with the texts and marked verified, 87 tasks published; fixed two wrong printed answers of lesson 1 (p.13), word choice for the lesson 5 crossword, readable lesson 10 gaps | LMS, Lösung | `app/scripts/b1_lesen_keys.py` |
| 2026-11-30 | **B1 lessons 17–20 rebuilt from the book (overlay 41)**: PDF pages 315–409 (missed before: only 314 pages had been extracted); VIZU drafts replaced, all 20 lessons published, Lesen / Hören held | LMS | `docs/b1-course-status.md` |
| 2026-11-30 | **B1 course on production (overlay 40)**: lessons 1–16 from the book published, 17–20 VIZU drafts, Mehrfachauswahl + Satzbildung, B1 Schreiben rubric, 17 Hören audio files uploaded; VIZU-derived Lesen / Hören keys held until checked; paywall sheet above the header | LMS, Lesen / Hören, Schreiben | `docs/b1-course-status.md` |
| 2026-11-29 | **Dashboard recomposed for 100 % / 50 % zoom (deployed 2026-11-30, deploy 39)**: one screen from 1366 × 768, full width, banner 150–190 px, 44 px coloured buttons, compact cards / tools / streak | Student dashboard | `module-registry.md` §18 |
| 2026-11-29 | **Header search works (deployed 2026-11-29, deploy 38)**: pages, lessons, online courses, dictionary, books, films, songs, teachers through the existing student endpoints; keyboard + phone | Frontend & UI, Wörterbuch, Medien | `fe/features/search/`, `module-registry.md` §18 |
| 2026-11-29 | **Premium UI redesign of the student dashboard (deployed 2026-11-29, deploy 38)**: new colour / radius / shadow tokens, button system, sidebar, compact header (real user name instead of a hard-coded one, Ctrl + K), equal white cards, Next image banner, focus rings, reduced motion. Frontend only | Frontend & UI, Student dashboard | `module-registry.md` §18 |
| 2026-11-29 | **Overlay 37**: responsive Werbung banner picture (never cropped, bigger on bigger screens) | Student dashboard, Advertisements | `advertisement-banner-view.tsx` |
| 2026-11-29 | **Overlay 36**: dashboard quick buttons (Mein Lehrer/in, Online Kurslar, Lug'at) under the Werbung banner | Student dashboard | `module-registry.md` §18 |
| 2026-11-29 | **Overlay 35**: "Kursga yozilish" under every open course → payment window (whole card, receipt, admin approval → course group); card masking removed (owner) | Online Kurslar, My Teacher, VIZU Pay | `module-registry.md` §13d |
