# B1 course: state (2026-11-30, on production)

Task (owner): finish B1 on the same system as A2, all 20 lessons from the book; Hören audio and keys come through the admin panel.

## Sources

- Book: `D:\Nemis Tili Video dars\B1  darslar 29-48 (20)\VIZU-Deutsch B1.pdf` — **410 pages, lessons 1–20** (17–20 = pp. 315–409; page
  pictures of 294–410 in `D:\vz_tmp\b1\pdfpages\`). `B1 Hören\` = audio of lessons 1–10.
- `backend/app/scripts/vizu_deutsch_b1/`: `unterricht_01–20.py`, `grammar_extra.py` + `uz.py` = VIZU practice. Build →
  `app/data/vizu_deutsch_b1/*.json`. Book defects are listed in each file's docstring.

## Production (overlay 41, backup `/var/backups/vizu/pre-b1-book17-20-20261130-105531`)

| Part | State (lessons 1–20) |
| --- | --- |
| Wortschatz, Grammatik, Schreiben, Sprechen, Übungen, Abschlusstest, texts | published (one exercise of lesson 7 held: sentence 1 cut off) |
| Lesen | 1 of 88 published (lesson 1); the others held: VIZU derived the key from the text |
| Hören | 57 drafts: 17 with book audio (lessons 1–10), keys incomplete or held; lessons 11–20 without audio |

## Waiting for the owner

1. Lesen: check the keys in Admin → Lösung and publish (or order a publish of all VIZU keys as they are).
2. Hören: upload audio for lessons 11–20, set / verify the keys, publish.

## Re-import

`python -m app.scripts.import_vizu_deutsch_a1 --level B1 --modules … [--dry-run]` skips existing content_ids. Never `--replace` once the
owner has uploaded audio / keys or students have attempts in that lesson.
