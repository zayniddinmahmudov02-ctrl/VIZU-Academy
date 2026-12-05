"use client";

import { useEffect, useState } from "react";
import { Loader2, Play } from "lucide-react";

import { useTranslation } from "@/lib/i18n/use-translation";

import { getExamRecordingBlobUrl } from "../service";

/** A private recording: nothing is downloaded before the teacher asks for it, and the local blob URL is released when the player goes away. */
export default function RecordingPlayer({ submissionId }: { submissionId: string }) {
  const { t } = useTranslation();
  const [url, setUrl] = useState<string | null>(null);
  const [state, setState] = useState<"idle" | "loading" | "error">("idle");

  useEffect(() => () => { if (url) URL.revokeObjectURL(url); }, [url]);

  async function load() {
    setState("loading");
    try {
      setUrl(await getExamRecordingBlobUrl(submissionId));
      setState("idle");
    } catch {
      setState("error");
    }
  }

  if (url) {
    return (
      <audio controls autoPlay src={url} className="mt-2 h-10 w-full" data-testid="recording-audio">
        <track kind="captions" />
      </audio>
    );
  }
  return (
    <div className="mt-2">
      <button
        type="button"
        onClick={load}
        disabled={state === "loading"}
        className="inline-flex min-h-9 items-center gap-1.5 rounded-xl bg-surface-hover px-3 py-1.5 text-xs font-semibold text-text-primary ring-1 ring-surface-border hover:bg-surface-card disabled:opacity-60"
        data-testid="recording-load"
      >
        {state === "loading" ? <Loader2 size={14} className="animate-spin" /> : <Play size={14} />}
        {state === "loading" ? t("texam.loadingAudio") : t("texam.loadAudio")}
      </button>
      {state === "error" && <p role="alert" className="mt-1 text-xs text-danger">{t("texam.audioError")}</p>}
    </div>
  );
}
