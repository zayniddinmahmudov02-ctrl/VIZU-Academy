"use client";

import { useLayoutEffect, useRef, useState, type CSSProperties } from "react";
import { useRouter } from "next/navigation";
import { Montserrat } from "next/font/google";

import { BRAND_LOGO } from "@/constants/brand";

import { INTRO_SEEN_KEY, INTRO_VIEWBOX } from "./intro-boot";
import { createIntroMotion, INTRO_HELLO } from "./intro-motion";
import { INTRO_PENGUIN_SVG } from "./intro-penguin";
import { INTRO_SCENE_SVG } from "./intro-scene";
import "./intro.css";

const montserrat = Montserrat({ subsets: ["latin"], weight: ["700", "800"], display: "swap" });

const FADE_MS = 400;
const ANSWER_MS = 1500;

/** Existing pages; a guest is sent through /login?next=… by the panel's own guard and lands here after signing in. */
const GO = { a1: "/kurse?level=A1", c1: "/kurse?level=C1", test: "/vizu-multilevel" };

const LEVELS = [["A1", "#1D5FD1"], ["A2", "#1F7A45"], ["B1", "#B35600"], ["B2", "#8A1C3B"], ["C1", "#5B2A9D"]];

interface Actions {
  skip: () => void;
  go: (href: string) => void;
  answer: (text: string, href: string) => void;
  replay: () => void;
}

/** The opening screen of "/" for guests, once in 24 hours. It is part of the server's HTML and hidden unless
 * <html class="intro-open"> (set before the first paint by intro-boot.ts). */
export default function IntroScreen({ audioSrc }: { audioSrc?: string }) {
  const router = useRouter();
  const rootRef = useRef<HTMLDivElement>(null);
  const audioRef = useRef<HTMLAudioElement>(null);
  const actions = useRef<Actions | null>(null);
  const showing = useRef(false);
  const [sound, setSound] = useState(false);

  useLayoutEffect(() => {
    const root = rootRef.current;
    if (!root) return;
    const html = document.documentElement;
    const gate = window.__vizuIntro;
    if (!showing.current) {
      if (!html.classList.contains("intro-open") && !gate?.wanted()) return;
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
    let leaving = false;
    const release = () => {
      html.classList.remove("intro-open", "intro-leaving");
      root.classList.remove("intro-out");
      behind.forEach((el) => (el.inert = false));
    };
    const fadeThen = (then: () => void) => {
      leaving = true;
      window.clearTimeout(timer);
      audioRef.current?.pause();
      root.classList.add("intro-out");
      timer = window.setTimeout(then, FADE_MS);
    };
    const skip = () => {
      if (leaving) return;
      fadeThen(() => {
        showing.current = false;
        gate?.off();
        motion.stop();
        release();
      });
    };
    const go = (href: string) => {
      if (leaving) return;
      html.classList.add("intro-leaving");
      router.prefetch(href);
      fadeThen(() => {
        gate?.off();
        router.push(href); // the intro goes away with the page
      });
    };
    actions.current = {
      skip,
      go,
      answer: (text, href) => {
        if (leaving) return;
        window.clearTimeout(timer);
        motion.talk(text);
        timer = window.setTimeout(() => go(href), ANSWER_MS);
      },
      replay: () => {
        if (leaving) return;
        window.clearTimeout(timer);
        motion.run();
      },
    };

    // Escape closes, Tab stays inside; keys pressed in another dialog above the intro (app update) are left alone
    const onKey = (e: KeyboardEvent) => {
      const target = e.target as Node;
      if (!html.classList.contains("intro-open") || (target !== document.body && !root.contains(target))) return;
      if (e.key === "Escape" && !e.defaultPrevented) {
        e.preventDefault();
        skip();
      } else if (e.key === "Tab") {
        const stops = Array.from(root.querySelectorAll<HTMLElement>("button")).filter((b) => getComputedStyle(b).visibility !== "hidden");
        const at = stops.indexOf(document.activeElement as HTMLElement);
        const next = e.shiftKey ? (at <= 0 ? stops.length - 1 : at - 1) : (at + 1) % stops.length;
        e.preventDefault();
        stops[next]?.focus();
      }
    };
    // back from a full page load restored from the browser's cache: no faded-out intro over a hidden page
    const onShow = (e: PageTransitionEvent) => e.persisted && release();
    document.addEventListener("keydown", onKey);
    window.addEventListener("pageshow", onShow);
    return () => {
      window.clearTimeout(timer);
      document.removeEventListener("keydown", onKey);
      window.removeEventListener("pageshow", onShow);
      actions.current = null;
      motion.stop();
      release();
    };
  }, [router]);

  const toggleSound = () => {
    const audio = audioRef.current;
    if (!audio) return;
    if (audio.paused) {
      audio.play().then(() => setSound(true), () => setSound(false));
    } else {
      audio.pause();
      setSound(false);
    }
  };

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

        <header className="intro-header">
          <div className="intro-brand">
            {/* eslint-disable-next-line @next/next/no-img-element -- the official logo file (constants/brand.ts) */}
            <img src={BRAND_LOGO.src} srcSet={BRAND_LOGO.srcSet} sizes="44px" width={44} height={44} alt="VIZU Academy logosi" />
            <span>VIZU-Deutsch</span>
          </div>
          <div className="intro-tools">
            <button type="button" id="intro-skip" onClick={() => actions.current?.skip()}>Oʻtkazib yuborish</button>
            {audioSrc && (
              <button type="button" id="intro-sound" className="intro-sound" aria-pressed={sound} onClick={toggleSound}>
                {sound ? "Ovozni oʻchirish" : "Ovozni yoqish"}
              </button>
            )}
          </div>
        </header>
        {audioSrc && <audio ref={audioRef} src={audioSrc} preload="none" onEnded={() => setSound(false)} />}

        <section className="intro-copy">
          <p className="intro-hallo">Willkommen!</p>
          <h1>Nemis tilini 0&nbsp;dan oʻrganing</h1>
          <p className="intro-sub">A1 dan C1 gacha video darslar va mashqlar — hammasi bitta saytda.</p>
          <div className="intro-row">
            <button type="button" id="intro-start" className="intro-btn-main" onClick={() => actions.current?.go(GO.a1)}>0 dan boshlash</button>
            <button type="button" id="intro-test" onClick={() => actions.current?.go(GO.test)}>Darajamni aniqlash</button>
          </div>
          <div className="intro-levels" aria-label="Darajalar">
            {LEVELS.map(([level, color]) => <span key={level} style={{ background: color }}>{level}</span>)}
          </div>
        </section>

        <div id="intro-mover" className="intro-mover">
          <div id="intro-shade" className="intro-shade" />
          <div id="intro-jumper" className="intro-jumper">
            <svg viewBox="0 0 600 600" role="img" aria-label="Germaniya bayrogʻi rangidagi sharf taqqan, brezel ushlagan pingvin"
                 dangerouslySetInnerHTML={{ __html: INTRO_PENGUIN_SVG }} />
          </div>
        </div>

        <div id="intro-bubble" className="intro-bubble intro-wait">
          <p id="intro-say" className="intro-say" aria-live="polite">{INTRO_HELLO}</p>
          <div className="intro-row">
            <button type="button" id="intro-yes" onClick={() => actions.current?.answer("Zoʻr! Unda C1 sari\nbirga yuramiz!", GO.c1)}>Menda ham bor</button>
            <button type="button" id="intro-no" className="intro-btn-main" onClick={() => actions.current?.answer("Hech gap emas!\n0 dan boshlaymiz!", GO.a1)}>Hali yoʻq</button>
          </div>
        </div>

        <button type="button" id="intro-again" className="intro-again" onClick={() => actions.current?.replay()}>Qayta koʻrish</button>
      </div>
    </div>
  );
}
