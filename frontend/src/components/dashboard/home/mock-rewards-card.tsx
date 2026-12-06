"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Gift, Lock, PlayCircle } from "lucide-react";

import MedalIcon from "@/components/achievements/medal-icon";
import { localeFor } from "@/constants/languages";
import { getMyMockRewards, localized, type MockReward } from "@/features/achievements/achievements-service";
import { useTranslation } from "@/lib/i18n/use-translation";

function RewardRow({ reward }: { reward: MockReward }) {
  const { t, language } = useTranslation();
  const locale = localeFor(language);
  const active = reward.state === "ACTIVE";
  const medal = reward.medal;
  const product = reward.product_label ?? `${reward.course_level} Mock Modelltests`;
  const date = (iso: string) => new Date(iso).toLocaleDateString(locale);

  return (
    <li className={`flex flex-col gap-3 rounded-2xl p-4 ring-1 ${active ? "bg-success/5 ring-success/30" : "bg-surface-hover/40 ring-surface-border"}`}
        data-testid="mock-reward" data-level={reward.course_level} data-state={reward.state}>
      <div className="flex items-center gap-3">
        {medal ? <MedalIcon preset={medal.icon_preset} color={medal.icon_color} imageUrl={medal.image_url} earned={medal.earned} size={52} /> : null}
        <div className="min-w-0">
          <p className="text-[11px] font-bold uppercase tracking-wide text-text-muted">{t("mockRewards.medalOf", { level: reward.course_level })}</p>
          <p className="truncate font-bold text-text-primary">{medal ? localized(medal, "name", language) : reward.course_level}</p>
          {active && <p className="text-xs font-semibold text-success">{t("mockRewards.courseDone")}</p>}
        </div>
        <span className={`ml-auto flex shrink-0 items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-bold ${active ? "bg-success/15 text-success" : "bg-surface-hover text-text-muted"}`} data-testid="mock-reward-free">
          {active ? <Gift size={12} aria-hidden="true" /> : <Lock size={12} aria-hidden="true" />}
          {active ? t("mockRewards.free") : t(reward.state === "REVOKED" ? "mockRewards.stateRevoked" : reward.state === "EXPIRED" ? "mockRewards.stateExpired" : "mockRewards.stateLocked", { level: reward.course_level })}
        </span>
      </div>

      {active && (
        <>
          <div className="text-sm">
            <p className="text-text-secondary">{t("mockRewards.rewardUnlocked")}</p>
            <p className="font-bold text-text-primary" data-testid="mock-reward-product">{t("mockRewards.tests", { product })}</p>
          </div>
          <dl className="grid gap-x-4 gap-y-1 text-xs text-text-secondary sm:grid-cols-2">
            <div><dt className="inline font-semibold">{t("mockRewards.subscriptionType")}: </dt><dd className="inline" data-testid="mock-reward-type">{t("mockRewards.typeFree")}</dd></div>
            <div data-testid="mock-reward-count">{t("mockRewards.testsCount", { count: reward.unlocked_tests })}</div>
            {reward.granted_at && <div>{t("mockRewards.unlockedOn", { date: date(reward.granted_at) })}</div>}
            <div>{reward.expires_at ? t("mockRewards.expiresOn", { date: date(reward.expires_at) }) : t("mockRewards.permanent")}</div>
          </dl>
          {reward.link ? (
            <Link href={reward.link} data-testid="mock-reward-open"
                  className="flex items-center justify-center gap-1.5 rounded-xl bg-accent-blue px-4 py-2.5 text-sm font-bold text-white transition hover:opacity-90">
              <PlayCircle size={16} aria-hidden="true" /> {t("mockRewards.tryNow")}
            </Link>
          ) : (
            <p className="rounded-xl bg-surface-hover px-3 py-2 text-xs text-text-secondary" data-testid="mock-reward-no-tests">{t("mockRewards.noTestsYet")}</p>
          )}
        </>
      )}
    </li>
  );
}

/** "Belohnung": the free Mock Modelltests the student's completed courses opened (GET /achievements/mock-rewards — the server decides, this card only shows). */
export default function MockRewardsCard() {
  const { t } = useTranslation();
  const { data, isLoading, isError, refetch } = useQuery({ queryKey: ["achievements", "mock-rewards"], queryFn: getMyMockRewards, staleTime: 30_000 });

  return (
    <section className="rounded-card bg-surface-card p-5 shadow-[var(--shadow-card)] ring-1 ring-surface-border" aria-labelledby="mock-rewards-title" data-testid="mock-rewards">
      <div className="flex flex-wrap items-center gap-2">
        <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-success/15 text-success"><Gift size={18} aria-hidden="true" /></span>
        <h2 id="mock-rewards-title" className="font-bold text-text-primary">{t("mockRewards.title")}</h2>
        {data && data.active_count > 0 && (
          <span className="ml-auto text-xs font-semibold text-success" data-testid="mock-rewards-total">{t("mockRewards.unlockedCount", { count: data.unlocked_tests })}</span>
        )}
      </div>
      <p className="mt-1 text-sm text-text-secondary">{t("mockRewards.subtitle")}</p>

      {isLoading ? (
        <div className="mt-4 h-24 animate-pulse rounded-xl bg-surface-hover" aria-busy="true" aria-label={t("mockRewards.loading")} />
      ) : isError || !data ? (
        <p className="mt-4 text-sm text-text-secondary">
          {t("mockRewards.loadError")}{" "}
          <button type="button" onClick={() => refetch()} className="font-semibold text-accent-blue hover:underline">{t("mockRewards.retry")}</button>
        </p>
      ) : data.items.length === 0 ? (
        <p className="mt-4 text-sm text-text-secondary" data-testid="mock-rewards-empty">{t("mockRewards.empty")}</p>
      ) : (
        <ul className="mt-4 grid gap-3 sm:grid-cols-2">
          {data.items.map((r) => <RewardRow key={r.course_level} reward={r} />)}
        </ul>
      )}
    </section>
  );
}
