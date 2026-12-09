"""Measures the offline Dialog speech recogniser (services/dialog/vosk_stt.py) against recordings whose spoken text is known. Read-only: no database, no network, nothing is stored.

    python -m app.scripts.dialog_stt_eval --manifest manifest.tsv --audio-dir <dir> [--limit 300] [--seed 1] [--max-words 8] [--out report.json]

Manifest: tab separated, column 1 = audio file (relative to --audio-dir; WAV / MP3 / anything ffmpeg reads), column 2 = the exact text that was spoken.

Reported (all computed with the SAME word normalisation and the SAME acceptance rule the live Dialog uses: `pronunciation.words` / `evaluate.judge_repeat` with the default thresholds):
* word accuracy  = 100 x (1 - (substitutions + deletions + insertions) / reference words), floored at 0  (the usual WER, shown as accuracy)
* sentence exact = the recogniser returned exactly the spoken words
* accepted       = share of recordings of the CORRECT sentence that the Dialog would accept at once (outcome ACCEPT); the other outcomes are listed
* false accepted = share accepted when the recording is judged against ANOTHER sentence (should be ~0)
* speed          = decode seconds and real-time factor (decode time / audio length)

The numbers describe ONLY the recordings given. Recordings of real learners (accent, noise, phones) will score lower than clean read speech: measure those too before trusting a figure."""

import argparse
import json
import random
import statistics
import sys
import time
from pathlib import Path

from app.services.dialog import config, evaluate, settings_store, vosk_stt
from app.services.dialog import pronunciation as pron


def _edits(ref: list[str], hyp: list[str]) -> int:
    prev = list(range(len(hyp) + 1))
    for i, r in enumerate(ref, 1):
        cur = [i]
        for j, h in enumerate(hyp, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (r != h)))
        prev = cur
    return prev[-1]


def _bucket(n: int) -> str:
    return "1-3 words" if n <= 3 else "4-6 words" if n <= 6 else "7+ words"


def run(manifest: Path, audio_dir: Path, limit: int, seed: int, max_words: int, out: Path | None, show_misses: int = 0) -> dict:
    if not vosk_stt.available():
        raise SystemExit("vosk is not usable: install the `vosk` package and set DIALOG_VOSK_MODEL_PATH to the model directory")
    rows = []
    for line in manifest.read_text(encoding="utf-8").splitlines():
        cols = line.split("\t")
        if len(cols) >= 2 and cols[1].strip() and (audio_dir / cols[0]).is_file() and len(pron.words(cols[1])) <= max_words:
            rows.append((audio_dir / cols[0], cols[1].strip()))
    random.Random(seed).shuffle(rows)
    rows = rows[:limit]
    if len(rows) < 2:
        raise SystemExit("fewer than 2 usable recordings in the manifest")
    th = settings_store.thresholds(config.DEFAULTS)
    vosk_stt.transcribe_pcm(b"\x00\x00" * 1600)  # load the model before timing

    heard, secs, audio_secs = [], [], []
    for path, _ in rows:
        pcm = vosk_stt.to_pcm(path.read_bytes(), "audio/wav" if path.suffix.lower() == ".wav" else "audio/mpeg")
        t0 = time.perf_counter()
        res = vosk_stt.transcribe_pcm(pcm)
        secs.append(time.perf_counter() - t0)
        audio_secs.append(len(pcm) / 32000)
        heard.append(res)

    ref_words = errors = exact = accepted = 0
    outcomes: dict[str, int] = {}
    per_bucket: dict[str, list[int]] = {}
    false_accepted = 0
    for k, ((_, ref), res) in enumerate(zip(rows, heard)):
        r, h = pron.words(ref), pron.words(res.text)
        ref_words += len(r)
        errors += _edits(r, h)
        exact += r == h
        verdict, _ = evaluate.judge_repeat(res.text, res.confidence, [ref], None, None, th)
        outcomes[verdict.outcome] = outcomes.get(verdict.outcome, 0) + 1
        ok = verdict.outcome == config.ACCEPT
        if not ok and show_misses > 0:
            show_misses -= 1
            print(f"MISS  said: {ref}\n      heard: {res.text}", file=sys.stderr)
        accepted += ok
        per_bucket.setdefault(_bucket(len(r)), []).append(int(ok))
        other = rows[(k + 7) % len(rows)][1]  # judged against a different sentence
        if pron.words(other) != r:
            false_accepted += evaluate.judge_repeat(res.text, res.confidence, [other], None, None, th)[0].outcome == config.ACCEPT

    n = len(rows)
    report = {
        "recordings": n,
        "reference_words": ref_words,
        "word_accuracy_pct": round(max(0.0, 100 * (1 - errors / ref_words)), 1),
        "sentence_exact_pct": round(100 * exact / n, 1),
        "accepted_pct": round(100 * accepted / n, 1),
        "outcomes": outcomes,
        "accepted_pct_by_length": {b: round(100 * sum(v) / len(v), 1) for b, v in sorted(per_bucket.items())},
        "false_accepted_pct": round(100 * false_accepted / n, 1),
        "mean_confidence": round(statistics.mean(r.confidence for r in heard if r.confidence is not None), 3),
        "mean_audio_seconds": round(statistics.mean(audio_secs), 2),
        "mean_decode_seconds": round(statistics.mean(secs), 3),
        "p95_decode_seconds": round(sorted(secs)[int(0.95 * (n - 1))], 3),
        "real_time_factor": round(sum(secs) / sum(audio_secs), 3),
        "thresholds": th,
        "model": vosk_stt.model_dir().name,
        "seed": seed,
    }
    if out:
        out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--manifest", type=Path, required=True)
    ap.add_argument("--audio-dir", type=Path, required=True)
    ap.add_argument("--limit", type=int, default=300)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--max-words", type=int, default=100)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--show-misses", type=int, default=0, help="print the first N recordings the Dialog would not accept (said vs heard)")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    report = run(a.manifest, a.audio_dir, a.limit, a.seed, a.max_words, a.out, a.show_misses)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
