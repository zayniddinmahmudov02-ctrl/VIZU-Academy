// The script in <head> (app/layout.tsx) that decides — before the first paint — whether a guest on "/" gets the opening
// screen, so the welcome page never flashes first. The same gate is asked again after a client-side visit to "/".

import { REFRESH_TOKEN_KEY, TOKEN_KEY } from "@/lib/token";

export const INTRO_SEEN_KEY = "vizu_intro_seen_at";
export const INTRO_PHONE_QUERY = "(max-width:760px)";
export const INTRO_VIEWBOX = { wide: "0 0 1440 900", phone: "638 -300 540 1200" };

/** If the page's own code has not taken over by then (no network for the scripts), the welcome page is given back. */
const GIVE_UP_MS = 10_000;

export interface IntroGate {
  /** A visitor who is not signed in and has not seen the intro in the last 24 hours. */
  wanted: () => boolean;
  /** No further intro until the page is loaded again. */
  off: () => void;
  /** Set by the intro component once it runs. */
  ready: boolean;
}

declare global {
  interface Window {
    __vizuIntro?: IntroGate;
  }
}

export const INTRO_BOOT_SCRIPT = `(function () {
  var html = document.documentElement, off = false;
  function signedIn() {
    var app = window.__VIZU_SESSION__;
    if (app && (app.access || app.refresh)) return true;
    try {
      return [localStorage, sessionStorage].some(function (s) { return s.getItem("${TOKEN_KEY}") || s.getItem("${REFRESH_TOKEN_KEY}"); });
    } catch (e) { return false; }
  }
  function seen() {
    try {
      var at = Number(localStorage.getItem("${INTRO_SEEN_KEY}"));
      return at > 0 && Date.now() - at < 86400000;
    } catch (e) { return false; }
  }
  var gate = window.__vizuIntro = {
    wanted: function () { return !off && !signedIn() && !seen(); },
    off: function () { off = true; },
    ready: false
  };
  if (location.pathname !== "/" || !gate.wanted()) return;
  html.classList.add("intro-open");
  if (window.matchMedia("${INTRO_PHONE_QUERY}").matches) {
    var watch = new MutationObserver(function () {
      var scene = document.getElementById("intro-scene");
      if (scene) { scene.setAttribute("viewBox", "${INTRO_VIEWBOX.phone}"); watch.disconnect(); }
    });
    watch.observe(html, { childList: true, subtree: true });
  }
  setTimeout(function () { if (!gate.ready) { off = true; html.classList.remove("intro-open"); } }, ${GIVE_UP_MS});
})();`;
