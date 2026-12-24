"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Star } from "lucide-react";

import { getWegResult, saveWegFeedback } from "@/features/lms/services/lms-service";
import type { WegSection } from "@/features/lms/types";
import { SHEET_TITLE } from "@/features/lms/weg";
import { useTranslation } from "@/lib/i18n/use-translation";

const NAME = (key: WegSection["key"]) => SHEET_TITLE[key === "video" ? "video" : key];

/** "Natijalar": the points of the lesson (computed by the server from the student's saved work — the browser only shows them), what to
 * repeat, and the student's own stars + note that can be sent to the teacher. Schreiben / Sprechen count only when a teacher graded them. */
export default function WegResultSheet({ lessonId }: { lessonId: string }) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const key = ["weg-result", lessonId];
  const { data, isLoading, isError } = useQuery({ queryKey: key, queryFn: () => getWegResult(lessonId), refetchOnMount: "always" });
  const [stars, setStars] = useState<number | null | undefined>(undefined);
  const [comment, setComment] = useState<string | undefined>(undefined);
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);

  const shownStars = stars === undefined ? data?.feedback.stars ?? null : stars;
  const shownComment = comment ?? data?.feedback.comment ?? "";

  const send = useMutation({
    mutationFn: (sendNow: boolean) => saveWegFeedback(lessonId, { stars: shownStars, comment: shownComment, send: sendNow }),
    onSuccess: (res, sendNow) => {
      queryClient.invalidateQueries({ queryKey: key });
      setMessage({ ok: true, text: sendNow ? t("weg.sent") : t("weg.sentSaved") });
      return res;
    },
    onError: () => setMessage({ ok: false, text: t("weg.sendError") }),
  });

  if (isLoading) return <p className="text-sm text-text-muted">{t("common.loading")}</p>;
  if (isError || !data) return <p className="text-sm text-danger">{t("weg.loadError")}</p>;

  const names = (keys: WegSection["key"][]) => keys.map(NAME).join(", ");
  const tips: string[] = [
    ...data.sections.filter((s) => data.repeat.includes(s.key) && s.available)
      .map((s) => t("weg.adviceRepeat", { name: NAME(s.key), points: s.points, max: s.max })),
    ...(data.pending_teacher.length ? [t("weg.adviceWait", { names: names(data.pending_teacher) })] : []),
  ];
  if (!tips.length && data.status === "final") tips.push(t("weg.adviceGood"));

  return (
    <div className="grid gap-6 lg:grid-cols-2" data-testid="weg-result" data-status={data.status}>
      <div className="min-w-0">
        <h4 className="mb-2 text-base font-bold">{t("weg.resultTitle")} · {t("weg.points")}</h4>
        <div>
          {data.sections.map((s) => (
            <div key={s.key} className="grid grid-cols-[110px_1fr_74px] items-center gap-3 border-b border-[#e6ebf6] py-2 text-[15px]" data-testid="weg-row" data-key={s.key} data-status={s.status}>
              <span>{NAME(s.key)}</span>
              {s.available ? (
                <i className="block h-2.5 overflow-hidden rounded-full bg-[#e6ebf6]"><u className="block h-full bg-[var(--lv)]" style={{ width: `${(s.points / s.max) * 100}%` }} /></i>
              ) : (
                <small className="text-[#6b7694]">{t("weg.notAvailable")}</small>
              )}
              <b className="whitespace-nowrap text-right">{s.available ? `${s.points} / ${s.max}` : "–"}</b>
              {s.status === "pending_teacher" && <small className="col-span-3 -mt-1 text-[#6b7694]">{t("weg.waitTeacher")}</small>}
              {(s.key === "schreiben" || s.key === "sprechen") && s.available && s.status === "not_started" && <small className="col-span-3 -mt-1 text-[#6b7694]">{t("weg.teacherOnly")}</small>}
            </div>
          ))}
        </div>
        <div className="mt-3 flex items-center gap-4" role="status" data-testid="weg-total">
          <strong className="text-5xl text-[var(--lv)]">{data.total ?? "–"}</strong>
          <span className="text-sm text-[#6b7694]">/ 100 · {data.status === "final" ? t("weg.totalFinal") : t("weg.totalInterim")}</span>
        </div>
        <p className="mt-1 text-xs text-[#6b7694]">{data.points} {t("weg.totalOf", { max: data.max_available })}</p>
      </div>

      <div className="min-w-0 space-y-3">
        <h4 className="text-base font-bold">{t("weg.adviceTitle")}</h4>
        {tips.length > 0 && (
          <ul className="list-disc space-y-1 rounded-[10px] bg-[color-mix(in_srgb,var(--lv)_10%,#fff)] py-3 pl-8 pr-3 text-sm leading-relaxed" data-testid="weg-advice">
            {tips.map((tip) => <li key={tip}>{tip}</li>)}
          </ul>
        )}
        <h4 className="text-base font-bold">{t("weg.rateTitle")}</h4>
        <div className="flex" role="radiogroup" aria-label={t("weg.rateTitle")}>
          {[1, 2, 3, 4, 5].map((n) => (
            <button key={n} type="button" role="radio" aria-checked={shownStars === n} aria-label={t("weg.star", { n })} data-testid="weg-star" data-value={n}
                    onClick={() => setStars(n === shownStars ? null : n)} className={`px-1.5 py-0.5 ${shownStars != null && n <= shownStars ? "text-[#f5a700]" : "text-[#c3cbe0]"}`}>
              <Star size={26} fill="currentColor" />
            </button>
          ))}
        </div>
        <textarea value={shownComment} onChange={(e) => setComment(e.target.value)} maxLength={2000} rows={5} data-testid="weg-feedback"
                  placeholder={t("weg.feedbackPlaceholder")} aria-label={t("weg.feedbackPlaceholder")}
                  className="w-full resize-none rounded-xl border-2 border-[#cdd6ee] bg-white p-3 text-base text-[#141c36] outline-none focus:border-[var(--lv)]" />
        <div className="flex flex-wrap items-center gap-3">
          <button type="button" data-testid="weg-send" disabled={send.isPending}
                  onClick={() => { if (shownStars == null && !shownComment.trim()) { setMessage({ ok: false, text: t("weg.needFeedback") }); return; } setMessage(null); send.mutate(true); }}
                  className="rounded-[9px] bg-[var(--lv)] px-4 py-2.5 text-sm font-semibold text-white hover:opacity-90 disabled:opacity-50">
            {t("weg.sendTeacher")}
          </button>
          {message && <span role="status" data-testid="weg-send-msg" className={`text-sm ${message.ok ? "text-[#1c7a3d]" : "text-[#b42318]"}`}>{message.text}</span>}
          {!message && data.feedback.sent_at && <span className="text-sm text-[#1c7a3d]">{t("weg.sent")}</span>}
        </div>
      </div>
    </div>
  );
}
