"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

import Loading from "@/components/common/loading";
import { getResumePath } from "@/features/reminders/services/reminder-service";

const FIXED: Record<string, string> = { wortschatz: "/woerterbuch?tab=random", media: "/medien" };
// only pages of this site, whatever the server says
const RESUME = /^\/(kurse|weg\/[0-9a-f-]{36})$/;

export default function ReminderTarget({ kind }: { kind: string }) {
  const router = useRouter();

  useEffect(() => {
    let cancelled = false;
    const go = (path: string) => { if (!cancelled) router.replace(path); };
    if (kind === "kurs") {
      getResumePath().then((path) => go(RESUME.test(path) ? path : "/kurse"), () => go("/kurse"));
    } else {
      go(FIXED[kind] ?? "/dashboard");
    }
    return () => { cancelled = true; };
  }, [kind, router]);

  return (
    <div className="flex min-h-[50vh] items-center justify-center">
      <Loading />
    </div>
  );
}
