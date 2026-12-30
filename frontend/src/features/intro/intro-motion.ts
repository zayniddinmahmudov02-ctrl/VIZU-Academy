// The penguin's movements, taken from the owner's sample: three hops in (0.8 s each, after 0.6 s), squash and stretch on
// landing with the shadow following, then the wing waves, the beak moves and the speech bubble appears. The background
// never moves.

import { INTRO_PHONE_QUERY, INTRO_VIEWBOX } from "./intro-boot";

export const INTRO_HELLO = "Menda B2 sertifikati bor!\nSenda-chi?";

export interface IntroMotion {
  /** Plays the entrance (again). */
  run: () => void;
  /** Puts a line into the bubble and moves the beak. */
  talk: (text: string) => void;
  stop: () => void;
}

export function createIntroMotion(root: HTMLElement): IntroMotion {
  const el = <T extends Element = HTMLElement>(name: string) => root.querySelector(`#intro-${name}`) as unknown as T;
  const hero = el("hero");
  const scene = el<SVGSVGElement>("scene");
  const mover = el("mover");
  const jumper = el("jumper");
  const shade = el("shade");
  const bubble = el("bubble");
  const say = el("say");
  const narrow = window.matchMedia(INTRO_PHONE_QUERY);
  const still = window.matchMedia("(prefers-reduced-motion: reduce)");
  let anims: Animation[] = [];
  let talkTimer = 0;

  const fit = () => scene.setAttribute("viewBox", narrow.matches ? INTRO_VIEWBOX.phone : INTRO_VIEWBOX.wide);
  narrow.addEventListener("change", fit);
  fit();

  function talk(text: string) {
    window.clearTimeout(talkTimer);
    say.textContent = text;
    bubble.classList.remove("intro-wait");
    if (still.matches) return;
    jumper.classList.add("intro-talk");
    talkTimer = window.setTimeout(() => jumper.classList.remove("intro-talk"), 1500);
  }

  function reset() {
    anims.forEach((a) => a.cancel());
    anims = [];
    window.clearTimeout(talkTimer);
    jumper.classList.remove("intro-talk", "intro-wave");
  }

  function run() {
    reset();
    if (still.matches || !jumper.animate) {
      mover.classList.add("intro-here");
      talk(INTRO_HELLO);
      return;
    }
    bubble.classList.add("intro-wait");
    const left = mover.offsetLeft, w = mover.offsetWidth, W = hero.clientWidth;
    const fromLeft = left + w / 2 > W / 2; // desktop: left to right; phone: right to left
    const dx = fromLeft ? -(left + w + 10) : W - left + 10;
    const H = narrow.matches ? 100 : 180, tilt = fromLeft ? 9 : -9, hop = 800, total = 2750, delay = 600;
    const f = (y: number, r: number, sx: number, sy: number) => `translateY(${y}px) rotate(${r}deg) scale(${sx},${sy})`;
    const k: Keyframe[] = [];
    const sh: Keyframe[] = [];
    for (let i = 0; i < 3; i++) {
      k.push({ offset: (i * hop) / total, transform: f(0, 0, 1.14, 0.84), easing: "cubic-bezier(.2,.7,.5,1)" });
      k.push({ offset: (i * hop + hop / 2) / total, transform: f(-H, tilt, 0.95, 1.07), easing: "cubic-bezier(.5,0,.8,.35)" });
      sh.push({ offset: (i * hop) / total, transform: "scale(1)", opacity: 1 });
      sh.push({ offset: (i * hop + hop / 2) / total, transform: "scale(.5)", opacity: 0.5 });
    }
    k.push({ offset: (3 * hop) / total, transform: f(0, 0, 1.18, 0.8) }, { offset: 2580 / total, transform: f(0, 0, 0.95, 1.06) }, { offset: 1, transform: f(0, 0, 1, 1) });
    sh.push({ offset: (3 * hop) / total, transform: "scale(1)", opacity: 1 }, { offset: 1, transform: "scale(1)", opacity: 1 });
    const opt: KeyframeAnimationOptions = { duration: total, delay, fill: "both" };
    anims.push(mover.animate([{ offset: 0, transform: `translateX(${dx}px)` }, { offset: (3 * hop) / total, transform: "translateX(0)" }, { offset: 1, transform: "translateX(0)" }], opt));
    anims.push(shade.animate(sh, opt));
    const j = jumper.animate(k, opt);
    anims.push(j);
    mover.classList.add("intro-here"); // shown only now: the animation already holds it outside the screen
    j.onfinish = () => {
      jumper.classList.add("intro-wave");
      talk(INTRO_HELLO);
    };
  }

  return {
    run,
    talk,
    stop: () => {
      reset();
      narrow.removeEventListener("change", fit);
    },
  };
}
