"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import type { MicState } from "@/features/voice-recorder/lib/mic";
import { VoiceActivity, rmsOf } from "@/features/voice-recorder/lib/vad";
import { chunksToWav } from "@/features/voice-recorder/lib/wav";

export type RecordEnd = "end" | "max" | "manual" | "no_speech" | "cancelled" | "error";
export interface RecordResult {
  reason: RecordEnd;
  wav: Blob | null;
  durationMs: number;
}

const WORKLET = `class VizuRec extends AudioWorkletProcessor { process(inputs) { const ch = inputs[0] && inputs[0][0]; if (ch && ch.length) this.port.postMessage(ch.slice(0)); return true; } } registerProcessor("vizu-rec", VizuRec);`;

type AudioCtor = typeof AudioContext;

function audioContextCtor(): AudioCtor | null {
  if (typeof window === "undefined") return null;
  const w = window as unknown as { AudioContext?: AudioCtor; webkitAudioContext?: AudioCtor };
  return w.AudioContext ?? w.webkitAudioContext ?? null;
}

function micSupported(): boolean {
  return typeof navigator !== "undefined" && Boolean(navigator.mediaDevices?.getUserMedia) && audioContextCtor() !== null;
}

/** Microphone for one answer at a time. Nothing is recorded until `start()`; the stream is closed as soon as the answer ends or is cancelled (no continuous recording, nothing stored on the device).
 * The answer ends by itself after a pause (voice-activity detection) or on `stop()`; the result is a 16 kHz mono WAV. */
export function useRecorder() {
  const [mic, setMic] = useState<MicState>(() => (micSupported() ? "unknown" : "unsupported"));
  const [level, setLevel] = useState(0);
  const session = useRef<{ finish: (reason: RecordEnd) => void } | null>(null);

  // the permission state is read without prompting where the browser supports it
  useEffect(() => {
    if (!micSupported()) return;
    let status: PermissionStatus | null = null;
    let alive = true;
    const apply = (s: PermissionState) => {
      if (!alive) return;
      if (s === "granted") setMic("granted");
      else if (s === "denied") setMic("denied");
      else setMic((m) => (m === "granted" ? m : "unknown"));
    };
    navigator.permissions
      ?.query({ name: "microphone" as PermissionName })
      .then((p) => {
        status = p;
        apply(p.state);
        p.onchange = () => apply(p.state);
      })
      .catch(() => undefined);
    return () => {
      alive = false;
      if (status) status.onchange = null;
    };
  }, []);

  /** Asks for the permission (a user click is required by browsers); the test stream is closed at once. */
  const requestPermission = useCallback(async (): Promise<MicState> => {
    if (!micSupported()) {
      setMic("unsupported");
      return "unsupported";
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      stream.getTracks().forEach((t) => t.stop());
      setMic("granted");
      return "granted";
    } catch (err) {
      const name = (err as { name?: string })?.name;
      const next: MicState = name === "NotFoundError" || name === "OverconstrainedError" ? "unsupported" : "denied";
      setMic(next);
      return next;
    }
  }, []);

  const cancel = useCallback(() => session.current?.finish("cancelled"), []);
  const stop = useCallback(() => session.current?.finish("manual"), []);

  /** Records one answer. Resolves once; never rejects. */
  const start = useCallback(async (): Promise<RecordResult> => {
    if (session.current) session.current.finish("cancelled");
    const Ctx = audioContextCtor();
    if (!Ctx || !micSupported()) return { reason: "error", wav: null, durationMs: 0 };

    let stream: MediaStream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
    } catch (err) {
      const name = (err as { name?: string })?.name;
      setMic(name === "NotFoundError" ? "unsupported" : "denied");
      return { reason: "error", wav: null, durationMs: 0 };
    }
    setMic("granted");

    const ctx = new Ctx();
    const chunks: Float32Array[] = [];
    const vad = new VoiceActivity();
    let lastLevel = 0;
    let closed = false;
    let node: AudioNode | null = null;
    let sink: GainNode | null = null;
    let blobUrl: string | null = null;

    return new Promise<RecordResult>((resolve) => {
      const finish = (reason: RecordEnd) => {
        if (closed) return;
        closed = true;
        session.current = null;
        try {
          stream.getTracks().forEach((t) => t.stop());
          if (node) {
            const n = node as AudioNode & { port?: MessagePort; onaudioprocess?: unknown };
            if (n.port) n.port.onmessage = null;
            n.onaudioprocess = null;
            n.disconnect();
          }
          sink?.disconnect();
          if (blobUrl) URL.revokeObjectURL(blobUrl);
        } catch {
          /* already closed */
        }
        const rate = ctx.sampleRate;
        void ctx.close().catch(() => undefined);
        setLevel(0);
        if (reason === "cancelled" || reason === "error" || reason === "no_speech") {
          resolve({ reason, wav: null, durationMs: 0 });
          return;
        }
        // a manual stop after a quiet answer is still sent (the server decides: "please speak again"); an automatic end needs detected speech
        const seconds = chunks.reduce((n, c) => n + c.length, 0) / rate;
        if (!chunks.length || (!vad.heardSpeech && !(reason === "manual" && seconds >= 0.6))) {
          resolve({ reason: "no_speech", wav: null, durationMs: 0 });
          return;
        }
        const { wav, durationMs } = chunksToWav(chunks, rate);
        resolve({ reason, wav: new Blob([wav], { type: "audio/wav" }), durationMs });
      };
      session.current = { finish };
      // an ended / muted track (headset unplugged, another app took the microphone) stops the answer
      stream.getAudioTracks().forEach((t) => {
        t.onended = () => finish("error");
      });

      const onBlock = (block: Float32Array) => {
        if (closed) return;
        chunks.push(block);
        const now = performance.now();
        const rms = rmsOf(block);
        if (now - lastLevel > 70) {
          lastLevel = now;
          setLevel(Math.min(1, rms * 6));
        }
        const verdict = vad.push(rms, now);
        if (verdict === "end" || verdict === "max" || verdict === "no_speech") finish(verdict);
      };

      const source = ctx.createMediaStreamSource(stream);
      sink = ctx.createGain();
      sink.gain.value = 0; // keeps the graph running without playing the microphone back
      sink.connect(ctx.destination);

      const attachScriptProcessor = () => {
        const proc = ctx.createScriptProcessor(4096, 1, 1);
        proc.onaudioprocess = (e) => onBlock(new Float32Array(e.inputBuffer.getChannelData(0)));
        source.connect(proc);
        proc.connect(sink as GainNode);
        node = proc;
      };

      const begin = async () => {
        try {
          if (ctx.state === "suspended") await ctx.resume();
          if (ctx.audioWorklet && typeof AudioWorkletNode !== "undefined") {
            blobUrl = URL.createObjectURL(new Blob([WORKLET], { type: "application/javascript" }));
            await ctx.audioWorklet.addModule(blobUrl);
            const worklet = new AudioWorkletNode(ctx, "vizu-rec", { numberOfInputs: 1, numberOfOutputs: 1, channelCount: 1 });
            worklet.port.onmessage = (e: MessageEvent<Float32Array>) => onBlock(e.data);
            source.connect(worklet);
            worklet.connect(sink as GainNode);
            node = worklet;
          } else {
            attachScriptProcessor();
          }
        } catch {
          try {
            attachScriptProcessor();
          } catch {
            finish("error");
          }
        }
      };
      void begin();
    });
  }, []);

  // never leave the microphone open when the room is left
  useEffect(() => () => session.current?.finish("cancelled"), []);

  return { mic, level, requestPermission, start, stop, cancel };
}
