# B1 course: state (2026-11-30, on production)

Task (owner): finish B1 on the same system as A2, all 20 lessons from the book; Hören audio and keys come through the admin panel.

## Sources

- Book: `D:\Nemis Tili Video dars\B1  darslar 29-48 (20)\VIZU-Deutsch B1.pdf` — **410 pages, lessons 1–20** (17–20 = pp. 315–409; page
  pictures of 294–410 in `D:\vz_tmp\b1\pdfpages\`). `B1 Hören\` = audio of lessons 1–10.
- `backend/app/scripts/vizu_deutsch_b1/`: `unterricht_01–20.py`, `grammar_extra.py` + `uz.py` = VIZU practice. Build →
  `app/data/vizu_deutsch_b1/*.json`. Book defects are listed in each file's docstring.

## Production (overlay 41; Lesen keys: backup `/var/backups/vizu/pre-b1-lesen-keys-20261130-110739`)

| Part | State (lessons 1–20) |
| --- | --- |
| Wortschatz, Grammatik, Schreiben, Sprechen, Übungen, Abschlusstest, texts | published (one exercise of lesson 7 held: sentence 1 cut off) |
| Lesen | all 88 tasks published, 387 keys verified (compared with the texts, `app/scripts/b1_lesen_keys.py`) |
| Hören | 57 drafts: 17 with book audio (lessons 1–10), keys incomplete or held; lessons 11–20 without audio |

## Waiting for the owner

1. Book errors found: p.13 printed answers 2 and 7 are ungrammatical (corrected to weil / da); p.325 Ingo is judged from a cut-off letter.
2. Hören: upload audio for lessons 11–20, set / verify the keys, publish.

## Re-import

`python -m app.scripts.import_vizu_deutsch_a1 --level B1 --modules … [--dry-run]` skips existing content_ids. Never `--replace` once the
owner has uploaded audio / keys or students have attempts in that lesson.
After a fresh import of the B1 documents run `b1_lesen_keys plan` / `apply --confirm <id>` again (the corrections live in that script).
