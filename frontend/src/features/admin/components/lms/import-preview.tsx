"use client";

import { useState } from "react";
import Link from "next/link";
import { AlertTriangle, CheckCircle2, ChevronDown, XCircle } from "lucide-react";

import type { AdminQuestion } from "@/features/admin/services/lesson-skills-admin-service";
import { wordRange } from "@/features/lessons/services/writing-service";
import { SKILL_LABELS, type ImportItemReport, type ImportPreview, type SkillKey } from "@/features/admin/services/lms-service";
import { tx } from "@/lib/i18n/tx";

const TYPE_LABEL: Record<string, string> = {
  get MULTIPLE_CHOICE() { return tx("Multiple Choice"); },
  get TRUE_FALSE() { return tx("Richtig / Falsch"); },
  get MATCHING() { return tx("Zuordnung"); },
  get GAP_FILL() { return tx("Lückentext"); },
  get SHORT_ANSWER() { return tx("Kurzantwort"); },
};

export function skillLabel(skill: string | null | undefined) {
  return skill && skill in SKILL_LABELS ? SKILL_LABELS[skill as SkillKey] : (skill ?? "?");
}

function QuestionKey({ q }: { q: AdminQuestion }) {
  const c = q.config ?? {};
  if (q.question_type === "MATCHING") {
    const target = (id: string) => c.targets?.find((t) => t.id === id)?.text ?? id;
    return (
      <ul className="mt-1 space-y-0.5">
        {(c.items ?? []).map((i) => (
          <li key={i.id}>
            {i.id}. {i.text} → <b className="text-[var(--admin-accent)]">{c.pairs?.[i.id]}) {target(c.pairs?.[i.id] ?? "")}</b>
          </li>
        ))}
        {(c.targets ?? []).length > (c.items ?? []).length && (
          <li className="text-[var(--admin-text-muted)]">
            {tx("Distraktoren:")}{" "}{(c.targets ?? []).filter((t) => !Object.values(c.pairs ?? {}).includes(t.id)).map((t) => `${t.id}) ${t.text}`).join(", ")}
          </li>
        )}
      </ul>
    );
  }
  if (q.question_type === "GAP_FILL") {
    return (
      <div className="mt-1 space-y-0.5">
        <p className="italic">{c.text}</p>
        {Object.entries(c.gaps ?? {}).map(([id, g]) => (
          <p key={id}>
            [[{id}]] → <b className="text-[var(--admin-accent)]">{g.accepted.join(" | ")}</b>
            {g.options ? <span className="text-[var(--admin-text-muted)]">{" "}{tx("· Auswahl: {0}", g.options.join(", "))}</span> : null}
          </p>
        ))}
      </div>
    );
  }
  if (q.question_type === "MULTI_SELECT") {
    return (
      <ul className="mt-1 space-y-0.5">
        {(c.options ?? []).map((o) => (
          <li key={o.id} className={(c.correct ?? []).includes(o.id) ? "font-semibold text-[var(--admin-accent)]" : ""}>
            {o.id}) {o.text} {(c.correct ?? []).includes(o.id) && "✓"}
          </li>
        ))}
      </ul>
    );
  }
  if (q.question_type === "SHORT_ANSWER" || q.question_type === "WORD_ORDER") {
    return (
      <p className="mt-1">
        {tx("Akzeptiert: {0}", <b className="text-[var(--admin-accent)]">{(c.accepted ?? []).join(" | ")}</b>)}
      </p>
    );
  }
  return (
    <ul className="mt-1 space-y-0.5">
      {q.options.map((o, i) => (
        <li key={i} className={o.is_correct ? "font-semibold text-[var(--admin-accent)]" : ""}>
          {q.question_type === "TRUE_FALSE" ? "" : `${String.fromCharCode(65 + i)}) `}
          {o.text} {o.is_correct && "✓"}
        </li>
      ))}
    </ul>
  );
}

function Preview({ skill, p }: { skill: string | null; p: ImportPreview }) {
  const row = "text-xs text-[var(--admin-text-secondary)]";
  return (
    <div className="mt-3 space-y-3 border-t border-[var(--admin-border)] pt-3 text-sm text-[var(--admin-text-primary)]">
      {p.instruction && <p className={row}><b>{tx("Anweisung:")}</b> {p.instruction}</p>}
      {p.passages?.map((x, i) => (
        <div key={i} className="rounded-lg bg-white/[0.03] p-3">
          <p className="font-semibold">{x.title}</p>
          <p className="mt-1 whitespace-pre-line text-xs text-[var(--admin-text-secondary)]">{x.text}</p>
        </div>
      ))}
      {skill === "hoeren" && (
        <div className={row}>
          <p>{tx("{0}{1} (nach dem Import im Hören-Tab der Lektion hochladen)", <b>{tx("Audio:")}</b>, p.audio_hint ?? "—")}</p>
          {p.transcript && <p className="mt-1 whitespace-pre-line"><b>{tx("Transkript:")}</b> {p.transcript}</p>}
        </div>
      )}
      {p.questions && (
        <ol className="space-y-2">
          {p.questions.map((q, i) => (
            <li key={i} className="rounded-lg bg-white/[0.03] p-3 text-xs">
              <p className="text-sm">
                <b>{i + 1}.</b> {q.question}
                <span className="ml-2 text-[var(--admin-text-muted)]">
                  {TYPE_LABEL[q.question_type] ?? q.question_type} · {q.points} P.{q.passage && skill === "lesen" ? " " + tx("· Text {0}", q.passage) : ""}
                </span>
              </p>
              <QuestionKey q={q} />
              {q.explanation && <p className="mt-1 text-[var(--admin-text-muted)]">{tx("Erklärung: {0}", q.explanation)}</p>}
            </li>
          ))}
        </ol>
      )}
      {p.max_points !== undefined && <p className={row}>{tx("Summe: {0} Punkte → Ergebnis /100", p.max_points)}</p>}
      {p.prompt && <p className="whitespace-pre-line"><b>{tx("Aufgabe:")}</b> {p.prompt}</p>}
      {skill === "schreiben" && (
        <p className={row}>
          {tx("Textsorte: {0} · {1}{2}{3}{4}{5}", p.task_type, wordRange(p.min_words, p.max_words) ?? tx("ohne Wortgrenze"), wordRange(p.min_words, p.max_words) ? " " + tx("Wörter") : "", p.time_limit ? " " + tx("· {0} Min.", p.time_limit) : "", p.audience ? " " + tx("· An: {0}", p.audience) : "", p.support_phrases?.length ? " " + tx("· Redemittel: {0}", p.support_phrases.join(" / ")) : "")}
        </p>
      )}
      {skill === "sprechen" && (
        <div className={row}>
          <p>
            {p.response_type === "dialog" ? tx("Dialog") : tx("Monolog")} · {p.min_duration}–{p.max_duration}s
            {p.preparation_time ? " " + tx("· Vorbereitung {0}s", p.preparation_time) : ""}
            {p.topic ? " " + tx("· Thema: {0}", p.topic) : ""}
          </p>
          {p.speech_goal && <p>{tx("Sprechziel: {0}", p.speech_goal)}</p>}
        </div>
      )}
      {p.key_pending ? <p className="text-xs text-[var(--admin-warning)]">{tx("{0} Frage(n) ohne Lösung — nach dem Anhören festlegen.", p.key_pending)}</p> : null}
      {p.rules?.map((r, i) => (
        <div key={i} className="rounded-lg bg-white/[0.03] p-3">
          <p className="font-semibold">{tx("Regel: {0}", r.title)}</p>
          {/* sanitized by the server's validation */}
          <div className="prose-editor mt-1 max-h-60 overflow-auto text-xs text-[var(--admin-text-secondary)]" dangerouslySetInnerHTML={{ __html: r.html }} />
        </div>
      ))}
      {p.exercises?.map((ex, i) => (
        <div key={i} className="rounded-lg bg-white/[0.03] p-3 text-xs">
          <p className="text-sm font-semibold">
            {tx("Übung: {0}{1}", ex.title, <span className="font-normal text-[var(--admin-text-muted)]">{tx("· {0} Fragen · {1} P. · {2}", ex.questions.length, ex.max_points, ex.source === "book" ? tx("Buch") : "VIZU")}</span>)}
          </p>
          <ol className="mt-1 space-y-1">
            {ex.questions.map((q, n) => (
              <li key={n}>
                <b>{n + 1}.</b> {q.question} <span className="text-[var(--admin-text-muted)]">({TYPE_LABEL[q.question_type] ?? q.question_type})</span>
                <QuestionKey q={q} />
              </li>
            ))}
          </ol>
        </div>
      ))}
      {p.words && (
        <div className="rounded-lg bg-white/[0.03] p-3 text-xs">
          <p className="text-sm font-semibold">{tx("{0} Wörter{1}", p.words.length, p.auto_practice ? " " + tx("· automatische Übung: {0} Fragen", p.auto_practice) : "")}</p>
          <p className="mt-1 text-[var(--admin-text-secondary)]">
            {p.words.map((w) => `${w.article ? w.article + " " : ""}${w.word} — ${w.translation}`).join(" · ")}
          </p>
        </div>
      )}
      {p.rubric && (
        <p className={row}>
          {tx("Raster {0}:", p.rubric_is_default ? tx("(Standard des Niveaus)") : tx("(eigenes)"))}{" "}{p.rubric.map((c) => `${c.name} ${c.max}`).join(" · ")}
        </p>
      )}
    </div>
  );
}

/** One item of the validation report: status, target lesson, errors,
 * warnings and the normalised preview (incl. answer keys — admin only). */
export function ImportItemCard({ item }: { item: ImportItemReport }) {
  const [open, setOpen] = useState(false);
  const t = item.target;
  // Sprechen guiding questions are strings; Lesen/Hören questions objects
  const preview = item.preview;
  const speakingQuestions = (item.skill === "sprechen" || item.skill === "frage") && Array.isArray(preview?.questions)
    ? (preview?.questions as unknown as string[]) : null;
  const normalised = speakingQuestions && preview ? { ...preview, questions: undefined } : preview;
  return (
    <div
      className={`rounded-xl p-4 ring-1 ${item.valid ? "bg-white/[0.02] ring-[var(--admin-border)]" : "bg-[var(--admin-danger)]/[0.06] ring-[var(--admin-danger)]/40"}`}
      data-testid="import-item"
      data-valid={item.valid}
    >
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <p className="flex flex-wrap items-center gap-2 text-sm font-semibold text-[var(--admin-text-primary)]">
            {item.valid ? <CheckCircle2 size={15} className="text-[var(--admin-accent)]" /> : <XCircle size={15} className="text-[var(--admin-danger)]" />}
            <span className="rounded bg-white/[0.06] px-1.5 py-0.5 text-[11px] font-bold">{item.level ?? "?"}</span>
            <span className="rounded bg-[var(--admin-primary)]/15 px-1.5 py-0.5 text-[11px] font-bold text-[var(--admin-primary)]">{skillLabel(item.skill)}</span>
            <span className="break-all">{item.title ?? tx("(ohne Titel)")}</span>
          </p>
          <p className="mt-1 text-xs text-[var(--admin-text-muted)]">
            #{item.index + 1} · {item.content_id ?? tx("keine content_id")}
            {t && (
              <>
                {" "}{tx("· Modul {0} · Lektion {1}", t.module, t.lesson)}
                {t.lesson_id ? (
                  <>
                    {" "}(
                    <Link href={`/admin/lessons/${t.lesson_id}`} className="text-[var(--admin-primary)] hover:underline">
                      {t.lesson_title}
                    </Link>
                    )
                  </>
                ) : t.create ? (
                  " " + tx("(wird angelegt)")
                ) : null}
              </>
            )}
          </p>
        </div>
        {preview && (
          <button
            type="button"
            onClick={() => setOpen(!open)}
            className="inline-flex items-center gap-1 text-xs font-semibold text-[var(--admin-primary)]"
            aria-expanded={open}
            data-testid="import-item-toggle"
          >
            {tx("Vorschau")}{" "}<ChevronDown size={13} className={open ? "rotate-180 transition" : "transition"} />
          </button>
        )}
      </div>
      {item.skip && !item.errors.length && <p className="mt-2 text-xs text-[var(--admin-text-muted)]">{tx("Übersprungen: {0}", item.skip)}</p>}
      {item.errors.length > 0 && (
        <ul className="mt-2 space-y-0.5 text-xs text-[var(--admin-danger)]" data-testid="import-item-errors">
          {item.errors.map((e, i) => (
            <li key={i}>• {e}</li>
          ))}
        </ul>
      )}
      {item.warnings.length > 0 && (
        <ul className="mt-2 space-y-0.5 text-xs text-[var(--admin-warning)]">
          {item.warnings.map((w, i) => (
            <li key={i} className="flex gap-1">
              <AlertTriangle size={12} className="mt-0.5 shrink-0" /> {w}
            </li>
          ))}
        </ul>
      )}
      {open && normalised && (
        <>
          <Preview skill={item.skill} p={normalised} />
          {speakingQuestions && (
            <ol className="mt-2 list-decimal pl-5 text-xs text-[var(--admin-text-secondary)]">
              {speakingQuestions.map((q, i) => (
                <li key={i}>{q}</li>
              ))}
            </ol>
          )}
        </>
      )}
    </div>
  );
}
