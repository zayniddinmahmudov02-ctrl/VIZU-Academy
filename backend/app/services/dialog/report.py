"""Final report of a VIZU Dialog session (Progress Analytics agent, deterministic): everything is computed from what the SERVER stored, never from client numbers.

Pronunciation is reported honestly: `provider_avg` is the average of a real provider score (Azure) and is None when no provider measured it; `word_accuracy_avg` is how close
the recognised words were to the targets (a text-based proxy). `phoneme_level` is true only when a provider returned phoneme scores."""

from collections import Counter

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.dialog import DialogAttempt, DialogPronunciationAssessment, DialogSession, DialogTurn


def _avg(values: list[int]) -> int | None:
    values = [v for v in values if isinstance(v, (int, float))]
    return round(sum(values) / len(values)) if values else None


def build(db: Session, session: DialogSession, turns: list[DialogTurn]) -> dict:
    rows = db.execute(
        select(DialogAttempt, DialogPronunciationAssessment)
        .outerjoin(DialogPronunciationAssessment, DialogPronunciationAssessment.attempt_id == DialogAttempt.id)
        .where(DialogAttempt.session_id == session.id)
        .order_by(DialogAttempt.created_at)
    ).all()
    state = session.state or {}
    done = state.get("done", {})
    by_pos = {t.position: t for t in turns}
    voice_rows = [(a, p) for a, p in rows if a.input_mode == "voice"]
    provider_scores = [p.accuracy for a, p in voice_rows if p is not None and p.accuracy is not None and a.accepted]
    match_scores = [p.word_accuracy for a, p in rows if p is not None and p.word_accuracy is not None and a.accepted]

    issues, missed = Counter(), Counter()
    tips: dict[str, dict] = {}
    for _, p in rows:
        if p is None:
            continue
        for issue in p.issues or []:
            code = issue.get("code")
            if code:
                issues[code] += 1
                tips.setdefault(code, {"tip_de": issue.get("tip_de", ""), "tip_uz": issue.get("tip_uz", "")})
        for w in p.words or []:
            if isinstance(w, dict) and w.get("status") in ("missing", "wrong") and w.get("expected"):
                missed[w["expected"]] += 1
    common = [{"code": c, "count": n, **tips.get(c, {})} for c, n in issues.most_common(4)]
    hard_words = [w for w, _ in missed.most_common(6)]

    learned, seen = [], set()
    for pos in sorted(int(k) for k in done):
        turn = by_pos.get(pos)
        for item in (turn.vocab or []) if turn else []:
            if isinstance(item, dict) and item.get("de") and item["de"] not in seen:
                seen.add(item["de"])
                learned.append({"de": item["de"], "uz": item.get("uz", "")})

    total = session.student_turns or 1
    percent = round(100 * session.turns_done / total)
    recs_de, recs_uz = [], []
    if session.assisted:
        recs_de.append("Wiederhole die Sätze, bei denen VIZU-Bot helfen musste.")
        recs_uz.append("VIZU-Bot yordam bergan jumlalarni takrorlang.")
    if hard_words:
        recs_de.append("Übe diese Wörter laut: " + ", ".join(hard_words[:4]) + ".")
        recs_uz.append("Bu soʻzlarni baland ovozda mashq qiling: " + ", ".join(hard_words[:4]) + ".")
    for item in common[:2]:
        if item.get("tip_de"):
            recs_de.append(item["tip_de"])
            recs_uz.append(item.get("tip_uz", ""))
    if session.typed:
        recs_de.append("Einige Antworten wurden getippt: sprich sie beim nächsten Mal, damit die Aussprache bewertet wird.")
        recs_uz.append("Baʼzi javoblar yozib kiritildi: keyingi safar ularni ovoz bilan ayting, shunda talaffuz baholanadi.")
    if not recs_de:
        recs_de.append("Sehr gut! Probiere das nächste Thema oder wiederhole dieses Gespräch mit anderen Antworten.")
        recs_uz.append("Juda yaxshi! Keyingi mavzuni sinab koʻring yoki bu suhbatni boshqa javoblar bilan takrorlang.")

    return {
        "completion_percent": percent,
        "turns_total": session.student_turns,
        "turns_done": session.turns_done,
        "correct_first_try": session.first_try,
        "retries": session.retries,
        "assisted": session.assisted,
        "typed": session.typed,
        "score": session.score,
        "attempts": len(rows),
        "pronunciation": {
            "provider_avg": _avg(provider_scores),
            "word_accuracy_avg": _avg(match_scores),
            "basis": "provider" if provider_scores else "recognition_match",
            "phoneme_level": any(p is not None and p.phoneme_level for _, p in rows),
        },
        "common_mistakes": common,
        "words_to_practise": hard_words,
        "words_learned": learned[:24],
        "recommendations": {"de": recs_de[:4], "uz": recs_uz[:4]},
        "duration_seconds": session.duration_seconds,
    }
