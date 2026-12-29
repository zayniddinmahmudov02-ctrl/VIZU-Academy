"use client";

import { useEffect, useRef, useState } from "react";
import { Mic, RotateCcw, Square, Upload } from "lucide-react";
import { useQueryClient } from "@tanstack/react-query";

import { useWegLayout } from "@/components/lesson-player/common/weg-context";
import { submitSpeakingRecording } from "@/features/lessons/services/speaking-submission-service";
import { submitWriting } from "@/features/lessons/services/writing-submission-service";
import type { B1Block } from "@/features/b1-book/types";
import { useTranslation } from "@/lib/i18n/use-translation";

import AiResult, { submissionKey, useOwnSubmission } from "./ai-result";
import { useB1Answers } from "./b1-answers";
import { GermanChars } from "./german-chars";

export const wordCount = (text: string) => (text.trim() ? text.trim().split(/\s+/).length : 0);

export interface Recording { blob: Blob; seconds: number; extension: string }

const EXTENSIONS = ["mp3", "m4a", "wav", "ogg", "webm"]; // what the server stores
const MAX_SECONDS = 300; // when the task does not say (the server's limit of a book task)

const clock = (seconds: number) => `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;

/** Why the server refused a hand-in, as a translation key. */
function sendErrorKey(err: unknown): string {
  // recordings go through axios (`response.data`), texts through fetch (`data`)
  const failed = err as { data?: { message?: unknown }; response?: { data?: { message?: unknown } } };
  const message = String(failed?.response?.data?.message ?? failed?.data?.message ?? "");
  if (message === "RECORDING_TOO_LONG") return "lessons.recordingTooLong";
  if (message === "MAX_ATTEMPTS_REACHED") return "lessons.maxAttemptsReached";
  if (message === "EVALUATION_IN_PROGRESS") return "lessons.aiPending";
  if (message.startsWith("Unsupported audio type")) return "weg.b1FileType";
  if (message.startsWith("Audio exceeds")) return "weg.b1FileTooBig";
  return "weg.b1SendError";
}

/** Microphone recording or an audio file of the student; the hand-in itself is done by the panel. */
function VoiceRecorder({ id, disabled, maxSeconds, onChange }: { id: string; disabled: boolean; maxSeconds: number; onChange: (r: Recording | null) => void }) {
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
      // the recording ends by itself at the longest length the server accepts
      timer.current = setInterval(() => { elapsed.current += 1; setSecs(elapsed.current); if (elapsed.current >= maxSeconds) stop(); }, 1000);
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
  return (
    <div className="rounded-xl border border-[var(--lv)]/30 bg-[color-mix(in_srgb,var(--lv)_6%,#fff)] p-3" data-testid="b1-voice" data-for={id}>
      <div className="flex flex-wrap items-center gap-3">
        {state === "rec" ? (
          <button type="button" onClick={stop} data-testid="b1-voice-stop" className="inline-flex items-center gap-2 rounded-lg bg-red-600 px-4 py-2 font-bold text-white"><Square className="h-4 w-4" aria-hidden />{t("weg.b1RecStop")} · <span className="whitespace-nowrap">{clock(secs)} / {clock(maxSeconds)}</span></button>
        ) : (
          <button type="button" onClick={start} disabled={disabled} data-testid="b1-voice-start" className="inline-flex items-center gap-2 rounded-lg bg-[var(--lv)] px-4 py-2 font-bold text-white disabled:opacity-60">
            {state === "done" ? <RotateCcw className="h-4 w-4" aria-hidden /> : <Mic className="h-4 w-4" aria-hidden />}{state === "done" ? t("weg.b1RecAgain") : t("weg.b1RecStart")}
          </button>
        )}
        {state !== "rec" && (
          <label className={`inline-flex cursor-pointer items-center gap-2 rounded-lg border-2 border-[var(--lv)] px-3 py-2 text-sm font-bold text-[var(--lv)] ${disabled ? "pointer-events-none opacity-60" : ""}`}>
            <Upload className="h-4 w-4" aria-hidden />{t("weg.b1UploadAudio")}
            <input type="file" accept="audio/*,.mp3,.m4a,.wav,.ogg,.webm" className="sr-only" data-testid="b1-voice-file" onChange={(e) => { pick(e.target.files?.[0]); e.target.value = ""; }} />
          </label>
        )}
        {state === "denied" && <span className="text-sm text-red-600">{t("weg.b1RecDenied")}</span>}
      </div>
      {url && state === "done" && <audio controls src={url} className="mt-3 h-10 w-full" />}
    </div>
  );
}

/** The small panel next to a book page: voice (Frage, Sprechen) and / or text, word counter, Yuborish. The hand-in goes through the existing
 * writing / speaking pipeline (teacher panel, notification, 100 points); the Musterlösung opens only after the server knows about it.
 * A new version may be sent while the task has attempts left (3 for an AI-checked one); it replaces the previous result. */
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
  const { data: own } = useOwnSubmission(task);
  const [again, setAgain] = useState(false);
  const [round, setRound] = useState(0); // a new round starts with an empty recorder
  const used = own?.attempt_count ?? 0;
  const allowed = task?.max_attempts ?? 1;
  // as the server allows it: an AI-checked task after its result (or a failed check) while attempts remain, a teacher-graded one only when sent back
  const canSendAgain = sent && Boolean(own) && (task?.ai
    ? ["GRADED", "EVALUATION_FAILED", "NEEDS_REVISION"].includes(own?.status ?? "") && used < allowed
    : own?.status === "NEEDS_REVISION");
  const open = !sent || again;

  function startAgain() {
    setRecording(null);
    setError(null);
    setRound((n) => n + 1);
    setAgain(true);
  }
  function cancelAgain() {
    if (!block.voice && own?.answer_text !== undefined) setAnswer(block.id, own.answer_text); // back to what was sent
    setError(null);
    setAgain(false);
  }

  async function send() {
    if (!task) return;
    setError(null);
    if (block.voice && !recording) { setError(t("weg.b1NeedAudio")); return; }
    if (!block.voice && !text.trim()) { setError(t("weg.b1EmptyText")); return; }
    setBusy(true);
    try {
      const result = block.voice && recording
        ? await submitSpeakingRecording(task.id, recording.blob, recording.seconds, recording.extension)
        : await submitWriting(task.id, text, true);
      queryClient.setQueryData(submissionKey(task), result);
      setAgain(false);
      refresh();
      if (section === "schreiben" || section === "sprechen") onSubmitted?.(section);
    } catch (err) {
      setError(t(sendErrorKey(err)));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-3 rounded-2xl border border-[var(--lv)]/30 bg-white p-4 shadow-md" data-testid="b1-response" data-for={block.id} data-kind={block.kind} data-sent={sent ? "1" : "0"}>
      <h4 className="text-lg font-extrabold text-[var(--lv)]">{block.title}</h4>
      {block.voice && <VoiceRecorder key={round} id={block.id} disabled={!open || busy} maxSeconds={task?.max_seconds || MAX_SECONDS} onChange={setRecording} />}
      {open && <GermanChars target={field} value={text} onChange={(v) => setAnswer(block.id, v)} className="flex-wrap" />}
      <label className="block text-sm font-semibold text-[#41506f]">{block.voice ? t("weg.b1Note") : t("weg.b1Answer")}
        <textarea ref={field} value={text} onChange={(e) => setAnswer(block.id, e.target.value)} rows={block.voice ? 4 : 12} disabled={!open} data-testid="b1-response-text"
                  className="mt-1 w-full rounded-xl border-2 border-[var(--lv)]/30 bg-white p-3 text-base font-normal text-[#14203f] outline-none focus:border-[var(--lv)] disabled:bg-[#f3f5fa]" />
      </label>
      {again && <p className="text-sm font-semibold text-amber-700" data-testid="b1-again-hint">{t("weg.b1AgainHint")}</p>}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-sm font-semibold text-[#6b7694]" data-testid="b1-words">{t("weg.b1Words", { n: words })}</span>
        <div className="flex flex-wrap gap-2">
          {again && <button type="button" onClick={cancelAgain} disabled={busy} data-testid="b1-again-cancel" className="rounded-lg border-2 border-[var(--lv)] px-4 py-2 text-sm font-bold text-[var(--lv)] disabled:opacity-60">{t("lessons.confirmNo")}</button>}
          <button type="button" onClick={() => void send()} disabled={!open || busy || !task} data-testid="b1-submit"
                  className="rounded-lg bg-[var(--lv)] px-5 py-2 font-bold text-white disabled:opacity-60">{busy ? t("weg.b1Sending") : t("weg.b1Submit")}</button>
        </div>
      </div>
      {!task && <p className="text-sm text-[#6b7694]" data-testid="b1-no-task">{t("weg.b1NoTask")}</p>}
      {error && <p className="text-sm font-semibold text-red-600" role="alert" data-testid="b1-error">{error}</p>}
      {sent && (
        <div className="space-y-2 border-t border-[var(--lv)]/20 pt-3" data-testid="b1-model">
          {!task?.ai && <p className="font-bold text-emerald-700">{t("weg.b1Sent")}</p>}
          {task?.ai && <AiResult task={task} />}
          {own?.status === "NEEDS_REVISION" && own.feedback && <p className="text-sm font-semibold text-amber-700" data-testid="b1-feedback">{own.feedback}</p>}
          <div className="flex flex-wrap items-center justify-between gap-2">
            {task?.ai && used > 0 && <span className="text-sm font-semibold text-[#6b7694]" data-testid="b1-attempts">{t("lessons.attemptOf", { n: used, max: allowed })}</span>}
            {canSendAgain && !again && (
              <button type="button" onClick={startAgain} data-testid="b1-again" className="inline-flex items-center gap-2 rounded-lg border-2 border-[var(--lv)] px-4 py-2 text-sm font-bold text-[var(--lv)]">
                <RotateCcw className="h-4 w-4" aria-hidden />{t("weg.b1SendAgain")}
              </button>
            )}
          </div>
          {block.model && block.model.length > 0 && (<>
            <h5 className="font-extrabold text-[var(--lv)]">{t("weg.b1Model")}</h5>
            {renderModel(block.model)}
          </>)}
        </div>
      )}
    </div>
  );
}
