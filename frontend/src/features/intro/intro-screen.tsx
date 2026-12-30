"use client";

import { useLayoutEffect, useRef, useState, type CSSProperties } from "react";
import { useRouter } from "next/navigation";
import { Montserrat } from "next/font/google";
import { useQueryClient } from "@tanstack/react-query";
import { Volume2, VolumeX } from "lucide-react";

import { sessionHome } from "@/features/auth/components/session-redirect";
import { CURRENT_USER_QUERY_KEY } from "@/features/auth/hooks/use-current-user";
import type { CurrentUser } from "@/features/auth/types/user";
import { setActivePanel } from "@/lib/active-panel";
import { getToken } from "@/lib/token";

import { INTRO_PHONE_QUERY } from "./intro-boot";
import { createIntroMotion, INTRO_HELLO, type IntroMotion } from "./intro-motion";
import { INTRO_PENGUIN_SVG } from "./intro-penguin";
import { createIntroSnow } from "./intro-snow";
import { createIntroSound } from "./intro-sound";
import "./intro.css";

const montserrat = Montserrat({ subsets: ["latin"], weight: ["700", "800"], display: "swap" });

const FADE_MS = 400;

/** The opening screen, on every entry through "/": in the falling snow the penguin hops in, says its line (a speaker button
 * turns the sound off) and waits beside one button. That button (also Escape and the Android back button) makes the penguin
 * hop once and fades the screen out — a device with a session goes to the student
 * panel (admins too; teachers to theirs), any other to the sign-in page. It is part of the server's HTML and hidden unless
 * <html class="intro-open"> (set before the first paint by intro-boot.ts). */
export default function IntroScreen() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const rootRef = useRef<HTMLDivElement>(null);
  const openSite = useRef<(() => void) | null>(null);
  const showing = useRef(false);
  const toggleSound = useRef<(() => void) | null>(null);
  const [audible, setAudible] = useState(false);

  useLayoutEffect(() => {
    const root = rootRef.current;
    if (!root) return;
    const html = document.documentElement;
    const gate = window.__vizuIntro;
    // not set for a visit to "/" from inside the site: HomeRedirect sends that one straight on
    if (!showing.current && !html.classList.contains("intro-open")) return;
    showing.current = true;
    if (gate) gate.ready = true;
    html.classList.add("intro-open");
    const behind = Array.from(root.parentElement?.querySelectorAll<HTMLElement>(":scope > main") ?? []);
    behind.forEach((el) => (el.inert = true));
    root.focus({ preventScroll: true });

    let motion: IntroMotion | null = null;
    const sound = createIntroSound({ onAudible: setAudible, onSpeak: (ms) => motion?.talk(ms) });
    const snow = createIntroSnow(root, !window.matchMedia("(prefers-reduced-motion: reduce)").matches);
    motion = createIntroMotion(root, {
      takeoff: () => {
        sound.jump();
        snow.splash("takeoff");
      },
      landing: () => {
        sound.land();
        snow.splash("landing");
      },
      arrived: sound.say,
    });
    motion.run();
    toggleSound.current = sound.toggle;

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
      let home = "/login";
      if (getToken()) {
        setActivePanel("student"); // else the student panel sends an admin on to /admin (auth-guard.tsx)
        home = sessionHome(queryClient.getQueryData<CurrentUser>(CURRENT_USER_QUERY_KEY)?.role);
      }
      router.prefetch(home);
      sound.leave(); // still inside the press: a browser that was silent so far lets the last hop be heard
      html.classList.add("intro-leaving");
      await motion?.hop();
      if (gone) return;
      root.classList.add("intro-out");
      timer = window.setTimeout(() => {
        showing.current = false;
        router.replace(home); // the intro goes away with the page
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
        const buttons = Array.from(root.querySelectorAll("button"));
        const at = buttons.indexOf(document.activeElement as HTMLButtonElement);
        const next = at < 0 ? 0 : (at + (e.shiftKey ? buttons.length - 1 : 1)) % buttons.length;
        buttons[next]?.focus();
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
      toggleSound.current = null;
      motion?.stop();
      snow.stop();
      sound.close();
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
        <picture>
          <source media={INTRO_PHONE_QUERY} srcSet="/intro/castle-tall-1.webp" />
          {/* eslint-disable-next-line @next/next/no-img-element -- two hand-cut crops of one photograph, served as they are */}
          <img className="intro-photo" src="/intro/castle-wide-1.webp" alt="Qorli Alp togʻlari orasida Noyshvanshtayn qasri" fetchPriority="high" />
        </picture>
        <canvas id="intro-ground" className="intro-canvas intro-ground" aria-hidden="true" />
        <canvas id="intro-snow-back" className="intro-canvas intro-snow-back" aria-hidden="true" />

        <div id="intro-mover" className="intro-mover">
          <div id="intro-shade" className="intro-shade" />
          <div id="intro-jumper" className="intro-jumper">
            <svg viewBox="0 0 600 600" role="img" aria-label="Germaniya bayrogʻi rangidagi sharf taqqan, brezel ushlagan pingvin"
                 dangerouslySetInnerHTML={{ __html: INTRO_PENGUIN_SVG }} />
          </div>
        </div>

        <canvas id="intro-snow-front" className="intro-canvas intro-snow-front" aria-hidden="true" />

        <div className="intro-side">
          <div id="intro-bubble" className="intro-bubble intro-wait">
            <p id="intro-say" className="intro-say" aria-live="polite">{INTRO_HELLO}</p>
          </div>
          <button type="button" id="intro-open" data-testid="intro-open" data-intro-button onClick={() => openSite.current?.()}>Saytni ochish</button>
        </div>

        <button type="button" id="intro-sound" data-testid="intro-sound" data-intro-button aria-pressed={audible}
                aria-label={audible ? "Ovozni oʻchirish" : "Ovozni yoqish"} title={audible ? "Ovozni oʻchirish" : "Ovozni yoqish"}
                onClick={() => toggleSound.current?.()}>
          {audible ? <Volume2 aria-hidden="true" /> : <VolumeX aria-hidden="true" />}
        </button>
      </div>
    </div>
  );
}
