"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { useBotVoice } from "@/features/dialog/hooks/use-bot-voice";
import { useRecorder } from "@/features/dialog/hooks/use-recorder";
import { clipsAfterAnswer, moods, newRequestId, phaseAfterAnswer, phaseAfterSpeech, type Clip, type Phase } from "@/features/dialog/lib/flow";
import type { AnswerResult, BotLine, Progress, Report, SessionView, StudentTurn } from "@/features/dialog/lib/types";
import { dialogErrorCode, isTransient, startSession, submitTextAnswer, submitVoiceAnswer } from "@/features/dialog/services/dialog-service";

export interface LogEntry {
  id: number;
  who: "bot" | "student" | "system";
  de: string;
  uz?: string;
  tone?: "ok" | "bad";
}

export type Notice = "no_speech" | "mic_denied" | "mic_unsupported" | "upload_failed" | "stt_unavailable" | "daily_limit" | "audio_error" | "rejected" | "stale" | null;

const botClips = (lines: BotLine[]): Clip[] => lines.map((b) => ({ key: b.audio, text: b.text_de, uz: b.text_uz }));
const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

/** The whole conversation flow of one VIZU Dialog room (state machine in `lib/flow.ts`):
 * bot speaks -> (audio ended) -> microphone starts by itself when the permission is granted -> answer is uploaded -> the SERVER evaluates ->
 * accepted: praise + next turn | retry: "Bitte wiederhole den Satz." + the sentence, microphone again. The client never decides progress or completion. */
export function useDialogRoom(slug: string) {
  const [view, setView] = useState<SessionView | null>(null);
  const [phase, setPhase] = useState<Phase>("loading");
  const [loadError, setLoadError] = useState<string | null>(null);
  const [studentTurn, setStudentTurn] = useState<StudentTurn | null>(null);
  const [progress, setProgress] = useState<Progress | null>(null);
  const [result, setResult] = useState<AnswerResult | null>(null);
  const [report, setReport] = useState<Report | null>(null);
  const [score, setScore] = useState<number | null>(null);
  const [rewardVc, setRewardVc] = useState<number | null>(null);
  const [log, setLog] = useState<LogEntry[]>([]);
  const [caption, setCaption] = useState<{ de: string; uz?: string } | null>(null);
  const [notice, setNotice] = useState<Notice>(null);
  const [typedMode, setTypedMode] = useState(false);
  const [sound, setSound] = useState(true);

  const recorder = useRecorder();
  const voice = useBotVoice(Boolean(view?.voice.server_audio), sound);

  const alive = useRef(true);
  const logId = useRef(0);
  const run = useRef(0); // bumped by every new flow so an older async flow stops
  const sessionId = useRef<string | null>(null);
  const turnRef = useRef<StudentTurn | null>(null);
  const lastClips = useRef<Clip[]>([]);
  const pendingUpload = useRef<{ wav: Blob; requestId: string; durationMs: number; position: number } | null>(null);
  const typedRef = useRef(false);
  const micRef = useRef(recorder.mic);
  const completedRef = useRef(false);
  // the newest handlers, for the async flows that call each other (a flow started in an older render must still use the current ones)
  const latest = useRef<{ handleResult?: (res: AnswerResult, flow: number) => Promise<void>; startListening?: () => Promise<void> }>({});

  useEffect(() => {
    micRef.current = recorder.mic;
  }, [recorder.mic]);

  const push = useCallback((entry: Omit<LogEntry, "id">) => {
    logId.current += 1;
    setLog((l) => [...l.slice(-60), { ...entry, id: logId.current }]);
  }, []);

  const setTurn = useCallback((turn: StudentTurn | null) => {
    turnRef.current = turn;
    setStudentTurn(turn);
  }, []);

  const finish = useCallback((rep: Report | null, sc: number | null) => {
    completedRef.current = true;
    setReport(rep);
    setScore(sc);
    setPhase("completed");
  }, []);

  // ---- microphone ---------------------------------------------------------------------------------------------------------------------------------

  const handleFailure = useCallback((err: unknown) => {
    const code = dialogErrorCode(err);
    if (code === "DAILY_LIMIT_REACHED") setNotice("daily_limit");
    else if (code === "STT_UNAVAILABLE") setNotice("stt_unavailable");
    else if (code === "NOT_CURRENT_TURN" || code === "SESSION_NOT_ACTIVE") setNotice("stale");
    else if (code.startsWith("AUDIO_")) setNotice("audio_error");
    else if (/^HTTP_(400|413|415|422)$/.test(code) || code.startsWith("REQUEST_ID_") || code === "TEXT_REQUIRED") {
      // a permanent validation error: sending the same recording again can only fail again -> drop it, the student records a new answer (new request id)
      pendingUpload.current = null;
      setNotice("rejected");
    } else setNotice("upload_failed");
    setPhase("ready");
  }, []);

  const submitVoice = useCallback(
    async (upload: { wav: Blob; requestId: string; durationMs: number; position: number }, flow: number) => {
      const id = sessionId.current;
      if (!id) return;
      setPhase("processing");
      setNotice(null);
      let lastError: unknown = null;
      for (let attempt = 0; attempt < 3; attempt++) {
        if (!alive.current || flow !== run.current) return;
        try {
          const res = await submitVoiceAnswer(id, { wav: upload.wav, position: upload.position, requestId: upload.requestId, durationMs: upload.durationMs });
          if (!alive.current || flow !== run.current) return;
          pendingUpload.current = null;
          await latest.current.handleResult?.(res, flow);
          return;
        } catch (err) {
          lastError = err;
          if (!isTransient(err)) break;
          await sleep(700 * (attempt + 1));
        }
      }
      if (!alive.current || flow !== run.current) return;
      handleFailure(lastError);
    },
    [handleFailure],
  );

  const startListening = useCallback(async () => {
    const turn = turnRef.current;
    if (!turn || completedRef.current) return;
    run.current += 1;
    const flow = run.current;
    voice.cancel();
    setNotice(null);
    setPhase("listening");
    const rec = await recorder.start();
    if (!alive.current || flow !== run.current) return;
    if (rec.reason === "cancelled") {
      setPhase("ready");
      return;
    }
    if (rec.reason === "error") {
      setNotice(micRef.current === "unsupported" ? "mic_unsupported" : "mic_denied");
      setPhase("ready");
      return;
    }
    if (!rec.wav) {
      setNotice("no_speech");
      setPhase("ready");
      return;
    }
    const upload = { wav: rec.wav, requestId: newRequestId(), durationMs: rec.durationMs, position: turn.position };
    pendingUpload.current = upload;
    await submitVoice(upload, flow);
  }, [recorder, submitVoice, voice]);

  /** Where the room goes when VIZU-Bot has finished speaking: the microphone starts by itself (permission granted), otherwise the manual controls are shown. */
  const afterSpeech = useCallback(
    async (flow: number, completed: boolean) => {
      if (!alive.current || flow !== run.current) return;
      const next = phaseAfterSpeech({ completed, hasStudentTurn: Boolean(turnRef.current), mic: micRef.current, typedMode: typedRef.current });
      if (next === "listening") await latest.current.startListening?.();
      else if (next === "completed") setPhase("completed");
      else setPhase("ready");
    },
    [],
  );

  // ---- speaking -----------------------------------------------------------------------------------------------------------------------------------

  const say = useCallback(
    async (clips: Clip[], flow: number, logBot: boolean): Promise<boolean> => {
      const id = sessionId.current;
      if (!id) return false;
      lastClips.current = clips;
      if (!clips.length) return true;
      const ok = await voice.speak(id, clips, (clip) => {
        if (!alive.current || flow !== run.current) return;
        setCaption({ de: clip.text, uz: clip.uz });
        if (logBot && clip.text) push({ who: "bot", de: clip.text, uz: clip.uz });
      });
      return ok && alive.current && flow === run.current;
    },
    [push, voice],
  );

  const handleResult = useCallback(
    async (res: AnswerResult, flow: number) => {
      setResult(res);
      setProgress(res.progress);
      const spoken = res.transcript;
      if (spoken) push({ who: "student", de: spoken, tone: res.accepted ? "ok" : "bad" });
      setPhase(phaseAfterAnswer(res));
      if (res.completed) {
        setReport(res.report ?? null);
        setScore(res.score ?? null);
        setRewardVc(res.reward_vc ?? null);
      }
      if (res.advance) setTurn(res.next.student_turn);
      const clips = clipsAfterAnswer(res);
      if (res.advance && res.next.bot_turns.length) {
        // the next lines are logged while they are spoken; the reaction phrases ("Sehr gut!") are shown as the caption only
        voice.prefetch(sessionId.current ?? "", res.next.bot_turns.map((b) => b.audio));
      }
      const botKeys = new Set(res.next.bot_turns.map((b) => b.audio));
      const ok = await voice.speak(sessionId.current ?? "", clips, (clip) => {
        if (!alive.current || flow !== run.current) return;
        setCaption({ de: clip.text, uz: clip.uz });
        if (clip.text && (botKeys.has(clip.key) || clip.key.startsWith("target-"))) push({ who: "bot", de: clip.text, uz: clip.uz });
      });
      lastClips.current = res.advance ? botClips(res.next.bot_turns) : clips;
      if (!alive.current || flow !== run.current || !ok) return;
      if (res.completed) {
        finish(res.report ?? null, res.score ?? null);
        return;
      }
      // a retry keeps its feedback on screen while the student tries again; a finished turn clears it
      if (res.advance) setResult((r) => (r === res ? null : r));
      await afterSpeech(flow, false);
    },
    [afterSpeech, finish, push, setTurn, voice],
  );


  // ---- public actions -----------------------------------------------------------------------------------------------------------------------------

  /** Loads (or resumes) the session; nothing is spoken before the student presses "start" (browsers need a click to play audio and to ask for the microphone). */
  const load = useCallback(
    async (restart = false) => {
      completedRef.current = false;
      run.current += 1;
      try {
        const v = await startSession(slug, restart);
        if (!alive.current) return;
        sessionId.current = v.session.id;
        setView(v);
        setLoadError(null);
        setProgress(v.session.progress);
        setLog([]);
        setResult(null);
        setNotice(null);
        setTurn(v.student_turn);
        lastClips.current = botClips(v.pending_bot);
        if (v.session.status === "completed") {
          finish(v.report ?? null, null);
        } else {
          setPhase("intro");
        }
      } catch (err) {
        if (!alive.current) return;
        setLoadError(dialogErrorCode(err));
        setPhase("error");
      }
    },
    [finish, setTurn, slug],
  );

  /** "Start": asks for the microphone (when not decided yet), then VIZU-Bot begins. */
  const begin = useCallback(
    async (useMic: boolean) => {
      if (!view) return;
      run.current += 1;
      const flow = run.current;
      if (useMic && micRef.current !== "granted") {
        const state = await recorder.requestPermission();
        micRef.current = state;
        if (!alive.current || flow !== run.current) return;
        if (state === "denied") setNotice("mic_denied");
        else if (state === "unsupported") setNotice("mic_unsupported");
      }
      if (!useMic) setTypedMode(true);
      typedRef.current = !useMic;
      setPhase("bot_speaking");
      const clips = botClips(view.pending_bot);
      voice.prefetch(view.session.id, clips.map((c) => c.key));
      const ok = await say(clips, flow, true);
      if (ok) await afterSpeech(flow, false);
    },
    [afterSpeech, recorder, say, view, voice],
  );

  /** "Nochmal hören": VIZU-Bot repeats its last lines. */
  const replay = useCallback(async () => {
    run.current += 1;
    const flow = run.current;
    recorder.cancel();
    setPhase("bot_speaking");
    setNotice(null);
    const ok = await say(lastClips.current, flow, false);
    if (ok) await afterSpeech(flow, false);
  }, [afterSpeech, recorder, say]);

  /** "Skip": the student does not wait for VIZU-Bot (slow or missing voice) and goes straight to answering; the bot's lines stay on screen. */
  const skipSpeech = useCallback(async () => {
    if (!turnRef.current) return;
    run.current += 1;
    const flow = run.current;
    voice.cancel();
    setNotice(null);
    await afterSpeech(flow, false);
  }, [afterSpeech, voice]);

  /** Reloads the session from the server (retry after an error, "restart"). */
  const reload = useCallback(
    (restart = false) => {
      setPhase("loading");
      void load(restart);
    },
    [load],
  );

  const stopRecording = useCallback(() => recorder.stop(), [recorder]);

  /** Cancels a running recording (nothing is sent). */
  const cancelRecording = useCallback(() => {
    recorder.cancel();
  }, [recorder]);

  const resend = useCallback(async () => {
    const upload = pendingUpload.current;
    if (!upload) return;
    run.current += 1;
    await submitVoice(upload, run.current);
  }, [submitVoice]);

  const sendText = useCallback(
    async (text: string) => {
      const turn = turnRef.current;
      const id = sessionId.current;
      const clean = text.trim();
      if (!turn || !id || !clean) return;
      run.current += 1;
      const flow = run.current;
      recorder.cancel();
      voice.cancel();
      setPhase("processing");
      setNotice(null);
      const requestId = newRequestId();
      let lastError: unknown = null;
      for (let attempt = 0; attempt < 3; attempt++) {
        if (!alive.current || flow !== run.current) return;
        try {
          const res = await submitTextAnswer(id, { text: clean, position: turn.position, requestId });
          if (!alive.current || flow !== run.current) return;
          await handleResult(res, flow);
          return;
        } catch (err) {
          lastError = err;
          if (!isTransient(err)) break;
          await sleep(600 * (attempt + 1));
        }
      }
      if (alive.current && flow === run.current) handleFailure(lastError);
    },
    [handleFailure, handleResult, recorder, voice],
  );

  const toggleTyped = useCallback(() => {
    setTypedMode((t) => {
      typedRef.current = !t;
      return !t;
    });
    recorder.cancel();
  }, [recorder]);

  const requestMic = useCallback(async () => {
    const state = await recorder.requestPermission();
    micRef.current = state;
    setNotice(state === "denied" ? "mic_denied" : state === "unsupported" ? "mic_unsupported" : null);
    if (state === "granted") {
      setTypedMode(false);
      typedRef.current = false;
    }
  }, [recorder]);

  // ---- lifecycle ----------------------------------------------------------------------------------------------------------------------------------

  useEffect(() => {
    latest.current = { handleResult, startListening };
  });

  useEffect(() => {
    alive.current = true;
    const timer = window.setTimeout(() => void load(false), 0);
    return () => {
      window.clearTimeout(timer);
      alive.current = false;
      run.current += 1;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [slug]);

  // leaving the tab or app ends the running recording and the bot's speech; the student continues with "Nochmal hören" / the mic button
  useEffect(() => {
    const onHide = () => {
      if (document.visibilityState !== "hidden") return;
      recorder.cancel();
      voice.cancel();
      setPhase((p) => (p === "listening" || p === "bot_speaking" || p === "accepted" || p === "retry" ? "ready" : p));
      run.current += 1;
    };
    document.addEventListener("visibilitychange", onHide);
    return () => document.removeEventListener("visibilitychange", onHide);
  }, [recorder, voice]);

  const mood = moods(phase, result?.outcome ?? null);

  return {
    view,
    phase,
    loadError,
    studentTurn,
    progress,
    result,
    report,
    score,
    rewardVc,
    log,
    caption,
    notice,
    typedMode,
    sound,
    setSound,
    mood,
    mic: recorder.mic,
    level: recorder.level,
    voiceMode: voice.mode,
    speaking: voice.speaking,
    begin,
    load,
    replay,
    skipSpeech,
    startListening,
    stopRecording,
    cancelRecording,
    resend,
    sendText,
    toggleTyped,
    requestMic,
    canResend: notice === "upload_failed" || notice === "stt_unavailable",
    reload,
  };
}
