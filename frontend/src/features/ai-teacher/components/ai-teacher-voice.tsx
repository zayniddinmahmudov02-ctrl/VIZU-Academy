"use client";

import { useEffect, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Loader2, Mic, Play, RotateCcw, Square, ThumbsDown, ThumbsUp, Trash2, Volume2, VolumeX } from "lucide-react";

import { useTranslation } from "@/lib/i18n/use-translation";
import { useRecorder } from "@/features/dialog/hooks/use-recorder";
import {
  aiTeacherKeys,
  aiTeacherVoiceKeys,
  aiVoiceErrorKey,
  askAiTeacherVoice,
  getAiTeacherVoiceStatus,
  isVoiceWorkerUnavailable,
  sendAiTeacherVoiceFeedback,
  speakAiTeacherVoice,
  transcribeAiTeacherVoice,
} from "../services/ai-teacher-service";
import type { VoiceAnswer, VoiceAnswerLanguage, VoiceInputLanguage, VoiceOutputLanguage } from "../services/ai-teacher-service";

interface VoiceTurn {
  question: string;
  answer: string;
  topic: string | null;
  language: VoiceOutputLanguage;
  answeredFromKnowledge: boolean;
}

export default function AiTeacherVoice({ disabled = false }: { disabled?: boolean }) {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const recorder = useRecorder();
  const status = useQuery({ queryKey: aiTeacherVoiceKeys.status, queryFn: getAiTeacherVoiceStatus, retry: false });
  const [language, setLanguage] = useState<VoiceInputLanguage>("auto");
  const [answerLanguage, setAnswerLanguage] = useState<VoiceAnswerLanguage>("auto");
  const [speed, setSpeed] = useState(1);
  const [volume, setVolume] = useState(1);
  const [turns, setTurns] = useState<VoiceTurn[]>([]);
  const [phase, setPhase] = useState<"idle" | "recording" | "processing">("idle");
  const [transcript, setTranscript] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [speaking, setSpeaking] = useState(false);
  const [retryAvailable, setRetryAvailable] = useState(false);
  const player = useRef<HTMLAudioElement | null>(null);
  const audioUrl = useRef<string | null>(null);
  const retryAudio = useRef<Blob | null>(null);
  const voiceLanguage = useRef<VoiceOutputLanguage | null>(null);
  const endRef = useRef<HTMLDivElement>(null);

  const transcribe = useMutation({ mutationFn: ({ audio, selected }: { audio: Blob; selected: VoiceInputLanguage }) => transcribeAiTeacherVoice(audio, selected) });
  const answer = useMutation({ mutationFn: ({ text, selected, topic }: { text: string; selected: VoiceAnswerLanguage; topic: string | null }) => askAiTeacherVoice(text, selected, topic) });
  const rateAnswer = useMutation({ mutationFn: ({ topic, helpful }: { topic: string; helpful: boolean }) => sendAiTeacherVoiceFeedback(topic, helpful) });
  const languages = status.data;
  const selectedLanguage: VoiceInputLanguage = language === "auto" && languages && !languages.stt.automatic_language_detection ? "de" : language;

  useEffect(() => {
    endRef.current?.scrollIntoView({ block: "end", behavior: "smooth" });
  }, [turns.length, transcript]);

  function stopAudio() {
    player.current?.pause();
    player.current = null;
    if (audioUrl.current) URL.revokeObjectURL(audioUrl.current);
    audioUrl.current = null;
    setSpeaking(false);
  }

  useEffect(() => () => {
    player.current?.pause();
    if (audioUrl.current) URL.revokeObjectURL(audioUrl.current);
    retryAudio.current = null;
    voiceLanguage.current = null;
  }, []);

  async function play(text: string, selected: VoiceOutputLanguage) {
    setError(null);
    stopAudio();
    try {
      const blob = await speakAiTeacherVoice(text, selected);
      const url = URL.createObjectURL(blob);
      audioUrl.current = url;
      const audio = new Audio(url);
      player.current = audio;
      audio.volume = volume;
      audio.playbackRate = speed;
      audio.onended = stopAudio;
      setSpeaking(true);
      await audio.play();
    } catch (err) {
      stopAudio();
      setError(t(aiVoiceErrorKey(err)));
    }
  }

  async function processRecording(blob: Blob, previousTranscript = "") {
    setPhase("processing");
    setError(null);
    retryAudio.current = blob;
    setRetryAvailable(true);
    try {
      let recognizedText = previousTranscript;
      if (!recognizedText) {
        const recognized = await transcribe.mutateAsync({ audio: blob, selected: selectedLanguage });
        recognizedText = recognized.text;
        voiceLanguage.current = recognized.language;
      }
      setTranscript(recognizedText);
      const previous = turns[turns.length - 1]?.topic ?? null;
      const detectedLanguage = voiceLanguage.current;
      let responseLanguage: VoiceAnswerLanguage = answerLanguage;
      if (answerLanguage === "auto") {
        if (!detectedLanguage) throw new Error("VOICE_LANGUAGE_UNAVAILABLE");
        responseLanguage = detectedLanguage;
      }
      const response: VoiceAnswer = await answer.mutateAsync({ text: recognizedText, selected: responseLanguage, topic: previous });
      setTurns((existing) => [...existing, {
        question: recognizedText,
        answer: response.answer,
        topic: response.topic,
        language: response.language,
        answeredFromKnowledge: response.answered_from_knowledge,
      }]);
      retryAudio.current = null;
      setRetryAvailable(false);
      voiceLanguage.current = null;
      setTranscript("");
      qc.setQueryData(aiTeacherKeys.usage, response.usage);
      setPhase("idle");
      if (response.language === "de" && status.data?.tts.german.available) {
        await play(response.answer, "de");
      } else if (response.language === "uz" && status.data?.tts.uzbek.available) {
        await play(response.answer, "uz");
      }
    } catch (err) {
      setPhase("idle");
      setError(t(aiVoiceErrorKey(err)));
    }
  }

  async function record() {
    setError(null);
    setTranscript("");
    retryAudio.current = null;
    setRetryAvailable(false);
    voiceLanguage.current = null;
    retryAudio.current = null;
    voiceLanguage.current = null;
    const permission = await recorder.requestPermission();
    if (permission !== "granted") {
      setError(t("aiTeacher.voice.microphoneUnavailable"));
      return;
    }
    setPhase("recording");
    const result = await recorder.start();
    setPhase("processing");
    if (!result.wav) {
      setPhase("idle");
      setError(t(result.reason === "no_speech" ? "aiTeacher.voice.noSpeech" : "aiTeacher.voice.recordingError"));
      return;
    }
    await processRecording(result.wav);
  }

  function sendFeedback(turn: VoiceTurn, helpful: boolean) {
    if (turn.topic) rateAnswer.mutate({ topic: turn.topic, helpful });
  }

  function retryLastRecording() {
    const blob = retryAudio.current;
    if (blob) void processRecording(blob, transcript);
  }

  if (status.isError && isVoiceWorkerUnavailable(status.error)) return null;

  const latest = turns[turns.length - 1];
  const canRecord = !disabled && phase === "idle" && !!languages && (selectedLanguage === "de"
    ? languages.stt.german.available
    : selectedLanguage === "uz" ? languages.stt.uzbek.available : languages.stt.automatic_language_detection);

  return (
    <section className="space-y-3 rounded-card bg-surface-card p-4 ring-1 ring-surface-border sm:p-5" data-testid="ai-teacher-voice">
      <header className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-base font-bold text-text-primary">{t("aiTeacher.voice.title")}</h2>
          <p className="mt-1 text-xs text-text-muted">{t("aiTeacher.voice.offlineNote")}</p>
        </div>
        <label className="flex items-center gap-2 text-xs font-semibold text-text-secondary">
          {t("aiTeacher.voice.language")}
          <select value={selectedLanguage} onChange={(event) => setLanguage(event.target.value as VoiceInputLanguage)} disabled={phase !== "idle"}
            data-testid="ai-voice-language" className="rounded-lg border border-surface-border bg-surface-hover px-2 py-1.5 text-sm text-text-primary">
            <option value="auto" disabled={!languages?.stt.automatic_language_detection}>{t("aiTeacher.voice.auto")}</option>
            <option value="de" disabled={!languages?.stt.german.available}>{t("aiTeacher.voice.german")}</option>
            <option value="uz" disabled={!languages?.stt.uzbek.available}>{t("aiTeacher.voice.uzbek")}</option>
          </select>
        </label>
        <label className="flex items-center gap-2 text-xs font-semibold text-text-secondary">
          {t("aiTeacher.voice.answerLanguage")}
          <select value={answerLanguage} onChange={(event) => setAnswerLanguage(event.target.value as VoiceAnswerLanguage)} disabled={phase !== "idle"}
            data-testid="ai-voice-answer-language" className="rounded-lg border border-surface-border bg-surface-hover px-2 py-1.5 text-sm text-text-primary">
            <option value="auto">{t("aiTeacher.voice.auto")}</option>
            <option value="de">{t("aiTeacher.voice.german")}</option>
            <option value="uz">{t("aiTeacher.voice.uzbek")}</option>
          </select>
        </label>
      </header>

      {status.isLoading && <p className="text-xs text-text-muted">{t("aiTeacher.voice.checking")}</p>}
      {status.isError && <p className="text-xs text-danger" role="alert">{t("aiTeacher.voice.statusError")}</p>}
      {status.data && (!status.data.stt.uzbek.available || !status.data.stt.uzbek.verified || !status.data.tts.uzbek.available || !status.data.tts.uzbek.verified) && (
        <p className="rounded-lg bg-warning/10 px-3 py-2 text-xs text-text-secondary" data-testid="ai-voice-capability-note">
          {t("aiTeacher.voice.limitedSupport")}
        </p>
      )}
      {status.data && !status.data.limits.memory_limit_enforced && (
        <p className="rounded-lg bg-warning/10 px-3 py-2 text-xs text-text-secondary" data-testid="ai-voice-memory-note">
          {t("aiTeacher.voice.memoryGuardNote")}
        </p>
      )}

      <div className="max-h-72 min-h-28 space-y-3 overflow-y-auto rounded-xl bg-surface-hover/40 p-3" aria-live="polite" data-testid="ai-voice-thread">
        {turns.length === 0 && !transcript && phase === "idle" && (
          <p className="flex min-h-20 items-center justify-center text-center text-sm text-text-muted">{t("aiTeacher.voice.empty")}</p>
        )}
        {turns.map((turn, index) => (
          <div key={`${index}-${turn.question}`} className="space-y-2">
            <p className="ml-auto w-fit max-w-[90%] whitespace-pre-wrap rounded-2xl bg-accent-blue px-3 py-2 text-sm text-white">{turn.question}</p>
            <div className="w-fit max-w-[90%] whitespace-pre-wrap rounded-2xl bg-surface-card px-3 py-2 text-sm text-text-primary ring-1 ring-surface-border">
              <p>{turn.answer}</p>
              {!turn.answeredFromKnowledge && <p className="mt-1 text-xs text-text-muted">{t("aiTeacher.voice.noVerifiedAnswer")}</p>}
              {turn.topic && (
                <div className="mt-2 flex items-center gap-2">
                  <button type="button" onClick={() => void play(turn.answer, turn.language)} aria-label={t("aiTeacher.voice.play")}
                    className="inline-flex items-center gap-1 text-xs font-semibold text-accent-blue disabled:opacity-40"
                    disabled={turn.language === "de" ? !languages?.tts.german.available : !languages?.tts.uzbek.available}>
                    <Play size={13} />{t("aiTeacher.voice.play")}
                  </button>
                  <button type="button" onClick={() => sendFeedback(turn, true)} aria-label={t("aiTeacher.voice.helpful")} className="text-text-muted hover:text-accent-blue">
                    <ThumbsUp size={13} />
                  </button>
                  <button type="button" onClick={() => sendFeedback(turn, false)} aria-label={t("aiTeacher.voice.notHelpful")} className="text-text-muted hover:text-danger">
                    <ThumbsDown size={13} />
                  </button>
                </div>
              )}
            </div>
          </div>
        ))}
        {transcript && <p className="w-fit max-w-[90%] whitespace-pre-wrap rounded-2xl bg-accent-blue/10 px-3 py-2 text-sm text-text-primary">{transcript}</p>}
        {phase === "processing" && <p className="flex items-center gap-2 text-xs text-text-muted"><Loader2 size={14} className="animate-spin" />{t("aiTeacher.voice.processing")}</p>}
        <div ref={endRef} />
      </div>

      {error && <p className="rounded-lg bg-danger/10 px-3 py-2 text-sm text-danger" role="alert" data-testid="ai-voice-error">{error}</p>}
      {error && retryAvailable && (
        <button type="button" onClick={retryLastRecording}
          className="inline-flex min-h-10 items-center gap-2 rounded-lg border border-surface-border px-3 text-sm font-semibold text-text-secondary hover:bg-surface-hover"
          data-testid="ai-voice-retry">
          <RotateCcw size={14} />{t("aiTeacher.voice.retry")}
        </button>
      )}
      {disabled && <p className="text-xs text-warning">{t("aiTeacher.limitReached")}</p>}
      {rateAnswer.isSuccess && <p className="text-xs text-text-muted">{t("aiTeacher.voice.feedbackSent")}</p>}
      {rateAnswer.isError && <p className="text-xs text-danger" role="alert">{t(aiVoiceErrorKey(rateAnswer.error))}</p>}

      <div className="flex flex-wrap items-center justify-between gap-3">
        <button type="button" onClick={() => (phase === "recording" ? recorder.stop() : void record())}
          disabled={phase === "processing" || (phase === "idle" && !canRecord)} data-testid="ai-voice-mic"
          aria-label={phase === "recording" ? t("aiTeacher.voice.stopRecording") : t("aiTeacher.voice.start")}
          className={`inline-flex min-h-11 items-center gap-2 rounded-xl px-4 text-sm font-bold text-white transition disabled:opacity-40 ${phase === "recording" ? "bg-danger" : "bg-accent-blue hover:brightness-110"}`}>
          {phase === "processing" ? <Loader2 size={16} className="animate-spin" /> : phase === "recording" ? <Square size={15} /> : <Mic size={17} />}
          {phase === "recording" ? t("aiTeacher.voice.stopRecording") : phase === "processing" ? t("aiTeacher.voice.processing") : t("aiTeacher.voice.start")}
        </button>
        {phase === "recording" && (
          <span className="flex items-center gap-2 text-xs font-semibold text-danger" data-testid="ai-voice-listening">
            <span className="size-2 animate-pulse rounded-full bg-danger" style={{ opacity: 0.4 + recorder.level * 0.6 }} />
            {t("aiTeacher.voice.listening")}
          </span>
        )}
        {speaking && <button type="button" onClick={stopAudio} className="inline-flex items-center gap-1 text-xs font-semibold text-text-secondary"><VolumeX size={14} />{t("aiTeacher.voice.stopAudio")}</button>}
        {(turns.length > 0 || (!!error && retryAvailable)) && (
            <button type="button" onClick={() => { stopAudio(); retryAudio.current = null; setRetryAvailable(false); voiceLanguage.current = null; setTurns([]); setTranscript(""); setError(null); }}
            className="inline-flex items-center gap-1 text-xs font-semibold text-text-secondary hover:text-danger" data-testid="ai-voice-clear">
            <Trash2 size={13} />{t("aiTeacher.voice.clear")}
          </button>
        )}
      </div>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <label className="flex items-center gap-2 text-xs text-text-secondary">
          <Volume2 size={14} />{t("aiTeacher.voice.speed")}
          <input type="range" min="0.75" max="1.25" step="0.05" value={speed} onChange={(event) => setSpeed(Number(event.target.value))} aria-label={t("aiTeacher.voice.speed")} className="w-full accent-accent-blue" />
          <span>{speed.toFixed(2)}×</span>
        </label>
        <label className="flex items-center gap-2 text-xs text-text-secondary">
          <Volume2 size={14} />{t("aiTeacher.voice.volume")}
          <input type="range" min="0" max="1" step="0.05" value={volume} onChange={(event) => setVolume(Number(event.target.value))} aria-label={t("aiTeacher.voice.volume")} className="w-full accent-accent-blue" />
          <span>{Math.round(volume * 100)}%</span>
        </label>
      </div>
      {!disabled && !canRecord && phase === "idle" && status.isSuccess && <p className="text-xs text-text-muted">{t("aiTeacher.voice.noSpeechModel")}</p>}
      {latest && latest.topic && <span className="sr-only" data-testid="ai-voice-last-topic">{latest.topic}</span>}
    </section>
  );
}
