// The script in <head> (app/layout.tsx) that puts the opening screen over "/" before the first paint, on every load of "/": opening the
// site, the Android app or the installed web app. A visit to "/" from inside the site is no new load and gets none.

export const INTRO_PHONE_QUERY = "(max-width:760px)";
export const INTRO_VIEWBOX = { wide: "0 0 1440 900", phone: "638 -300 540 1200" };

/** If the page's own code has not taken over by then (no network for the scripts), the page underneath is given back. */
const GIVE_UP_MS = 10_000;

export interface IntroGate {
  /** Set by the intro component once it runs. */
  ready: boolean;
}

declare global {
  interface Window {
    __vizuIntro?: IntroGate;
  }
}

export const INTRO_BOOT_SCRIPT = `(function () {
  var html = document.documentElement;
  var gate = window.__vizuIntro = { ready: false };
  if (location.pathname !== "/") return;
  html.classList.add("intro-open");
  if (window.matchMedia("${INTRO_PHONE_QUERY}").matches) {
    var watch = new MutationObserver(function () {
      var scene = document.getElementById("intro-scene");
      if (scene) { scene.setAttribute("viewBox", "${INTRO_VIEWBOX.phone}"); watch.disconnect(); }
    });
    watch.observe(html, { childList: true, subtree: true });
  }
  setTimeout(function () { if (!gate.ready) html.classList.remove("intro-open"); }, ${GIVE_UP_MS});
})();`;
