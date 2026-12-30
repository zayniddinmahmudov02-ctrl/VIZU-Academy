// The penguin's movements, taken from the owner's sample: three hops in (0.8 s each, after 0.6 s), squash and stretch on
// landing with the shadow following, then the wing waves, the beak moves and the speech bubble appears. One more hop on the
// spot when the site is opened. The background never moves.

import { INTRO_PHONE_QUERY, INTRO_VIEWBOX } from "./intro-boot";

export const INTRO_HELLO = "Men nemis tilini VIZU bilan oʻrganyapman.\nSen ham oʻrgan!";

export interface IntroMotion {
  /** Plays the entrance. */
  run: () => void;
  /** One hop on the spot; done when the penguin has landed. Still on its way in, it hurries first. */
  hop: () => Promise<void>;
  stop: () => void;
}

const pose = (y: number, r: number, sx: number, sy: number) => `translateY(${y}px) rotate(${r}deg) scale(${sx},${sy})`;
const RISE = "cubic-bezier(.2,.7,.5,1)";
const FALL = "cubic-bezier(.5,0,.8,.35)";

export function createIntroMotion(root: HTMLElement): IntroMotion {
  const el = <T extends Element = HTMLElement>(name: string) => root.querySelector(`#intro-${name}`) as unknown as T;
  const hero = el("hero");
  const scene = el<SVGSVGElement>("scene");
  const mover = el("mover");
  const jumper = el("jumper");
  const shade = el("shade");
  const bubble = el("bubble");
  const narrow = window.matchMedia(INTRO_PHONE_QUERY);
  const still = window.matchMedia("(prefers-reduced-motion: reduce)");
  let anims: Animation[] = [];
  let talkTimer = 0;

  const fit = () => scene.setAttribute("viewBox", narrow.matches ? INTRO_VIEWBOX.phone : INTRO_VIEWBOX.wide);
  narrow.addEventListener("change", fit);
  fit();

  function talk() {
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
      talk();
      return;
    }
    bubble.classList.add("intro-wait");
    const left = mover.offsetLeft, w = mover.offsetWidth, W = hero.clientWidth;
    const fromLeft = left + w / 2 > W / 2; // it comes across the whole picture, from the side it does not stand on
    const dx = fromLeft ? -(left + w + 10) : W - left + 10;
    const H = narrow.matches ? 100 : 180, tilt = fromLeft ? 9 : -9, hop = 800, total = 2750, delay = 600;
    const k: Keyframe[] = [];
    const sh: Keyframe[] = [];
    for (let i = 0; i < 3; i++) {
      k.push({ offset: (i * hop) / total, transform: pose(0, 0, 1.14, 0.84), easing: RISE });
      k.push({ offset: (i * hop + hop / 2) / total, transform: pose(-H, tilt, 0.95, 1.07), easing: FALL });
      sh.push({ offset: (i * hop) / total, transform: "scale(1)", opacity: 1 });
      sh.push({ offset: (i * hop + hop / 2) / total, transform: "scale(.5)", opacity: 0.5 });
    }
    k.push({ offset: (3 * hop) / total, transform: pose(0, 0, 1.18, 0.8) }, { offset: 2580 / total, transform: pose(0, 0, 0.95, 1.06) }, { offset: 1, transform: pose(0, 0, 1, 1) });
    sh.push({ offset: (3 * hop) / total, transform: "scale(1)", opacity: 1 }, { offset: 1, transform: "scale(1)", opacity: 1 });
    const opt: KeyframeAnimationOptions = { duration: total, delay, fill: "both" };
    anims.push(mover.animate([{ offset: 0, transform: `translateX(${dx}px)` }, { offset: (3 * hop) / total, transform: "translateX(0)" }, { offset: 1, transform: "translateX(0)" }], opt));
    anims.push(shade.animate(sh, opt));
    const j = jumper.animate(k, opt);
    anims.push(j);
    mover.classList.add("intro-here"); // shown only now: the animation already holds it outside the screen
    j.onfinish = () => {
      jumper.classList.add("intro-wave");
      talk();
    };
  }

  async function hop() {
    if (still.matches || !jumper.animate) return;
    try {
      const coming = anims.filter((a) => a.playState !== "finished");
      coming.forEach((a) => a.updatePlaybackRate(4));
      await Promise.all(coming.map((a) => a.finished));
      const H = narrow.matches ? 110 : 170;
      const up = jumper.animate([
        { offset: 0, transform: pose(0, 0, 1, 1) },
        { offset: 0.18, transform: pose(0, 0, 1.14, 0.84), easing: RISE },
        { offset: 0.5, transform: pose(-H, 0, 0.95, 1.07), easing: FALL },
        { offset: 0.82, transform: pose(0, 0, 1.18, 0.8) },
        { offset: 1, transform: pose(0, 0, 1, 1) },
      ], { duration: 850 });
      anims.push(up, shade.animate([
        { offset: 0.18, transform: "scale(1)", opacity: 1 },
        { offset: 0.5, transform: "scale(.5)", opacity: 0.5 },
        { offset: 0.82, transform: "scale(1)", opacity: 1 },
      ], { duration: 850 }));
      await up.finished;
    } catch {
      // stopped on the way (the page was left): nothing to wait for
    }
  }

  return {
    run,
    hop,
    stop: () => {
      reset();
      narrow.removeEventListener("change", fit);
    },
  };
}
