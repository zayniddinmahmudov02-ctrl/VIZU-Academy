"use client";

import { useLayoutEffect, useRef, type CSSProperties } from "react";
import { useRouter } from "next/navigation";
import { Montserrat } from "next/font/google";
import { useQueryClient } from "@tanstack/react-query";

import { sessionHome } from "@/features/auth/components/session-redirect";
import { CURRENT_USER_QUERY_KEY } from "@/features/auth/hooks/use-current-user";
import type { CurrentUser } from "@/features/auth/types/user";
import { setActivePanel } from "@/lib/active-panel";
import { getToken } from "@/lib/token";

import { INTRO_SEEN_KEY, INTRO_VIEWBOX } from "./intro-boot";
import { createIntroMotion, INTRO_HELLO } from "./intro-motion";
import { INTRO_PENGUIN_SVG } from "./intro-penguin";
import { INTRO_SCENE_SVG } from "./intro-scene";
import "./intro.css";

const montserrat = Montserrat({ subsets: ["latin"], weight: ["700", "800"], display: "swap" });

const FADE_MS = 400;

/** The opening screen of "/", once in 24 hours: the penguin, its line and one button. The button (also Escape and the
 * Android back button) makes the penguin hop once and fades the screen out — a device with a session goes straight to the
 * student panel (admins too; teachers to theirs), a guest gets the welcome page that lies underneath. It is part of the
 * server's HTML and hidden unless <html class="intro-open"> (set before the first paint by intro-boot.ts). */
export default function IntroScreen() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const rootRef = useRef<HTMLDivElement>(null);
  const openSite = useRef<(() => void) | null>(null);
  const showing = useRef(false);

  useLayoutEffect(() => {
    const root = rootRef.current;
    if (!root) return;
    const html = document.documentElement;
    const gate = window.__vizuIntro;
    if (!showing.current) {
      // inside the site (a link to "/") only a guest gets it; a signed-in user is simply sent on by SessionRedirect
      if (!html.classList.contains("intro-open") && (getToken() || !gate?.wanted())) return;
      showing.current = true;
      try {
        localStorage.setItem(INTRO_SEEN_KEY, String(Date.now()));
      } catch {
        // storage blocked: the intro simply comes again next time
      }
    }
    if (gate) gate.ready = true;
    html.classList.add("intro-open");
    const behind = Array.from(root.parentElement?.querySelectorAll<HTMLElement>(":scope > main") ?? []);
    behind.forEach((el) => (el.inert = true));
    root.focus({ preventScroll: true });

    const motion = createIntroMotion(root);
    motion.run();

    let timer = 0;
    let gone = false;
    let leaving = false;
    const release = () => {
      html.classList.remove("intro-open", "intro-leaving");
      root.classList.remove("intro-out");
      behind.forEach((el) => (el.inert = false));
    };
    const open = async () => {
      if (leaving) return;
      leaving = true;
      let home: string | null = null;
      if (getToken()) {
        setActivePanel("student"); // else the student panel sends an admin on to /admin (auth-guard.tsx)
        home = sessionHome(queryClient.getQueryData<CurrentUser>(CURRENT_USER_QUERY_KEY)?.role);
        router.prefetch(home);
        html.classList.add("intro-leaving");
      }
      await motion.hop();
      if (gone) return;
      root.classList.add("intro-out");
      timer = window.setTimeout(() => {
        gate?.off();
        if (home) {
          router.replace(home); // the intro goes away with the page
        } else {
          showing.current = false;
          motion.stop();
          release();
        }
      }, FADE_MS);
    };
    openSite.current = open;

    // Escape opens the site, Tab stays inside; keys pressed in another dialog above the intro (app update) are left alone
    const onKey = (e: KeyboardEvent) => {
      const target = e.target as Node;
      if (!html.classList.contains("intro-open") || (target !== document.body && !root.contains(target))) return;
      if (e.key === "Escape" && !e.defaultPrevented) {
        e.preventDefault();
        void open();
      } else if (e.key === "Tab") {
        e.preventDefault();
        root.querySelector("button")?.focus();
      }
    };
    // back from a full page load restored from the browser's cache: no faded-out intro over a hidden page
    const onShow = (e: PageTransitionEvent) => e.persisted && release();
    document.addEventListener("keydown", onKey);
    window.addEventListener("pageshow", onShow);
    return () => {
      gone = true;
      window.clearTimeout(timer);
      document.removeEventListener("keydown", onKey);
      window.removeEventListener("pageshow", onShow);
      openSite.current = null;
      motion.stop();
      release();
    };
  }, [router, queryClient]);

  return (
    <div
      ref={rootRef}
      className="intro-overlay"
      data-testid="intro"
      role="dialog"
      aria-modal="true"
      aria-label="VIZU-Deutsch bilan tanishuv"
      tabIndex={-1}
      lang="uz"
      style={{ "--intro-font-head": montserrat.style.fontFamily } as CSSProperties}
    >
      <div className="intro-hero" id="intro-hero">
        {/* the phone crop of the picture is set before the first paint, so the server's viewBox may differ */}
        <svg id="intro-scene" className="intro-scene" viewBox={INTRO_VIEWBOX.wide} preserveAspectRatio="xMidYMax slice" role="img"
             aria-label="Qorli Alp togʻlari orasida Noyshvanshtayn qasri" suppressHydrationWarning dangerouslySetInnerHTML={{ __html: INTRO_SCENE_SVG }} />

        <div id="intro-mover" className="intro-mover">
          <div id="intro-shade" className="intro-shade" />
          <div id="intro-jumper" className="intro-jumper">
            <svg viewBox="0 0 600 600" role="img" aria-label="Germaniya bayrogʻi rangidagi sharf taqqan, brezel ushlagan pingvin"
                 dangerouslySetInnerHTML={{ __html: INTRO_PENGUIN_SVG }} />
          </div>
        </div>

        <div className="intro-side">
          <div id="intro-bubble" className="intro-bubble intro-wait">
            <p id="intro-say" className="intro-say" aria-live="polite">{INTRO_HELLO}</p>
          </div>
          <button type="button" id="intro-open" data-testid="intro-open" onClick={() => openSite.current?.()}>Saytni ochish</button>
        </div>
      </div>
    </div>
  );
}
