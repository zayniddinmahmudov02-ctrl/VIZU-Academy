"""The five A1 dialogues of VIZU Dialog (written scripts, German + Uzbek). Each topic module defines `TOPIC`; the helpers below fix the shape so every turn has the same fields.

Turn kinds: bot (VIZU-Bot speaks), repeat (the student repeats the target sentence, accepted = alternative wordings), answer (a personalised answer: `accepted` are templates
with `{slot}` / `{*}`, `text_de` is the model answer shown after a failed attempt, `text_uz` tells the student what to say). Positions are numbered in order; `next_position` is the
explicit next state (None at the end). Bot lines may use `{slot|fallback}` to speak a value the student gave earlier."""


def bot(de: str, uz: str) -> dict:
    return {"speaker": "bot", "kind": "say", "text_de": de, "text_uz": uz}


def repeat(de: str, uz: str, accepted: list[str] | None = None, vocab: list[tuple[str, str]] | None = None, hint_de: str | None = None, hint_uz: str | None = None) -> dict:
    return {"speaker": "student", "kind": "repeat", "text_de": de, "text_uz": uz, "accepted": accepted or [], "vocab": [{"de": d, "uz": u} for d, u in vocab or []],
            "hint_de": hint_de or "Hör den Satz noch einmal und sprich ihn langsam nach.", "hint_uz": hint_uz or "Jumlani yana tinglang va sekin takrorlang."}


def answer(model_de: str, instruction_uz: str, templates: list[str], intent: str, hint_de: str, hint_uz: str, slot: str | None = None, vocab: list[tuple[str, str]] | None = None) -> dict:
    return {"speaker": "student", "kind": "answer", "text_de": model_de, "text_uz": instruction_uz, "accepted": templates, "intent": intent, "slot": slot,
            "hint_de": hint_de, "hint_uz": hint_uz, "vocab": [{"de": d, "uz": u} for d, u in vocab or []]}


def build(topic: dict) -> dict:
    """Number the turns and wire next_position."""
    turns = []
    for i, raw in enumerate(topic["turns"], start=1):
        turn = dict(raw)
        turn["position"] = i
        turn["next_position"] = i + 1 if i < len(topic["turns"]) else None
        turns.append(turn)
    return {**topic, "turns": turns}


from app.services.dialog.content import cafe, city, day, intro, supermarket  # noqa: E402 - the topic modules import the helpers above

TOPICS = [build(m.TOPIC) for m in (intro, cafe, supermarket, city, day)]
