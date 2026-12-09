"""Deterministic decisions of VIZU Dialog (Conversation + Pronunciation Evaluation agents): ACCEPT / RETRY_* for one attempt.

Rules (thresholds come from settings_store.thresholds):
* repeat turn  - nothing heard / low recognition confidence -> RETRY_AUDIO; words very different -> RETRY_ANSWER; right words but weak (word accuracy below the threshold, or
  the provider's pronunciation score below `min_pronunciation`) -> RETRY_PRONUNCIATION; otherwise ACCEPT. A different word order is RETRY_ANSWER.
* answer turn  - a template of the script matches (meaning + slot) -> ACCEPT; no template at all (open question) -> any real phrase is accepted; otherwise the optional tutor
  judges; without it the answer is RETRY_ANSWER. Weak provider pronunciation on a correct answer is RETRY_PRONUNCIATION.
Recognition confidence is only used to decide "speak again"; it is never reported as pronunciation. The LLM never decides completion: this module only returns a Verdict."""

from dataclasses import dataclass, field

from app.services.dialog import answers, config, tutor
from app.services.dialog import pronunciation as pron
from app.services.dialog.pronunciation import Assessment, ProviderPron

_NO_AUDIO = ("Ich habe dich nicht gut verstanden. Sprich bitte noch einmal, laut und deutlich.", "Sizni yaxshi tushunmadim. Iltimos, balandroq va aniqroq yana gapiring.")


@dataclass
class Verdict:
    outcome: str
    de: str
    uz: str
    slots: dict = field(default_factory=dict)
    accuracy: int | None = None
    corrected: str = ""
    by: str = "rules"  # rules | tutor

    @property
    def accepted(self) -> bool:
        return self.outcome == config.ACCEPT


def _heard_nothing(transcript: str, confidence: float | None, observations: dict | None, th: dict) -> bool:
    if not pron.words(transcript):
        return True
    if confidence is not None and confidence * 100 < th["min_confidence"]:
        return True
    return False


def _weak_provider(provider: ProviderPron | None, th: dict) -> bool:
    return provider is not None and provider.accuracy is not None and provider.accuracy < th["min_pronunciation"]


def judge_repeat(transcript: str, confidence: float | None, targets: list[str], provider: ProviderPron | None, observations: dict | None, th: dict, typed: bool = False) -> tuple[Verdict, Assessment]:
    """`targets` = the target sentence first, then its accepted variants; the best-matching one is the reference."""
    best = max(targets, key=lambda t: pron.compare(transcript, t).word_accuracy)
    assessment = pron.assess(transcript, best, provider, observations, typed=typed)
    if not typed and _heard_nothing(transcript, confidence, observations, th):
        return Verdict(config.RETRY_AUDIO, *_NO_AUDIO), assessment
    acc = assessment.word_accuracy or 0
    comp = pron.compare(transcript, best)
    if not typed and observations and str(observations.get("intelligibility", "")).lower() == "niedrig" and acc < th["accept_accuracy"]:
        return Verdict(config.RETRY_AUDIO, *_NO_AUDIO, accuracy=acc), assessment
    if not comp.order_ok:
        return Verdict(config.RETRY_ANSWER, "Die Wörter sind richtig, aber die Reihenfolge nicht. Hör den Satz noch einmal.", "Soʻzlar toʻgʻri, lekin tartibi emas. Jumlani yana tinglang.", accuracy=acc), assessment
    if acc < 40:
        return Verdict(config.RETRY_ANSWER, "Das war nicht ganz der Satz. Hör noch einmal zu.", "Bu jumla toʻliq emas edi. Yana quloq soling.", accuracy=acc), assessment
    exact_needed = len(pron.words(best)) < 8 and any(w.status in ("missing", "wrong") for w in comp.words)  # a short A1 sentence has no spare word
    if acc < th["accept_accuracy"] or exact_needed or (not typed and _weak_provider(provider, th)):
        bad = [w.expected for w in comp.words if w.status in ("missing", "wrong") and w.expected][:3]
        tail_de = f" Übe: {', '.join(bad)}." if bad else ""
        tail_uz = f" Mashq qiling: {', '.join(bad)}." if bad else ""
        return Verdict(config.RETRY_PRONUNCIATION, "Fast richtig! Achte auf die Aussprache." + tail_de, "Deyarli toʻgʻri! Talaffuzga eʼtibor bering." + tail_uz, accuracy=acc), assessment
    return Verdict(config.ACCEPT, "Das ist richtig!", "Bu toʻgʻri!", accuracy=acc), assessment


def judge_answer(transcript: str, confidence: float | None, turn, question: str, provider: ProviderPron | None, observations: dict | None, th: dict, typed: bool = False) -> tuple[Verdict, Assessment]:
    """`turn` = the student DialogTurn (accepted templates, intent, hint, model answer in text_de)."""
    templates = [t for t in (turn.accepted or []) if isinstance(t, str) and t.strip()]
    assessment = pron.assess(transcript, transcript, provider, observations, typed=typed)  # unscripted: the provider scores what was said
    if not typed and _heard_nothing(transcript, confidence, observations, th):
        return Verdict(config.RETRY_AUDIO, *_NO_AUDIO), assessment
    hint_de, hint_uz = (turn.hint_de or ""), (turn.hint_uz or "")
    found = answers.match(transcript, templates) if templates else None
    by = "rules"
    corrected = ""
    if found is None and not templates:
        if answers.is_free_answer(transcript):
            found = {}
    if found is None and templates and tutor.available():
        judged = tutor.judge(question, turn.intent or "free", transcript)
        if judged:
            by = "tutor"
            if judged["answers_question"] and judged["grammar_ok"]:
                found = {turn.slot: judged["slot_value"]} if turn.slot and judged["slot_value"] else {}
            elif judged["answers_question"]:
                corrected = judged["corrected"]
                return Verdict(config.RETRY_ANSWER, "Fast! Sag es so: " + (corrected or turn.text_de), judged["note_uz"] or "Deyarli! Mana shunday ayting.", corrected=corrected, by=by), assessment
    if found is None:
        return Verdict(config.RETRY_ANSWER, ("Das passt nicht ganz zur Frage. " + hint_de).strip(), ("Bu savolga toʻliq mos kelmadi. " + hint_uz).strip(), by=by), assessment
    if not typed and _weak_provider(provider, th):
        return Verdict(config.RETRY_PRONUNCIATION, "Die Antwort ist richtig, aber achte auf die Aussprache.", "Javob toʻgʻri, lekin talaffuzga eʼtibor bering.", slots=found, by=by), assessment
    return Verdict(config.ACCEPT, "Das ist richtig!", "Bu toʻgʻri!", slots=found, by=by), assessment


def turn_score(outcome: str, fails: int, typed: bool) -> int:
    """Score of one finished student turn (0-100): first try 100, each failed attempt -15 (min 55), assisted 25, typed answers are capped at 70 (no pronunciation measured)."""
    if outcome == config.ASSISTED:
        return 25
    score = max(55, 100 - 15 * fails)
    return min(score, 70) if typed else score
