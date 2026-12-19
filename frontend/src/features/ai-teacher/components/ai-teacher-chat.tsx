"use client";

import { useEffect, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bot, Check, Copy, Loader2, Send, Trash2, User } from "lucide-react";

import { useTranslation } from "@/lib/i18n/use-translation";
import { aiErrorKey, aiTeacherKeys, askAiTeacher, clearAiHistory, getAiHistory, getAiUsage, LEVELS } from "../services/ai-teacher-service";
import type { AiHistoryPage, AiMessage, AiUsage, Level } from "../services/ai-teacher-service";
import AiTeacherVoice from "./ai-teacher-voice";

const MAX_LENGTH = 1000;

function Bubble({ message, onCopy, copied }: { message: AiMessage; onCopy: () => void; copied: boolean }) {
  const { t } = useTranslation();
  const mine = message.role === "user";
  return (
    <div className={`flex gap-2 ${mine ? "flex-row-reverse" : ""}`} data-testid={mine ? "ai-msg-user" : "ai-msg-assistant"}>
      <span className={`mt-1 flex size-8 shrink-0 items-center justify-center rounded-full ${mine ? "bg-accent-blue text-white" : "bg-surface-hover text-accent-blue"}`} aria-hidden>
        {mine ? <User size={15} /> : <Bot size={15} />}
      </span>
      <div className={`min-w-0 max-w-[85%] rounded-2xl px-4 py-2.5 text-sm ${mine ? "bg-accent-blue text-white" : "bg-surface-card text-text-primary ring-1 ring-surface-border"}`}>
        <p className="whitespace-pre-wrap break-words">{message.content}</p>
        {!mine && (
          <button type="button" onClick={onCopy} data-testid="ai-copy"
            className="mt-2 inline-flex items-center gap-1 text-xs font-semibold text-text-muted transition-colors hover:text-accent-blue">
            {copied ? <Check size={12} /> : <Copy size={12} />}
            {copied ? t("aiTeacher.copied") : t("aiTeacher.copy")}
          </button>
        )}
      </div>
    </div>
  );
}

/** AI Teacher chat: history from the server, one question at a time. Quota, scope and injection rules are the server's. */
export default function AiTeacherChat() {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const [text, setText] = useState("");
  const [level, setLevel] = useState<Level>("A1");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState<string | null>(null);
  // the answer of the last question is shown at once, before the history refetch has it (the server saves every question, refused ones too)
  const [local, setLocal] = useState<{ question: string; answer: string } | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  // older pages of the saved conversation, loaded on demand (the first page comes from the query)
  const [older, setOlder] = useState<AiMessage[]>([]);
  const [olderMore, setOlderMore] = useState<boolean | null>(null);
  const endRef = useRef<HTMLDivElement>(null);

  const history = useQuery({ queryKey: aiTeacherKeys.history, queryFn: () => getAiHistory() });
  const usage = useQuery({ queryKey: aiTeacherKeys.usage, queryFn: getAiUsage });

  const ask = useMutation({
    mutationFn: (message: string) => askAiTeacher(message, level),
    onSuccess: (answer, message) => {
      setLocal({ question: message, answer: answer.answer });
      qc.setQueryData<AiUsage>(aiTeacherKeys.usage, answer.usage);
      void qc.invalidateQueries({ queryKey: aiTeacherKeys.history });
    },
    onError: (err) => {
      setError(t(aiErrorKey(err)));
      void qc.invalidateQueries({ queryKey: aiTeacherKeys.usage });
      void qc.invalidateQueries({ queryKey: aiTeacherKeys.history }); // the server keeps a question the AI could not answer
    },
    onSettled: () => setPending(null),
  });

  const clear = useMutation({
    mutationFn: clearAiHistory,
    onSuccess: () => { setLocal(null); setOlder([]); setOlderMore(null); qc.setQueryData<AiHistoryPage>(aiTeacherKeys.history, { items: [], has_more: false }); },
  });

  const loadOlder = useMutation({
    mutationFn: (before: string) => getAiHistory(before),
    onSuccess: (page) => { setOlder((prev) => [...page.items, ...prev]); setOlderMore(page.has_more); },
  });

  const newest = history.data?.items ?? [];
  const messages = [...older, ...newest];
  const hasMore = olderMore ?? !!history.data?.has_more;
  const lastStored = messages[messages.length - 1];
  const showLocal = !!local && !(lastStored?.role === "assistant" && lastStored.content === local.answer);
  const limitReached = !!usage.data && usage.data.remaining <= 0;

  useEffect(() => {
    endRef.current?.scrollIntoView({ block: "end" });
  }, [newest.length, pending]); // not on "older messages": the view stays where it is

  function send() {
    const message = text.trim();
    if (!message || ask.isPending || limitReached) return;
    setError(null);
    setLocal(null);
    setPending(message);
    setText("");
    ask.mutate(message, { onError: () => setText(message) });
  }

  async function copy(message: AiMessage) {
    try {
      await navigator.clipboard.writeText(message.content);
      setCopiedId(message.id);
      window.setTimeout(() => setCopiedId((id) => (id === message.id ? null : id)), 1500);
    } catch {
      /* clipboard unavailable: nothing to do */
    }
  }

  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-4" data-testid="ai-teacher">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-card bg-surface-card px-4 py-3 ring-1 ring-surface-border">
        <div data-testid="ai-usage">
          <p className="text-sm font-bold text-text-primary">
            {usage.data ? t("aiTeacher.usage", { used: usage.data.used, limit: usage.data.limit }) : "…"}
          </p>
          {usage.data && <p className="text-xs text-text-muted">{t("aiTeacher.remaining", { n: usage.data.remaining })}</p>}
        </div>
        <div className="flex items-center gap-2">
          <label className="flex items-center gap-1.5 text-xs font-semibold text-text-secondary" htmlFor="ai-level">
            {t("aiTeacher.level")}
            <select id="ai-level" value={level} onChange={(e) => setLevel(e.target.value as Level)} data-testid="ai-level"
              className="rounded-lg border border-surface-border bg-surface-hover px-2 py-1.5 text-sm text-text-primary outline-none focus:border-accent-blue/60">
              {LEVELS.map((l) => <option key={l} value={l}>{l}</option>)}
            </select>
          </label>
          <button type="button" disabled={messages.length === 0 || clear.isPending} data-testid="ai-clear"
            onClick={() => { if (window.confirm(t("aiTeacher.clearConfirm"))) clear.mutate(); }}
            className="inline-flex items-center gap-1.5 rounded-lg border border-surface-border px-2.5 py-1.5 text-xs font-semibold text-text-secondary transition-colors hover:bg-surface-hover disabled:opacity-40">
            <Trash2 size={13} /> <span className="hidden sm:inline">{t("aiTeacher.clear")}</span>
          </button>
        </div>
      </div>

      <AiTeacherVoice disabled={limitReached} />

      <div className="flex min-h-[50vh] flex-col gap-3 rounded-card bg-surface-hover/40 p-3 ring-1 ring-surface-border sm:p-4" data-testid="ai-thread" aria-live="polite">
        {history.isLoading && <p className="m-auto text-sm text-text-muted">…</p>}
        {history.isError && <p className="m-auto text-sm text-danger">{t("aiTeacher.loadError")}</p>}
        {!history.isLoading && !history.isError && messages.length === 0 && !pending && !showLocal && (
          <p className="m-auto max-w-sm text-center text-sm text-text-muted" data-testid="ai-empty">{t("aiTeacher.empty")}</p>
        )}
        {hasMore && messages.length > 0 && (
          <button type="button" onClick={() => loadOlder.mutate(messages[0].created_at)} disabled={loadOlder.isPending} data-testid="ai-older"
            className="mx-auto inline-flex items-center gap-1.5 rounded-lg border border-surface-border px-3 py-1.5 text-xs font-semibold text-text-secondary transition-colors hover:bg-surface-hover disabled:opacity-50">
            {loadOlder.isPending && <Loader2 size={12} className="animate-spin" />}{t("aiTeacher.loadOlder")}
          </button>
        )}
        {messages.map((m) => <Bubble key={m.id} message={m} copied={copiedId === m.id} onCopy={() => void copy(m)} />)}
        {showLocal && local && (
          <>
            <Bubble message={{ id: "local-q", role: "user", content: local.question, level, created_at: "" }} copied={false} onCopy={() => undefined} />
            <Bubble message={{ id: "local-a", role: "assistant", content: local.answer, level, created_at: "" }} copied={copiedId === "local-a"}
              onCopy={() => void copy({ id: "local-a", role: "assistant", content: local.answer, level, created_at: "" })} />
          </>
        )}
        {pending && (
          <>
            <Bubble message={{ id: "pending", role: "user", content: pending, level, created_at: "" }} copied={false} onCopy={() => undefined} />
            <p className="flex items-center gap-2 pl-10 text-xs text-text-muted" data-testid="ai-loading"><Loader2 size={14} className="animate-spin" />{t("aiTeacher.thinking")}</p>
          </>
        )}
        <div ref={endRef} />
      </div>

      {error && <p className="rounded-xl bg-danger/10 px-4 py-2.5 text-sm text-danger" role="alert" data-testid="ai-error">{error}</p>}
      {limitReached && <p className="rounded-xl bg-warning/10 px-4 py-2.5 text-sm font-medium text-warning" data-testid="ai-limit">{t("aiTeacher.limitReached")}</p>}

      <form onSubmit={(e) => { e.preventDefault(); send(); }} className="flex items-end gap-2">
        <textarea value={text} onChange={(e) => setText(e.target.value.slice(0, MAX_LENGTH))} rows={2} disabled={limitReached} data-testid="ai-input"
          placeholder={t("aiTeacher.placeholder")} aria-label={t("aiTeacher.placeholder")}
          onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); } }}
          className="min-h-[52px] w-full resize-none rounded-xl border border-surface-border bg-surface-card p-3 text-sm text-text-primary outline-none focus:border-accent-blue/60 disabled:opacity-50" />
        <button type="submit" disabled={!text.trim() || ask.isPending || limitReached} data-testid="ai-send" aria-label={t("aiTeacher.send")}
          className="flex h-[52px] shrink-0 items-center gap-1.5 rounded-xl bg-accent-blue px-4 text-sm font-bold text-white transition hover:brightness-110 disabled:opacity-40">
          {ask.isPending ? <Loader2 size={16} className="animate-spin" /> : <Send size={16} />}
          <span className="hidden sm:inline">{t("aiTeacher.send")}</span>
        </button>
      </form>
      <p className="text-center text-xs text-text-muted">{t("aiTeacher.scopeNote")}</p>
    </div>
  );
}
