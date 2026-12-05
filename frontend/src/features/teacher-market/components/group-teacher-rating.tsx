"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";

import { useTranslation } from "@/lib/i18n/use-translation";

import { getTeacherProfile } from "../services/market-service";
import { Stars } from "./ui";

/** The group teacher's rating (the same teacher_reviews data My Teacher shows) with a link to the profile's review form. Nothing is shown when the
 *  teacher has no public profile (the profile endpoint answers 404 then), so there is never a dead link. */
export default function GroupTeacherRating({ teacherId }: { teacherId: string }) {
  const { t } = useTranslation();
  const q = useQuery({ queryKey: ["teacher-profile", teacherId], queryFn: () => getTeacherProfile(teacherId), retry: false, staleTime: 60_000 });
  if (!q.data) return null;
  const { rating } = q.data;
  return (
    <p className="mt-1 flex flex-wrap items-center gap-2 text-sm text-text-secondary" data-testid="group-teacher-rating">
      {rating.count > 0 ? (
        <>
          <Stars value={rating.avg} size={15} />
          <span className="font-semibold text-text-primary">{rating.avg.toFixed(1)}/5</span>
          <span className="text-text-muted">{t("market.ratingCount", { n: rating.count })}</span>
        </>
      ) : <span className="text-text-muted">{t("market.noRating")}</span>}
      <Link href={`/my-teacher/${teacherId}#reviews`} className="font-semibold text-accent-blue hover:underline" data-testid="group-teacher-rate">
        {t("market.groupRate")}
      </Link>
    </p>
  );
}
