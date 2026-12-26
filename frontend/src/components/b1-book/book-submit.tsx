"use client";

import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";

import { submitWriting } from "@/features/lessons/services/writing-submission-service";
import { submitB1Section } from "@/features/b1-book/services/b1-book-service";
import type { B1Block } from "@/features/b1-book/types";
import { useTranslation } from "@/lib/i18n/use-translation";

import AiResult from "./ai-result";
import { useB1Answers } from "./b1-answers";

/** End of Lesen / Hören (closed questions, graded on the server) and of Grammatik (free sentences, checked by the AI): the hand-in button. */
export function SubmitBar({ block }: { block: Extract<B1Block, { type: "submit" }> }) {
  const { t } = useTranslation();
  const { lessonId, answers, closed, tasks, refresh, saveNow, saving } = useB1Answers();
  const queryClient = useQueryClient();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // a Grammatik of free sentences is a written hand-in (has a task); every other submit block closes a section that is graded on the server
  const isGrammar = block.section === "grammatik" && Boolean(block.task);
  const state = isGrammar ? undefined : closed[block.section];
  const task = isGrammar ? tasks[block.task as string] : undefined;
  const sent = isGrammar ? Boolean(task?.submitted) : Boolean(state?.submitted);

  async function send() {
    setError(null);
    setBusy(true);
    try {
      if (isGrammar) {
        if (!task) return;
        const lines = (block.cells ?? []).map((id, i) => `${i + 1}) ${(answers[id] ?? "").trim()}`).filter((l) => l.length > 3);
        if (lines.length === 0) { setError(t("weg.b1EmptyText")); return; }
        await submitWriting(task.id, lines.join("\n"), true);
        void queryClient.invalidateQueries({ queryKey: ["writing-submission", task.id] });
      } else {
        // the server grades the saved cells and then locks them: the last answers have to arrive first
        if (!(await saveNow())) throw new Error("B1_NOT_SAVED");
        await submitB1Section(lessonId, block.section);
      }
      refresh();
    } catch {
      setError(t("weg.b1SendError"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[var(--lv)]/30 bg-white p-4 shadow-sm" data-testid="b1-submit-bar" data-section={block.section} data-sent={sent ? "1" : "0"}>
      <div className={`min-w-0 text-sm font-semibold text-[#41506f] ${sent && task?.ai ? "w-full" : ""}`}>
        {sent ? (
          state?.graded
            ? <span className="text-base font-extrabold text-[var(--lv)]" data-testid="b1-closed-score">{t("weg.b1ClosedScore", { c: state.correct ?? 0, n: state.total ?? 0 })}</span>
            : !task?.ai && <span className="text-emerald-700" data-testid="b1-sent">{isGrammar ? t("weg.b1Sent") : t("weg.b1ClosedSent")}</span>
        ) : <span>{saving ? "…" : t("weg.b1SaveHint")}</span>}
        {sent && task?.ai && <AiResult task={task} />}
        {error && <p className="mt-1 text-red-600" role="alert" data-testid="b1-error">{error}</p>}
        {isGrammar && !task && <p className="mt-1 text-[#6b7694]" data-testid="b1-no-task">{t("weg.b1NoTask")}</p>}
      </div>
      <button type="button" onClick={() => void send()} disabled={sent || busy || (isGrammar && !task)} data-testid="b1-section-submit"
              className="rounded-lg bg-[var(--lv)] px-5 py-2 font-bold text-white disabled:opacity-60">{busy ? t("weg.b1Sending") : t("weg.b1CloseSection")}</button>
    </div>
  );
}
