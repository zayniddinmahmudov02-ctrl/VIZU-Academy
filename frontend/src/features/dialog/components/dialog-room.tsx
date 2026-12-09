"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { ArrowLeft, Ear, Keyboard, Languages, Loader2, Maximize2, Mic, MicOff, Minimize2, Send, Square, Volume2, VolumeX, X } from "lucide-react";

import { BotAvatar, StudentAvatar } from "@/features/dialog/components/characters";
import FeedbackPanel from "@/features/dialog/components/feedback-panel";
import ReportView from "@/features/dialog/components/report-view";
import { Scene } from "@/features/dialog/components/scenes";
import { useDialogRoom, type Notice } from "@/features/dialog/hooks/use-dialog-room";
import type { Phase } from "@/features/dialog/lib/flow";
import "@/features/dialog/dialog.css";
import { useTranslation } from "@/lib/i18n/use-translation";
import { cn } from "@/lib/utils";

const card = "rounded-card bg-surface-card p-4 shadow-[var(--shadow-card)] ring-1 ring-surface-border";
const primary = "inline-flex min-h-11 items-center justify-center gap-2 rounded-lg bg-accent-blue px-4 py-2 text-sm font-semibold text-white hover:opacity-90 disabled:opacity-50";
const secondary = "inline-flex min-h-11 items-center justify-center gap-2 rounded-lg bg-surface-card px-4 py-2 text-sm font-semibold text-text-primary ring-1 ring-surface-border hover:bg-surface-hover disabled:opacity-50";

const STATUS: Record<Phase, string> = {
  loading: "dialog.stLoading",
  intro: "dialog.stIntro",
  bot_speaking: "dialog.stBot",
  ready: "dialog.stReady",
  listening: "dialog.stListening",
  processing: "dialog.stProcessing",
  accepted: "dialog.stAccepted",
  retry: "dialog.stRetry",
  completed: "dialog.stCompleted",
  error: "dialog.stError",
};

const NOTICE_TEXT: Record<Exclude<Notice, null>, string> = {
  no_speech: "dialog.noSpeech",
  mic_denied: "dialog.micDenied",
  mic_unsupported: "dialog.micUnsupported",
  upload_failed: "dialog.uploadFailed",
  stt_unavailable: "dialog.sttUnavailable",
  daily_limit: "dialog.dailyLimit",
  audio_error: "dialog.audioError",
  rejected: "dialog.answerRejected",
  stale: "dialog.stale",
};

/** /dialog/[slug]: the animated conversation scene. All decisions (accepted / retry / done) come from the server; this component only shows them and runs the microphone. */
export default function DialogRoom({ slug }: { slug: string }) {
  const { t, language } = useTranslation();
  const uz = language !== "de";
  const room = useDialogRoom(slug);
  const { phase, view, studentTurn, progress, result, notice } = room;
  const rootRef = useRef<HTMLDivElement>(null);
  const [fullscreen, setFullscreen] = useState(false);
  const [showUz, setShowUz] = useState(true);
  const [typeOpen, setTypeOpen] = useState(false);
  const [draft, setDraft] = useState("");
  const canFullscreen = typeof document !== "undefined" && Boolean(document.fullscreenEnabled);

  useEffect(() => {
    const onChange = () => setFullscreen(document.fullscreenElement === rootRef.current);
    document.addEventListener("fullscreenchange", onChange);
    return () => document.removeEventListener("fullscreenchange", onChange);
  }, []);

  const toggleFullscreen = useCallback(() => {
    if (document.fullscreenElement) void document.exitFullscreen();
    else void rootRef.current?.requestFullscreen?.().catch(() => undefined);
  }, []);

  const { startListening, stopRecording, cancelRecording, sendText, load } = room;
  // keyboard: Space starts / stops the microphone, Escape cancels the recording
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      const typing = target && (target.tagName === "INPUT" || target.tagName === "TEXTAREA" || target.tagName === "BUTTON" || target.tagName === "A");
      if (e.key === "Escape" && phase === "listening") {
        e.preventDefault();
        cancelRecording();
      } else if (e.code === "Space" && !typing) {
        if (phase === "listening") {
          e.preventDefault();
          stopRecording();
        } else if (phase === "ready" && !room.typedMode) {
          e.preventDefault();
          void startListening();
        }
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [phase, room.typedMode, startListening, stopRecording, cancelRecording]);

  // a stale session (another device moved on) is reloaded from the server
  useEffect(() => {
    if (notice !== "stale") return;
    const timer = window.setTimeout(() => void load(false), 1200);
    return () => window.clearTimeout(timer);
  }, [notice, load]);

  const submitTyped = (e: React.FormEvent) => {
    e.preventDefault();
    const text = draft.trim();
    if (!text) return;
    setDraft("");
    void sendText(text);
  };

  // ---- non-room states -------------------------------------------------------------------------------------------------------------------------
  if (phase === "loading") {
    return <div className="vd-root mx-auto h-64 w-full max-w-5xl animate-pulse rounded-card bg-surface-hover" aria-busy="true" data-testid="dialog-loading" />;
  }
  if (phase === "error") {
    return (
      <div className={cn("vd-root mx-auto max-w-xl space-y-3 text-center", card)} role="alert" data-testid="dialog-error">
        <p className="text-sm text-danger">{room.loadError === "TOPIC_NOT_FOUND" ? t("dialog.topicNotFound") : t("dialog.loadError")}</p>
        <div className="flex justify-center gap-3">
          <button type="button" className={primary} onClick={() => room.reload(false)}>{t("dialog.retryLoad")}</button>
          <Link href="/dialog" className={secondary}>{t("dialog.back")}</Link>
        </div>
      </div>
    );
  }
  if (phase === "completed") {
    return (
      <div className="vd-root">
        <ReportView report={room.report} score={room.score} rewardVc={room.rewardVc} onAgain={() => room.reload(true)} />
      </div>
    );
  }

  const topic = view?.session.topic;
  const title = topic ? (uz ? topic.title_uz : topic.title_de) : "";
  const total = progress?.student_turns ?? 0;
  const done = progress?.turns_done ?? 0;
  const percent = progress?.percent ?? 0;
  const listening = phase === "listening";
  const busy = phase === "processing";
  const showTyping = phase !== "intro" && (room.typedMode || typeOpen || room.mic === "denied" || room.mic === "unsupported" || notice === "stt_unavailable");
  const interactive = phase === "ready" || phase === "listening";
  const caption = room.caption;
  const lastStudent = [...room.log].reverse().find((l) => l.who === "student");
  const noticeKey = notice ? NOTICE_TEXT[notice] : null;

  return (
    <div ref={rootRef} className={cn("vd-root mx-auto w-full max-w-5xl space-y-3", fullscreen && "vd-fullscreen p-3")} data-testid="dialog-room" data-phase={phase} data-scene={topic?.scene_key} data-mic={room.mic}>
      {/* top bar */}
      <div className="flex flex-wrap items-center gap-2">
        <Link href="/dialog" prefetch={false} className="inline-flex min-h-11 items-center gap-1.5 rounded-lg px-2 text-sm font-semibold text-text-secondary hover:bg-surface-hover" title={t("dialog.leaveHint")} data-testid="dialog-leave">
          <ArrowLeft size={18} aria-hidden="true" /> <span className="max-sm:sr-only">{t("dialog.leave")}</span>
        </Link>
        <div className="min-w-0 flex-1">
          <h1 className="truncate text-base font-extrabold text-text-primary sm:text-lg">{title}</h1>
          <div className="flex items-center gap-2" aria-label={t("dialog.progressLabel")}>
            <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-surface-hover" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={percent}>
              <div className="h-full bg-accent-blue transition-all" style={{ width: `${percent}%` }} data-testid="dialog-progress-bar" />
            </div>
            <span className="shrink-0 text-xs text-text-muted" data-testid="dialog-progress">{total ? t("dialog.turnOf", { a: Math.min(done + 1, total), b: total }) : ""}</span>
          </div>
        </div>
        <button type="button" onClick={() => setShowUz((s) => !s)} aria-pressed={showUz} className={cn(secondary, "px-3")} title={t(showUz ? "dialog.hideUz" : "dialog.showUz")} data-testid="dialog-toggle-uz">
          <Languages size={16} aria-hidden="true" />
        </button>
        <button type="button" onClick={() => room.setSound(!room.sound)} aria-pressed={room.sound} className={cn(secondary, "px-3")} title={t(room.sound ? "dialog.soundOn" : "dialog.soundOff")} data-testid="dialog-toggle-sound">
          {room.sound ? <Volume2 size={16} aria-hidden="true" /> : <VolumeX size={16} aria-hidden="true" />}
        </button>
        {canFullscreen && (
          <button type="button" onClick={toggleFullscreen} className={cn(secondary, "px-3")} title={t(fullscreen ? "dialog.exitFullscreen" : "dialog.fullscreen")} data-testid="dialog-fullscreen">
            {fullscreen ? <Minimize2 size={16} aria-hidden="true" /> : <Maximize2 size={16} aria-hidden="true" />}
          </button>
        )}
      </div>

      {/* scene with the two characters */}
      <div className="vd-stage" data-testid="dialog-stage">
        <Scene sceneKey={topic?.scene_key ?? "intro"} />
        <div className="vd-actor vd-actor-bot"><BotAvatar mood={room.mood.bot} /></div>
        <div className="vd-actor vd-actor-student"><StudentAvatar mood={room.mood.student} /></div>
        {caption && phase !== "intro" && (
          <div className="vd-bubble vd-bubble-bot" data-testid="dialog-bot-bubble" aria-live="polite">
            <strong>{caption.de}</strong>
            {showUz && caption.uz && <small>{caption.uz}</small>}
          </div>
        )}
        {lastStudent && (phase === "accepted" || phase === "retry" || phase === "processing") && (
          <div className="vd-bubble vd-bubble-student" data-testid="dialog-student-bubble">{lastStudent.de}</div>
        )}
      </div>

      {/* status line */}
      <p className="flex flex-wrap items-center justify-center gap-x-3 gap-y-1 text-center text-sm font-semibold text-text-primary" role="status" aria-live="polite" data-testid="dialog-status">
        {busy && <Loader2 size={16} className="animate-spin" aria-hidden="true" />}
        {listening && <Ear size={16} className="text-danger" aria-hidden="true" />}
        <span>{t(STATUS[phase])}</span>
        {view && phase !== "intro" && (
          <span className="text-xs font-normal text-text-muted" data-testid="dialog-voice-mode">
            {t(room.voiceMode === "server" ? "dialog.voiceServer" : room.voiceMode === "browser" ? "dialog.voiceBrowser" : "dialog.voiceSilent")}
          </span>
        )}
      </p>

      {/* intro: microphone explanation */}
      {phase === "intro" && (
        <div className={cn(card, "space-y-3 text-center")} data-testid="dialog-intro">
          <h2 className="text-lg font-bold text-text-primary">{t("dialog.introTitle")}</h2>
          <p className="mx-auto max-w-2xl text-sm text-text-secondary">{t("dialog.introMic")}</p>
          <p className="mx-auto max-w-2xl text-xs text-text-muted">{t("dialog.introSteps")}</p>
          <p className="text-xs text-text-muted">{t("dialog.privacy")}</p>
          {notice && noticeKey && <p className="text-sm text-warning" role="alert" data-testid="dialog-notice">{t(noticeKey)}</p>}
          <div className="flex flex-wrap justify-center gap-3">
            <button type="button" className={primary} onClick={() => void room.begin(true)} data-testid="dialog-start-mic">
              <Mic size={18} aria-hidden="true" /> {t("dialog.allowMic")}
            </button>
            <button type="button" className={secondary} onClick={() => void room.begin(false)} data-testid="dialog-start-typed">
              <Keyboard size={18} aria-hidden="true" /> {t("dialog.typeInstead")}
            </button>
            {done > 0 && (
              <button type="button" className={secondary} onClick={() => room.reload(true)} data-testid="dialog-restart">{t("dialog.restart")}</button>
            )}
          </div>
        </div>
      )}

      {/* the student's turn */}
      {phase !== "intro" && studentTurn && (
        <div className={cn(card, "space-y-3")} data-testid="dialog-turn" data-kind={studentTurn.kind} data-position={studentTurn.position}>
          <div>
            {studentTurn.target_de && (
              <p className="text-lg font-bold text-text-primary" data-testid="dialog-turn-target">{studentTurn.target_de}</p>
            )}
            {(uz || !studentTurn.target_de) && <p className="text-sm text-text-secondary" data-testid="dialog-turn-instruction">{studentTurn.instruction_uz}</p>}
          </div>

          {result && (phase === "accepted" || phase === "retry" || phase === "ready" || phase === "listening" || phase === "bot_speaking") && <FeedbackPanel result={result} />}

          {noticeKey && (
            <div className="space-y-2 rounded-lg bg-warning/10 p-3 text-sm text-text-primary ring-1 ring-warning/30" role="alert" data-testid="dialog-notice" data-notice={notice}>
              <p>{t(noticeKey)}</p>
              <div className="flex flex-wrap gap-2">
                {(notice === "mic_denied") && <button type="button" className={secondary} onClick={() => void room.requestMic()} data-testid="dialog-mic-retry"><Mic size={16} aria-hidden="true" /> {t("dialog.micRetry")}</button>}
                {room.canResend && <button type="button" className={secondary} onClick={() => void room.resend()} data-testid="dialog-resend"><Send size={16} aria-hidden="true" /> {t("dialog.resend")}</button>}
                {notice === "stale" && <button type="button" className={secondary} onClick={() => void room.load(false)}>{t("dialog.reloadNow")}</button>}
              </div>
            </div>
          )}

          {/* microphone controls */}
          {(interactive || busy) && room.mic !== "unsupported" && !room.typedMode && (
            <div className="flex flex-col items-center gap-2" data-testid="dialog-mic-panel">
              {listening ? (
                <>
                  <div className="h-2 w-full max-w-xs overflow-hidden rounded-full bg-surface-hover" aria-label={t("dialog.micLevel")}>
                    <div className="vd-level h-full bg-danger" style={{ transform: `scaleX(${Math.max(0.04, room.level)})` }} data-testid="dialog-level" />
                  </div>
                  <p className="flex items-center gap-2 text-xs font-semibold text-danger" data-testid="dialog-recording"><span className="size-2 animate-pulse rounded-full bg-danger" aria-hidden="true" /> {t("dialog.recording")}</p>
                  <div className="flex flex-wrap justify-center gap-3">
                    <button type="button" className={cn(primary, "vd-mic-btn bg-danger")} data-recording="true" onClick={stopRecording} data-testid="dialog-mic-stop">
                      <Square size={16} aria-hidden="true" /> {t("dialog.micStop")}
                    </button>
                    <button type="button" className={secondary} onClick={cancelRecording} data-testid="dialog-mic-cancel"><X size={16} aria-hidden="true" /> {t("dialog.cancel")}</button>
                  </div>
                </>
              ) : (
                <div className="flex flex-wrap justify-center gap-3">
                  <button type="button" className={cn(primary, "vd-mic-btn")} disabled={busy} onClick={() => void startListening()} data-testid="dialog-mic-start">
                    <Mic size={18} aria-hidden="true" /> {t("dialog.micStart")}
                  </button>
                  <button type="button" className={secondary} disabled={busy} onClick={() => void room.replay()} data-testid="dialog-replay"><Volume2 size={16} aria-hidden="true" /> {t("dialog.replay")}</button>
                </div>
              )}
            </div>
          )}

          {/* VIZU-Bot is still talking (or its voice is slow): the student can go on without waiting */}
          {phase === "bot_speaking" && !room.typedMode && room.mic !== "unsupported" && (
            <div className="flex justify-center">
              <button type="button" className={secondary} onClick={() => void room.skipSpeech()} data-testid="dialog-skip-speech"><Mic size={16} aria-hidden="true" /> {t("dialog.skipSpeech")}</button>
            </div>
          )}

          {/* typed fallback */}
          {showTyping && !busy && !listening && (
            <form onSubmit={submitTyped} className="flex flex-col gap-2 sm:flex-row" data-testid="dialog-typed-form">
              <input value={draft} onChange={(e) => setDraft(e.target.value)} maxLength={300} lang="de" autoComplete="off" autoCapitalize="sentences" placeholder={t("dialog.typePlaceholder")}
                     className="min-h-11 flex-1 rounded-lg bg-surface-bg px-3 text-sm text-text-primary ring-1 ring-surface-border focus:outline-none focus:ring-2 focus:ring-accent-blue" data-testid="dialog-typed-input" />
              <button type="submit" className={primary} disabled={!draft.trim()} data-testid="dialog-typed-send"><Send size={16} aria-hidden="true" /> {t("dialog.send")}</button>
            </form>
          )}

          <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-text-muted">
            <span>{t("dialog.hintKeys")}</span>
            <span className="flex flex-wrap gap-2">
              {interactive && room.typedMode && <button type="button" className="font-semibold text-accent-blue" onClick={() => void room.replay()} data-testid="dialog-replay-typed">{t("dialog.replay")}</button>}
              {phase === "ready" && !room.typedMode && room.mic !== "unsupported" && (
                <button type="button" className="inline-flex items-center gap-1 font-semibold text-accent-blue" onClick={() => setTypeOpen((o) => !o)} data-testid="dialog-toggle-typing"><Keyboard size={14} aria-hidden="true" /> {t("dialog.typeAnswer")}</button>
              )}
              {room.typedMode && room.mic !== "unsupported" && (
                <button type="button" className="inline-flex items-center gap-1 font-semibold text-accent-blue" onClick={room.toggleTyped} data-testid="dialog-use-voice">
                  {room.mic === "denied" ? <MicOff size={14} aria-hidden="true" /> : <Mic size={14} aria-hidden="true" />} {t("dialog.useVoice")}
                </button>
              )}
            </span>
          </div>
        </div>
      )}

      {/* conversation so far */}
      {room.log.length > 0 && (
        <ol className={cn(card, "max-h-56 space-y-1.5 overflow-y-auto text-sm")} role="log" aria-label="Dialog" data-testid="dialog-log">
          {room.log.map((l) => (
            <li key={l.id} className={cn("flex gap-2", l.who === "student" && "justify-end")} data-who={l.who}>
              <span className={cn("max-w-[85%] rounded-xl px-3 py-1.5", l.who === "student" ? (l.tone === "bad" ? "bg-warning/15" : "bg-accent-blue/10") : "bg-surface-hover")}>
                <span className="block text-[10px] font-bold uppercase text-text-muted">{t(l.who === "student" ? "dialog.you" : "dialog.botName")}</span>
                {l.de}
                {showUz && l.uz && <span className="block text-xs text-text-muted">{l.uz}</span>}
              </span>
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}
