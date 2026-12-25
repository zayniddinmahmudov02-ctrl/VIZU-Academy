"use client";

import { useEffect, useRef, useState } from "react";
import { Mic, RotateCcw, Square, Upload } from "lucide-react";
import { useQuery, useQueryClient } from "@tanstack/react-query";

import AiEvaluationCard, { type AiEvaluationResult } from "@/components/lesson-player/common/ai-evaluation-card";
import { useWegLayout } from "@/components/lesson-player/common/weg-context";
import { getMySpeakingSubmission, retrySpeakingEvaluation, submitSpeakingRecording } from "@/features/lessons/services/speaking-submission-service";
import { getMyWritingSubmission, retryWritingEvaluation, submitWriting } from "@/features/lessons/services/writing-submission-service";
import type { B1Block, B1TaskState } from "@/features/b1-book/types";
import { useTranslation } from "@/lib/i18n/use-translation";

import { useB1Answers } from "./b1-answers";
import { GermanChars } from "./german-chars";

export const wordCount = (text: string) => (text.trim() ? text.trim().split(/\s+/).length : 0);

export interface Recording { blob: Blob; seconds: number; extension: string }

const EXTENSIONS = ["mp3", "m4a", "wav", "ogg", "webm", "aac"];

/** Microphone recording or an audio file of the student; the hand-in itself is done by the panel. */
function VoiceRecorder({ id, disabled, onChange }: { id: string; disabled: boolean; onChange: (r: Recording | null) => void }) {
  const { t } = useTranslation();
  const [state, setState] = useState<"idle" | "rec" | "done" | "denied">("idle");
  const [url, setUrl] = useState<string | null>(null);
  const [secs, setSecs] = useState(0);
  const rec = useRef<MediaRecorder | null>(null);
  const chunks = useRef<Blob[]>([]);
  const timer = useRef<ReturnType<typeof setInterval> | null>(null);
  const elapsed = useRef(0);

  useEffect(() => () => { if (timer.current) clearInterval(timer.current); rec.current?.stream.getTracks().forEach((tr) => tr.stop()); }, []);

  const show = (blob: Blob, seconds: number, extension: string) => {
    setUrl((old) => { if (old) URL.revokeObjectURL(old); return URL.createObjectURL(blob); });
    setState("done");
    onChange({ blob, seconds, extension });
  };

  async function start() {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mr = new MediaRecorder(stream);
      chunks.current = [];
      mr.ondataavailable = (e) => { if (e.data.size) chunks.current.push(e.data); };
      mr.onstop = () => {
        stream.getTracks().forEach((tr) => tr.stop());
        const type = mr.mimeType || "audio/webm";
        show(new Blob(chunks.current, { type }), elapsed.current, type.includes("mp4") ? "m4a" : type.includes("ogg") ? "ogg" : "webm");
      };
      rec.current = mr;
      mr.start();
      elapsed.current = 0;
      setSecs(0);
      timer.current = setInterval(() => { elapsed.current += 1; setSecs(elapsed.current); }, 1000);
      setState("rec");
    } catch {
      setState("denied");
    }
  }
  function stop() {
    if (timer.current) clearInterval(timer.current);
    rec.current?.stop();
  }
  function pick(file: File | undefined) {
    const ext = (file?.name.split(".").pop() ?? "").toLowerCase();
    if (!file || !EXTENSIONS.includes(ext)) return;
    show(file, 0, ext);
  }
  const mmss = `${Math.floor(secs / 60)}:${String(secs % 60).padStart(2, "0")}`;
  return (
    <div className="rounded-xl border border-[var(--lv)]/30 bg-[color-mix(in_srgb,var(--lv)_6%,#fff)] p-3" data-testid="b1-voice" data-for={id}>
      <div className="flex flex-wrap items-center gap-3">
        {state === "rec" ? (
          <button type="button" onClick={stop} data-testid="b1-voice-stop" className="inline-flex items-center gap-2 rounded-lg bg-red-600 px-4 py-2 font-bold text-white"><Square className="h-4 w-4" aria-hidden />{t("weg.b1RecStop")} · {mmss}</button>
        ) : (
          <button type="button" onClick={start} disabled={disabled} data-testid="b1-voice-start" className="inline-flex items-center gap-2 rounded-lg bg-[var(--lv)] px-4 py-2 font-bold text-white disabled:opacity-60">
            {state === "done" ? <RotateCcw className="h-4 w-4" aria-hidden /> : <Mic className="h-4 w-4" aria-hidden />}{state === "done" ? t("weg.b1RecAgain") : t("weg.b1RecStart")}
          </button>
        )}
        {state !== "rec" && (
          <label className={`inline-flex cursor-pointer items-center gap-2 rounded-lg border-2 border-[var(--lv)] px-3 py-2 text-sm font-bold text-[var(--lv)] ${disabled ? "pointer-events-none opacity-60" : ""}`}>
            <Upload className="h-4 w-4" aria-hidden />{t("weg.b1UploadAudio")}
            <input type="file" accept="audio/*,.mp3,.m4a,.wav,.ogg,.webm,.aac" className="sr-only" data-testid="b1-voice-file" onChange={(e) => { pick(e.target.files?.[0]); e.target.value = ""; }} />
          </label>
        )}
        {state === "denied" && <span className="text-sm text-red-600">{t("weg.b1RecDenied")}</span>}
      </div>
      {url && state === "done" && <audio controls src={url} className="mt-3 h-10 w-full" />}
    </div>
  );
}

/** Score and error analysis of a handed-in task that the AI checks: polled until the background evaluation has finished. */
function AiResult({ task }: { task: B1TaskState }) {
  const queryClient = useQueryClient();
  const [retrying, setRetrying] = useState(false);
  const writing = task.kind === "writing";
  const key = [writing ? "writing-submission" : "speaking-submission", task.id];
  const { data } = useQuery<{ status: string; score: number | null; ai_score?: number | null; ai_evaluation?: AiEvaluationResult | null; teacher_reviewed?: boolean } | null>({
    queryKey: key,
    queryFn: () => (writing ? getMyWritingSubmission(task.id) : getMySpeakingSubmission(task.id)),
    refetchInterval: (query) => (["SUBMITTED", "EVALUATING"].includes(query.state.data?.status ?? "") ? 3000 : false),
  });
  async function retry() {
    setRetrying(true);
    try {
      await (writing ? retryWritingEvaluation(task.id) : retrySpeakingEvaluation(task.id));
    } finally {
      await queryClient.invalidateQueries({ queryKey: key });
      setRetrying(false);
    }
  }
  if (!data) return null;
  return <AiEvaluationCard status={data.status} score={data.score} aiScore={data.ai_score ?? null} evaluation={data.ai_evaluation ?? null}
                           onRetry={() => void retry()} retrying={retrying} showTranscript={!writing} teacherReviewed={data.teacher_reviewed} />;
}

/** The small panel next to a book page: voice (Frage, Sprechen) and / or text, word counter, Yuborish. The hand-in goes through the existing
 * writing / speaking pipeline (teacher panel, notification, 100 points); the Musterlösung opens only after the server knows about it. */
export function ResponsePanel({ block, section, renderModel }: {
  block: Extract<B1Block, { type: "response" }>; section: string; renderModel: (blocks: B1Block[]) => React.ReactNode;
}) {
  const { t } = useTranslation();
  const { onSubmitted } = useWegLayout();
  const { answers, setAnswer, tasks, refresh } = useB1Answers();
  const task = tasks[block.id];
  const text = answers[block.id] ?? "";
  const sent = Boolean(task?.submitted);
  const [recording, setRecording] = useState<Recording | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const words = wordCount(text);
  const field = useRef<HTMLTextAreaElement>(null);
  const queryClient = useQueryClient();

  async function send() {
    if (!task) return;
    setError(null);
    if (block.voice && !recording) { setError(t("weg.b1NeedAudio")); return; }
    if (!block.voice && !text.trim()) { setError(t("weg.b1EmptyText")); return; }
    setBusy(true);
    try {
      if (block.voice && recording) await submitSpeakingRecording(task.id, recording.blob, recording.seconds, recording.extension);
      else await submitWriting(task.id, text, true);
      void queryClient.invalidateQueries({ queryKey: [block.voice ? "speaking-submission" : "writing-submission", task.id] });
      refresh();
      if (section === "schreiben" || section === "sprechen") onSubmitted?.(section);
    } catch {
      setError(t("weg.b1SendError"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-3 rounded-2xl border border-[var(--lv)]/30 bg-white p-4 shadow-md" data-testid="b1-response" data-for={block.id} data-kind={block.kind} data-sent={sent ? "1" : "0"}>
      <h4 className="text-lg font-extrabold text-[var(--lv)]">{block.title}</h4>
      {block.voice && <VoiceRecorder id={block.id} disabled={sent || busy} onChange={setRecording} />}
      {!sent && <GermanChars target={field} value={text} onChange={(v) => setAnswer(block.id, v)} className="flex-wrap" />}
      <label className="block text-sm font-semibold text-[#41506f]">{block.voice ? t("weg.b1Note") : t("weg.b1Answer")}
        <textarea ref={field} value={text} onChange={(e) => setAnswer(block.id, e.target.value)} rows={block.voice ? 4 : 12} disabled={sent} data-testid="b1-response-text"
                  className="mt-1 w-full rounded-xl border-2 border-[var(--lv)]/30 bg-white p-3 text-base font-normal text-[#14203f] outline-none focus:border-[var(--lv)] disabled:bg-[#f3f5fa]" />
      </label>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-sm font-semibold text-[#6b7694]" data-testid="b1-words">{t("weg.b1Words", { n: words })}</span>
        <button type="button" onClick={() => void send()} disabled={sent || busy || !task} data-testid="b1-submit"
                className="rounded-lg bg-[var(--lv)] px-5 py-2 font-bold text-white disabled:opacity-60">{busy ? t("weg.b1Sending") : t("weg.b1Submit")}</button>
      </div>
      {!task && <p className="text-sm text-[#6b7694]" data-testid="b1-no-task">{t("weg.b1NoTask")}</p>}
      {error && <p className="text-sm font-semibold text-red-600" role="alert" data-testid="b1-error">{error}</p>}
      {sent && (
        <div className="space-y-2 border-t border-[var(--lv)]/20 pt-3" data-testid="b1-model">
          {!task?.ai && <p className="font-bold text-emerald-700">{t("weg.b1Sent")}</p>}
          {task?.ai && <AiResult task={task} />}
          {block.model && block.model.length > 0 && (<>
            <h5 className="font-extrabold text-[var(--lv)]">{t("weg.b1Model")}</h5>
            {renderModel(block.model)}
          </>)}
        </div>
      )}
    </div>
  );
}
