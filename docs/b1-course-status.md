# B1 course: state (2026-11-30, on production)

Task (owner): finish B1 on the same system as A2 ("to`liq 20-darsgacha yukla tayyorla"); Hören audio and keys come through the admin panel.

## Sources

- Book: `D:\Nemis Tili Video dars\B1  darslar 29-48 (20)\` (PDF = lessons 1–15, DOCX + lesson 16; `B1 Hören\` = audio of lessons 1–10).
- `backend/app/scripts/vizu_deutsch_b1/`: `unterricht_01–16.py` from the book, `unterricht_17–20.py` written by VIZU from the table of
  contents (no pages exist; source `vizu`), `grammar_extra.py` + `uz.py` = VIZU practice. Build → `app/data/vizu_deutsch_b1/*.json`.

## Production (overlay 40, backup `/var/backups/vizu/pre-b1-course-20261129-222052`)

| | Lessons 1–16 | Lessons 17–20 |
|---|---|---|
| Wortschatz, Grammatik, Schreiben, Sprechen, Übungen, Abschlusstest | published | drafts |
| Einführung / Zusammenfassung texts | published | not imported (run the import again without `--skip-kompetenz`) |
| Lesen | 1 of 65 published (lesson 1); the others HELD: VIZU-derived key | 8 drafts |
| Hören | 41 drafts: 17 with book audio (lessons 1–10), keys incomplete or held; 11–16 no audio | 4 drafts, script = transcript, no audio |

One exercise of lesson 7 (E-Books) is held: the book's sentence 1 is cut off. Lesson titles from lesson 7 on were replaced by the book's
(old rows: `b1-lessons-before.jsonl` in the backup dir).

## Waiting for the owner

1. Lesen: check the keys in Admin → Lösung and publish (or order a publish of all VIZU keys as they are).
2. Hören: upload audio for lessons 11–20, set / verify the keys, publish.
3. Lessons 17–20: read them in the admin panel; then publish the import batches and add the competency texts.

## Re-import

`python -m app.scripts.import_vizu_deutsch_a1 --level B1 --modules … [--dry-run]` skips existing content_ids. Never `--replace` on
production once the owner has uploaded audio / keys or students have attempts.
