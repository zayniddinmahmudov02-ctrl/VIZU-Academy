"use client";

import { useEffect, useRef, useState } from "react";
import { Mic, RotateCcw, Square } from "lucide-react";

import type { B1Block } from "@/features/b1-book/types";
import { useTranslation } from "@/lib/i18n/use-translation";

import { useB1Answers } from "./b1-answers";

export const wordCount = (text: string) => (text.trim() ? text.trim().split(/\s+/).length : 0);

/** Microphone recording of the student (kept in the page for now; the server upload comes with the submissions API). */
function VoiceRecorder({ id }: { id: string }) {
  const { t } = useTranslation();
  const [state, setState] = useState<"idle" | "rec" | "done" | "denied">("idle");
  const [url, setUrl] = useState<string | null>(null);
  const [secs, setSecs] = useState(0);
  const rec = useRef<MediaRecorder | null>(null);
  const chunks = useRef<Blob[]>([]);
  const timer = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => () => { if (timer.current) clearInterval(timer.current); rec.current?.stream.getTracks().forEach((tr) => tr.stop()); }, []);

  async function start() {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mr = new MediaRecorder(stream);
      chunks.current = [];
      mr.ondataavailable = (e) => { if (e.data.size) chunks.current.push(e.data); };
      mr.onstop = () => {
        stream.getTracks().forEach((tr) => tr.stop());
        setUrl((old) => { if (old) URL.revokeObjectURL(old); return URL.createObjectURL(new Blob(chunks.current, { type: mr.mimeType || "audio/webm" })); });
        setState("done");
      };
      rec.current = mr;
      mr.start();
      setSecs(0);
      timer.current = setInterval(() => setSecs((s) => s + 1), 1000);
      setState("rec");
    } catch {
      setState("denied");
    }
  }
  function stop() {
    if (timer.current) clearInterval(timer.current);
    rec.current?.stop();
  }
  const mmss = `${Math.floor(secs / 60)}:${String(secs % 60).padStart(2, "0")}`;
  return (
    <div className="rounded-xl border border-[var(--lv)]/30 bg-[color-mix(in_srgb,var(--lv)_6%,#fff)] p-3" data-testid="b1-voice" data-for={id}>
      <div className="flex flex-wrap items-center gap-3">
        {state === "rec" ? (
          <button type="button" onClick={stop} data-testid="b1-voice-stop" className="inline-flex items-center gap-2 rounded-lg bg-red-600 px-4 py-2 font-bold text-white"><Square className="h-4 w-4" aria-hidden />{t("weg.b1RecStop")} · {mmss}</button>
        ) : (
          <button type="button" onClick={start} data-testid="b1-voice-start" className="inline-flex items-center gap-2 rounded-lg bg-[var(--lv)] px-4 py-2 font-bold text-white">
            {state === "done" ? <RotateCcw className="h-4 w-4" aria-hidden /> : <Mic className="h-4 w-4" aria-hidden />}{state === "done" ? t("weg.b1RecAgain") : t("weg.b1RecStart")}
          </button>
        )}
        {state === "denied" && <span className="text-sm text-red-600">{t("weg.b1RecDenied")}</span>}
      </div>
      {url && state === "done" && <audio controls src={url} className="mt-3 h-10 w-full" />}
    </div>
  );
}

/** The small panel next to a book page: voice (Frage, Sprechen) and / or text, word counter, Yuborish. The Musterlösung opens after it. */
export function ResponsePanel({ block, renderModel }: { block: Extract<B1Block, { type: "response" }>; renderModel: (blocks: B1Block[]) => React.ReactNode }) {
  const { t } = useTranslation();
  const { answers, setAnswer, submitted, markSubmitted } = useB1Answers();
  const text = answers[block.id] ?? "";
  const sent = Boolean(submitted[block.id]);
  const words = wordCount(text);
  return (
    <div className="space-y-3 rounded-2xl border border-[var(--lv)]/30 bg-white p-4 shadow-md" data-testid="b1-response" data-for={block.id} data-kind={block.kind}>
      <h4 className="text-lg font-extrabold text-[var(--lv)]">{block.title}</h4>
      {block.voice && <VoiceRecorder id={block.id} />}
      <label className="block text-sm font-semibold text-[#41506f]">{block.voice ? t("weg.b1Note") : t("weg.b1Answer")}
        <textarea value={text} onChange={(e) => setAnswer(block.id, e.target.value)} rows={block.voice ? 4 : 12} disabled={sent} data-testid="b1-response-text"
                  className="mt-1 w-full rounded-xl border-2 border-[var(--lv)]/30 bg-white p-3 text-base font-normal text-[#14203f] outline-none focus:border-[var(--lv)] disabled:bg-[#f3f5fa]" />
      </label>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-sm font-semibold text-[#6b7694]" data-testid="b1-words">{t("weg.b1Words", { n: words })}</span>
        <button type="button" onClick={() => markSubmitted(block.id)} disabled={sent} data-testid="b1-submit"
                className="rounded-lg bg-[var(--lv)] px-5 py-2 font-bold text-white disabled:opacity-60">{t("weg.b1Submit")}</button>
      </div>
      {sent && block.model && block.model.length > 0 && (
        <div className="space-y-2 border-t border-[var(--lv)]/20 pt-3" data-testid="b1-model">
          <p className="font-bold text-emerald-700">{t("weg.b1Submitted")}</p>
          <h5 className="font-extrabold text-[var(--lv)]">{t("weg.b1Model")}</h5>
          {renderModel(block.model)}
        </div>
      )}
    </div>
  );
}
