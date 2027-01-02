"use client";

import { useEffect, useState } from "react";
import type { ReactNode } from "react";
import { usePathname, useRouter } from "next/navigation";
import { MotionConfig } from "framer-motion";

import Header from "./header";
import Sidebar from "./sidebar";
import MobileNav from "./mobile-nav";
import PageTransition from "@/components/motion/page-transition";
import ActivityTracker from "@/features/activity/components/activity-tracker";
import { backgroundStyle, EffectLayer, useEquipped } from "@/features/coin/components/cosmetics";
import { backgroundTone } from "@/features/coin/lib/cosmetics";
import { usePlayBuild } from "@/features/mobile-app/hooks/use-play-build";
import { isPlayHiddenPath } from "@/features/mobile-app/utils/play-build";
import GlobalChatWidget from "@/features/global-chat/components/global-chat-widget";
import GlobalAudioPlayer from "@/features/medien/components/global-audio-player";
import ReminderPrompt from "@/features/reminders/components/reminder-prompt";
import ReminderSync from "@/features/reminders/components/reminder-sync";
import { cn } from "@/lib/utils";

interface Props {
  children: ReactNode;
}

export default function DashboardLayout({ children }: Props) {
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  // VIZU LMS pages learn on a white surface (light theme; see .lms-theme)
  const pathname = usePathname() ?? "";
  const lms = /^\/(kurse|lektion)(\/|$)/.test(pathname);
  const home = pathname === "/dashboard";
  // the "Fon" bought in the Shop also covers the dashboard; text lying directly on it (.on-fon) turns white or dark with its tone
  const { background } = useEquipped();
  const fon = home ? backgroundStyle(background) : undefined;
  // a running exam section: <main> must not be a scroll container, else the sticky timer bar scrolls away with the page
  const exam = /^\/vorbereitung\/[^/]+\/pruefung\//.test(pathname);
  // Google Play build: the purchase / VC-shop pages do not exist (Play Payments policy, see features/mobile-app/utils/play-build.ts)
  const router = useRouter();
  const hidden = usePlayBuild() && isPlayHiddenPath(pathname);
  useEffect(() => {
    if (hidden) router.replace("/dashboard");
  }, [hidden, router]);

  return (
    <MotionConfig reducedMotion="user">
    <div className={cn("flex min-h-screen bg-surface-bg", lms && "lms-theme")} data-lms={lms || undefined}>
      <Sidebar />
      <MobileNav open={mobileNavOpen} onOpenChange={setMobileNavOpen} />

      <div className="flex min-w-0 flex-1 flex-col">
        <Header onMenuClick={() => setMobileNavOpen(true)} />

        <main className={cn("relative flex-1", exam ? "overflow-x-clip" : "overflow-x-hidden overflow-y-auto")} style={fon} data-fon={fon ? backgroundTone(background) : undefined}>
          {fon && <EffectLayer style={background} />}
          {/* pb-24: the end of every page can scroll clear of the floating buttons (Global Chat on /dashboard only, the music disc) */}
          {/* the dashboard uses the whole width, in line with the header's edges; reading pages keep their centred column */}
          <section className={cn("relative z-10 mx-auto w-full pb-24", home ? "px-3 pt-3 sm:px-4" : "max-w-[1440px] px-4 pt-6 sm:px-6 lg:px-8 lg:pt-8")}>
            {hidden ? null : <PageTransition>{children}</PageTransition>}
          </section>
        </main>

        {/* Medien → Musik: the one persistent player, a sticky bar under the page (the <audio> element lives here for good) */}
        <GlobalAudioPlayer />
      </div>

      <GlobalChatWidget />
      <ActivityTracker />
      {/* daily study reminders: the offer on the dashboard only, the silent refresh everywhere */}
      {home && <ReminderPrompt />}
      <ReminderSync />
    </div>
    </MotionConfig>
  );
}
