"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Loader2, Mic, Send, SkipForward, Square } from "lucide-react";

import { LogoMark } from "@/components/common/logo";
import { useRecorder } from "@/features/voice-recorder/use-recorder";
import { useTranslation } from "@/lib/i18n/use-translation";
import { LEVELS, type Level } from "../services/ai-teacher-service";
import {
  getVoiceChatStatus,
  isVoiceTimeLimit,
  sendVoiceChatTurn,
  startVoiceChat,
  voiceChatErrorKey,
  voiceChatKeys,
  type VoiceChatReply,
  type VoiceChatSettings,
  type VoiceChatStatus,
  type VoiceClip,
} from "../services/voice-chat-service";
import {
  REPLY_LANGS,
  REPLY_LANG_STORAGE_KEY,
  VOICE_MODES,
  VOICE_SCENARIOS,
  faceFor,
  formatClock,
  historyPayload,
  normalizeEmotion,
  normalizeReplyLang,
  speechTag,
  timeState,
  type ReplyLang,
  type TeacherEmotion,
  type VoiceMode,
  type VoicePhase,
  type VoiceScenario,
  type VoiceTurn,
} from "../lib/voice-chat-model";
import { TeacherRobot } from "./vizu-teacher-robot";
import "../voice-chat.css";

type AudioCtor = typeof AudioContext;
const audioContextCtor = (): AudioCtor | null => {
  if (typeof window === "undefined") return null;
  const w = window as unknown as { AudioContext?: AudioCtor; webkitAudioContext?: AudioCtor };
  return w.AudioContext ?? w.webkitAudioContext ?? null;
};

const MODE_KEY: Record<VoiceMode, string> = { talk: "modeTalk", exam: "modeExam", coach: "modeCoach", role: "modeRole" };
const SCENARIO_KEY: Record<VoiceScenario, string> = {
  restaurant: "scRestaurant", doctor: "scDoctor", shop: "scShop", station: "scStation", hotel: "scHotel", interview: "scInterview", phone: "scPhone", neighbour: "scNeighbour",
};

/** VIZU-Teacher: spoken German conversation (the "Voice chat" tab). The server charges the daily 20 minutes; this component only records, plays and animates. */
export default function AiTeacherVoiceChat({ onOpenText }: { onOpenText: () => void }) {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const recorder = useRecorder();
  const status = useQuery({ queryKey: voiceChatKeys.status, queryFn: getVoiceChatStatus, retry: false, refetchOnWindowFocus: false });

  const [mode, setMode] = useState<VoiceMode>("talk");
  const [level, setLevel] = useState<Level>("A1");
  const [scenario, setScenario] = useState<VoiceScenario>("restaurant");
  const [auto, setAuto] = useState(true);
  // the DE / UZ choice is remembered on this device (the first render is the loading state, so reading it here cannot mismatch the server markup)
  const [replyLang, setReplyLang] = useState<ReplyLang>(() => {
    try {
      return typeof window === "undefined" ? "de" : normalizeReplyLang(window.localStorage.getItem(REPLY_LANG_STORAGE_KEY));
    } catch {
      return "de";
    }
  });
  const [session, setSession] = useState(false);
  const [phase, setPhase] = useState<VoicePhase>("idle");
  const [emotion, setEmotion] = useState<TeacherEmotion>("neutral");
  const [turns, setTurns] = useState<VoiceTurn[]>([]);
  const [notice, setNotice] = useState<string | null>(null);
  const [talkLoop, setTalkLoop] = useState(false);

  const settingsRef = useRef<VoiceChatSettings>({ mode, level, scenario, replyLang });
  const autoRef = useRef(auto);
  const turnsRef = useRef<VoiceTurn[]>([]);
  const runId = useRef(0);
  const silentRounds = useRef(0);
  const audioCtx = useRef<AudioContext | null>(null);
  const stopPlayback = useRef<(() => void) | null>(null);
  const raf = useRef(0);
  const robotRef = useRef<SVGSVGElement>(null);
  const remainingRef = useRef(0);
  const skipped = useRef(false);

  useEffect(() => {
    settingsRef.current = { mode, level, scenario, replyLang };
    autoRef.current = auto;
  }, [mode, level, scenario, auto, replyLang]);

  function chooseReplyLang(next: ReplyLang) {
    setReplyLang(next); // applies from the next answer; a running conversation goes on
    try {
      window.localStorage.setItem(REPLY_LANG_STORAGE_KEY, next);
    } catch {
      /* not remembered */
    }
  }

  const data: VoiceChatStatus | undefined = status.data;
  const remaining = data?.remaining_seconds ?? 0;
  useEffect(() => {
    remainingRef.current = remaining;
  }, [remaining]);
  const clock = timeState(remaining);
  const locked = !!data && remaining <= 0;
  const unavailable = !!data && (!data.llm || !data.stt);

  const stopAll = useCallback(() => {
    runId.current += 1;
    recorder.cancel();
    stopPlayback.current?.();
    cancelAnimationFrame(raf.current);
  }, [recorder]);

  // leaving the tab (unmount) stops the microphone, the voice and the loops; the audio context is closed
  useEffect(
    () => () => {
      runId.current += 1;
      stopPlayback.current?.();
      cancelAnimationFrame(raf.current);
      void audioCtx.current?.close().catch(() => undefined);
      audioCtx.current = null;
    },
    [],
  );

  async function ensureAudio() {
    const Ctor = audioContextCtor();
    if (!Ctor) return;
    audioCtx.current ??= new Ctor();
    if (audioCtx.current.state === "suspended") await audioCtx.current.resume().catch(() => undefined);
  }

  function setMouth(value: number | null) {
    const el = robotRef.current;
    if (!el) return;
    if (value === null) el.style.removeProperty("--mouth");
    else el.style.setProperty("--mouth", value.toFixed(2));
  }

  /** Plays what the teacher says, clip after clip (Uzbek explanation, then the German phrase). Resolves when it ends or is skipped. */
  async function playReply(reply: VoiceChatReply, id: number): Promise<void> {
    setPhase("speaking");
    setTalkLoop(false);
    skipped.current = false;
    for (const clip of reply.clips) {
      if (runId.current !== id || skipped.current) return;
      await playClip(clip, id);
    }
  }

  /** One clip: the server's WAV through Web Audio (the mouth follows its level), else the browser voice of that language. */
  async function playClip(clip: VoiceClip, id: number): Promise<void> {
    const ctx = audioCtx.current;
    if (clip.audio && ctx) {
      try {
        const bytes = Uint8Array.from(atob(clip.audio), (c) => c.charCodeAt(0));
        const buffer = await ctx.decodeAudioData(bytes.buffer);
        if (runId.current !== id) return;
        await new Promise<void>((resolve) => {
          const source = ctx.createBufferSource();
          source.buffer = buffer;
          const analyser = ctx.createAnalyser();
          analyser.fftSize = 512;
          source.connect(analyser);
          analyser.connect(ctx.destination);
          const samples = new Uint8Array(analyser.fftSize);
          let smooth = 0;
          const tick = () => {
            analyser.getByteTimeDomainData(samples);
            let sum = 0;
            for (const v of samples) sum += ((v - 128) / 128) ** 2;
            smooth = smooth * 0.55 + Math.min(1, Math.sqrt(sum / samples.length) * 5) * 0.45;
            setMouth(smooth);
            raf.current = requestAnimationFrame(tick);
          };
          const done = () => {
            cancelAnimationFrame(raf.current);
            setMouth(null);
            stopPlayback.current = null;
            resolve();
          };
          source.onended = done;
          stopPlayback.current = () => {
            skipped.current = true;
            source.onended = null;
            try {
              source.stop();
            } catch {
              /* already stopped */
            }
            done();
          };
          source.start();
          tick();
        });
        return;
      } catch {
        /* decoding failed: the browser voice reads the text */
      }
    }
    if (runId.current !== id) return;
    setTalkLoop(true);
    await new Promise<void>((resolve) => {
      const synth = typeof window !== "undefined" ? window.speechSynthesis : undefined;
      const done = () => {
        stopPlayback.current = null;
        setTalkLoop(false);
        resolve();
      };
      // no browser voice for this language (Uzbek is rare): the text on the stage is the answer, give it time to be read
      const tag = speechTag(clip.lang);
      const hasVoice = !!synth && synth.getVoices().some((v) => v.lang.toLowerCase().startsWith(tag.slice(0, 2)));
      if (!synth || (clip.lang !== "de" && !hasVoice)) {
        const timer = window.setTimeout(done, Math.max(1500, clip.text.split(/\s+/).length * 420));
        stopPlayback.current = () => {
          skipped.current = true;
          window.clearTimeout(timer);
          done();
        };
        return;
      }
      const utterance = new SpeechSynthesisUtterance(clip.text);
      utterance.lang = tag;
      utterance.rate = 0.95;
      utterance.onend = done;
      utterance.onerror = done;
      stopPlayback.current = () => {
        skipped.current = true;
        utterance.onend = null;
        utterance.onerror = null;
        synth.cancel();
        done();
      };
      synth.cancel();
      synth.speak(utterance);
    });
  }

  function applyReply(reply: VoiceChatReply) {
    const next: VoiceTurn[] = [...turnsRef.current];
    if (reply.transcript) next.push({ role: "user", text: reply.transcript });
    next.push({ role: "assistant", text: reply.german, uzbek: reply.uzbek, correction: reply.correction, emotion: normalizeEmotion(reply.emotion), replyLang: reply.reply_lang });
    turnsRef.current = next;
    setTurns(next);
    setEmotion(normalizeEmotion(reply.emotion));
    remainingRef.current = reply.usage.remaining_seconds;
    qc.setQueryData<VoiceChatStatus>(voiceChatKeys.status, (old) => (old ? { ...old, ...reply.usage } : old));
  }

  function fail(err: unknown) {
    if (isVoiceTimeLimit(err)) {
      void qc.invalidateQueries({ queryKey: voiceChatKeys.status });
      setNotice(null);
    } else {
      setNotice(t(voiceChatErrorKey(err)));
    }
    setPhase("idle");
  }

  async function afterReply(id: number) {
    if (runId.current !== id) return;
    if (remainingRef.current <= 0) {
      setSession(false);
      setPhase("idle");
      return;
    }
    if (autoRef.current) await listen(id);
    else setPhase("idle");
  }

  async function runTurn(blob: Blob, id: number) {
    setPhase("thinking");
    setNotice(null);
    try {
      const reply = await sendVoiceChatTurn(blob, settingsRef.current, historyPayload(turnsRef.current));
      if (runId.current !== id) return;
      applyReply(reply);
      await playReply(reply, id);
    } catch (err) {
      if (runId.current === id) fail(err);
      return;
    }
    await afterReply(id);
  }

  async function listen(id: number) {
    if (runId.current !== id) return;
    setNotice(null);
    setPhase("listening");
    const result = await recorder.start();
    if (runId.current !== id) return;
    if (result.wav) {
      silentRounds.current = 0;
      await runTurn(result.wav, id);
      return;
    }
    setPhase("idle");
    if (result.reason === "no_speech") {
      silentRounds.current += 1;
      setNotice(t("aiTeacher.voiceChat.noSpeech"));
      if (silentRounds.current < 2 && autoRef.current) await listen(id); // one more try, then wait for the learner
    } else if (result.reason === "error") {
      setNotice(t("aiTeacher.voiceChat.micDenied"));
    }
  }

  async function begin() {
    setNotice(null);
    if (!data || remaining <= 0) return;
    await ensureAudio();
    const permission = await recorder.requestPermission();
    if (permission !== "granted") {
      setNotice(t(permission === "unsupported" ? "aiTeacher.voiceChat.micUnsupported" : "aiTeacher.voiceChat.micDenied"));
      return;
    }
    stopAll();
    const id = runId.current;
    turnsRef.current = [];
    setTurns([]);
    silentRounds.current = 0;
    setSession(true);
    setEmotion("neutral");
    setPhase("starting");
    try {
      const reply = await startVoiceChat(settingsRef.current);
      if (runId.current !== id) return;
      applyReply(reply);
      await playReply(reply, id);
    } catch (err) {
      if (runId.current === id) {
        fail(err);
        setSession(false);
      }
      return;
    }
    await afterReply(id);
  }

  function end() {
    stopAll();
    setSession(false);
    setPhase("idle");
    setEmotion("neutral");
    setNotice(null);
  }

  function onMic() {
    if (phase === "listening") recorder.stop();
    else if (phase === "speaking") stopPlayback.current?.();
    else if (phase === "idle" && !session) void begin();
    else if (phase === "idle") {
      silentRounds.current = 0;
      void listen(runId.current);
    }
  }

  function changeSetting(apply: () => void) {
    if (session || phase !== "idle") end();
    apply();
  }

  const lastTeacher = [...turns].reverse().find((x) => x.role === "assistant");
  const lastLearner = [...turns].reverse().find((x) => x.role === "user");
  const showHeard = lastLearner && (phase === "thinking" || (lastTeacher && turns.indexOf(lastLearner) < turns.indexOf(lastTeacher)));
  const face = faceFor(phase, emotion);
  const speaking = phase === "speaking";
  const busy = phase === "thinking" || phase === "starting";
  const micLabel = useMemo(() => {
    if (phase === "listening") return t("aiTeacher.voiceChat.send");
    if (phase === "speaking") return t("aiTeacher.voiceChat.skip");
    if (busy) return t(phase === "thinking" ? "aiTeacher.voiceChat.thinking" : "aiTeacher.voiceChat.starting");
    return t(session ? "aiTeacher.voiceChat.speak" : "aiTeacher.voiceChat.start");
  }, [phase, busy, session, t]);
  const phaseLabel = phase === "idle" ? (session ? t("aiTeacher.voiceChat.paused") : t("aiTeacher.voiceChat.ready")) : t(`aiTeacher.voiceChat.phase_${phase}`);
  const bars = Array.from({ length: 14 }, (_, i) => Math.max(0.12, Math.min(1, recorder.level * (0.55 + 0.45 * Math.sin(i * 1.7 + recorder.level * 9)))));

  if (status.isLoading) {
    return <p className="rounded-card bg-surface-card p-6 text-sm text-text-muted ring-1 ring-surface-border">{t("aiTeacher.voiceChat.loading")}</p>;
  }
  if (status.isError || unavailable) {
    return (
      <div className="space-y-3 rounded-card bg-surface-card p-6 ring-1 ring-surface-border" data-testid="voice-chat-unavailable" role="alert">
        <h2 className="text-base font-bold text-text-primary">{t("aiTeacher.voiceChat.unavailableTitle")}</h2>
        <p className="text-sm text-text-secondary">{t("aiTeacher.voiceChat.unavailableBody")}</p>
        <div className="flex gap-2">
          <button type="button" onClick={() => void status.refetch()} className="rounded-lg border border-surface-border px-3 py-2 text-sm font-semibold text-text-secondary hover:bg-surface-hover">
            {t("aiTeacher.voiceChat.retry")}
          </button>
          <button type="button" onClick={onOpenText} className="rounded-lg bg-accent-blue px-3 py-2 text-sm font-semibold text-white">{t("aiTeacher.voiceChat.limitText")}</button>
        </div>
      </div>
    );
  }

  return (
    <div className="vt-wrap space-y-3" data-testid="voice-chat">
      <div className="vt-stage" data-testid="voice-stage" data-phase={phase} data-mode={mode}>
        <div className="vt-bokeh" aria-hidden="true"><span /><span /><span /></div>
        <div className="vt-desk" aria-hidden="true" />
        <div className="vt-layout">
          <div className="vt-top">
            <div className="vt-brand">
              <LogoMark size={30} decorative />
              <span>VIZU-Teacher</span>
            </div>
            <div className="vt-chips" role="group" aria-label={t("aiTeacher.voiceChat.modes")}>
              {VOICE_MODES.map((m) => (
                <button key={m} type="button" className="vt-chip" aria-pressed={mode === m} data-testid={`voice-mode-${m}`} title={t(`aiTeacher.voiceChat.${MODE_KEY[m]}Hint`)}
                  onClick={() => changeSetting(() => setMode(m))}>
                  {t(`aiTeacher.voiceChat.${MODE_KEY[m]}`)}
                </button>
              ))}
              <select className="vt-select" value={level} aria-label={t("aiTeacher.voiceChat.level")} data-testid="voice-level" onChange={(e) => changeSetting(() => setLevel(e.target.value as Level))}>
                {LEVELS.map((l) => <option key={l} value={l}>{l}</option>)}
              </select>
              {mode === "role" && (
                <select className="vt-select" value={scenario} aria-label={t("aiTeacher.voiceChat.scenario")} data-testid="voice-scenario"
                  onChange={(e) => changeSetting(() => setScenario(e.target.value as VoiceScenario))}>
                  {VOICE_SCENARIOS.map((s) => <option key={s} value={s}>{t(`aiTeacher.voiceChat.${SCENARIO_KEY[s]}`)}</option>)}
                </select>
              )}
            </div>
            <div className="vt-timer" data-state={clock} data-testid="voice-timer" title={t("aiTeacher.voiceChat.timeToday")}>
              <span aria-hidden="true">⏱</span>
              <span>{t("aiTeacher.voiceChat.timeLeft", { time: formatClock(remaining) })}</span>
            </div>
          </div>

          <div className="vt-scene">
            <div className="vt-laptop" data-testid="voice-laptop">
              <div className="vt-lid">
                <div className="vt-screen" data-phase={phase}>
                  <div className="vt-hud">
                    <span className="vt-nametag" data-testid="teacher-name"><LogoMark size={18} decorative />VIZU-Teacher</span>
                    <span className="flex items-center gap-1 text-[0.6rem] font-bold text-white/85"><i className="vt-led" />{phaseLabel}</span>
                  </div>
                  <TeacherRobot emotion={face} phase={phase} speaking={speaking} talkLoop={talkLoop} svgRef={robotRef} />
                  <div className="vt-meter" aria-hidden="true">{bars.map((h, i) => <i key={i} style={{ height: `${Math.round(h * 100)}%` }} />)}</div>
                </div>
              </div>
              <div className="vt-base" aria-hidden="true" />
            </div>
          </div>

          <div className="vt-bottom">
            <div className="vt-caption" aria-live="polite" data-testid="voice-caption">
              {showHeard && lastLearner && <p className="vt-heard">{t("aiTeacher.voiceChat.you")}: {lastLearner.text}</p>}
              {lastTeacher && phase !== "thinking" ? (
                <>
                  {lastTeacher.replyLang === "uz" ? (
                    <>
                      <p className="vt-german" lang="uz" data-testid="voice-caption-uz">{lastTeacher.uzbek}</p>
                      {lastTeacher.text && <p className="vt-phrase" lang="de" data-testid="voice-phrase"><span>{t("aiTeacher.voiceChat.sayIt")}</span> {lastTeacher.text}</p>}
                    </>
                  ) : (
                    <>
                      <p className="vt-german" lang="de">{lastTeacher.text}</p>
                      {lastTeacher.uzbek && <p className="vt-uzbek" lang="uz">{lastTeacher.uzbek}</p>}
                    </>
                  )}
                  {lastTeacher.correction && <p className="vt-correction" data-testid="voice-correction">✎ {t("aiTeacher.voiceChat.correction")} {lastTeacher.correction}</p>}
                </>
              ) : (
                <p className="vt-uzbek">{phase === "thinking" ? t("aiTeacher.voiceChat.thinking") : t("aiTeacher.voiceChat.startHint")}</p>
              )}
              {notice && <p className="vt-notice" role="alert" data-testid="voice-notice">{notice}</p>}
            </div>
            <div className="vt-actions">
              <button type="button" className="vt-mic" data-phase={phase} data-testid="voice-mic" onClick={onMic} disabled={busy || locked}
                aria-label={micLabel}>
                {busy ? <Loader2 size={20} className="animate-spin" /> : phase === "listening" ? <Send size={19} /> : phase === "speaking" ? <SkipForward size={19} /> : <Mic size={20} />}
                <span>{micLabel}</span>
              </button>
              {session && (
                <button type="button" className="vt-ghost" onClick={end} data-testid="voice-end"><Square size={13} />{t("aiTeacher.voiceChat.end")}</button>
              )}
              <div className="vt-lang" role="group" aria-label={t("aiTeacher.voiceChat.replyLang")} title={t("aiTeacher.voiceChat.replyLangHint")} data-testid="voice-lang">
                {REPLY_LANGS.map((l) => (
                  <button key={l} type="button" aria-pressed={replyLang === l} data-testid={`voice-lang-${l}`} onClick={() => chooseReplyLang(l)}>{l.toUpperCase()}</button>
                ))}
              </div>
              <button type="button" className="vt-ghost" aria-pressed={auto} onClick={() => setAuto((v) => !v)} title={t("aiTeacher.voiceChat.autoHint")} data-testid="voice-auto">
                {t("aiTeacher.voiceChat.auto")}
              </button>
            </div>
          </div>
        </div>

        {locked && (
          <div className="vt-lock" data-testid="voice-limit">
            <LogoMark size={44} decorative />
            <h2 className="text-lg font-extrabold">{t("aiTeacher.voiceChat.limitTitle")}</h2>
            <p className="max-w-sm text-sm text-white/85">{t("aiTeacher.voiceChat.limitBody")}</p>
            <button type="button" className="vt-mic" onClick={onOpenText}>{t("aiTeacher.voiceChat.limitText")}</button>
          </div>
        )}
      </div>

      {!data?.tts && <p className="text-center text-xs text-text-muted" data-testid="voice-browser-note">{t("aiTeacher.voiceChat.browserVoice")}</p>}
      {replyLang === "uz" && !data?.tts_uz && <p className="text-center text-xs text-text-muted" data-testid="voice-uz-note">{t("aiTeacher.voiceChat.uzVoiceMissing")}</p>}
      <details className="mx-auto max-w-3xl rounded-card bg-surface-card p-3 text-sm ring-1 ring-surface-border" data-testid="voice-transcript">
        <summary className="cursor-pointer font-semibold text-text-primary">{t("aiTeacher.voiceChat.transcript")}</summary>
        {turns.length === 0 ? (
          <p className="mt-2 text-text-muted">{t("aiTeacher.voiceChat.transcriptEmpty")}</p>
        ) : (
          <ul className="mt-2 space-y-2">
            {turns.map((turn, i) => (
              <li key={i} className={turn.role === "user" ? "text-text-secondary" : "text-text-primary"}>
                <span className="font-bold">{turn.role === "user" ? t("aiTeacher.voiceChat.you") : "VIZU-Teacher"}: </span>
                {turn.replyLang === "uz" ? turn.uzbek : turn.text}
                {turn.replyLang === "uz" ? (turn.text && <span className="block text-xs text-text-muted">{turn.text}</span>) : (turn.uzbek && <span className="block text-xs text-text-muted">{turn.uzbek}</span>)}
              </li>
            ))}
          </ul>
        )}
      </details>
      <p className="mx-auto max-w-3xl text-center text-xs text-text-muted">{t("aiTeacher.voiceChat.privacy")}</p>
      {data?.tts_uz && <p className="mx-auto max-w-3xl text-center text-[0.68rem] text-text-muted" data-testid="voice-credit">{t("aiTeacher.voiceChat.uzCredit")}</p>}
    </div>
  );
}
