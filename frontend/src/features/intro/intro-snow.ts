// Snow on the intro: the drift the penguin stands on (drawn once per size), falling flakes behind and in front of it,
// and the powder thrown up where it takes off and lands. All on canvases over the photograph.

/** Where the soles are inside the penguin's picture (600 units high). */
const FEET = 578 / 600;

export interface IntroSnow {
  splash: (kind: "takeoff" | "landing") => void;
  stop: () => void;
}

interface Flake { x: number; y: number; r: number; fall: number; sway: number; phase: number; alpha: number }
interface Grain { x: number; y: number; vx: number; vy: number; r: number; age: number; life: number }
interface Puff { x: number; y: number; vx: number; from: number; to: number; age: number; life: number }

const between = (a: number, b: number) => a + Math.random() * (b - a);

/** A round dot with a soft edge, drawn once and stamped for every flake. */
function dot(stops: [number, string][]): HTMLCanvasElement {
  const c = document.createElement("canvas");
  c.width = c.height = 64;
  const g = c.getContext("2d");
  if (g) {
    const fill = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    stops.forEach(([at, colour]) => fill.addColorStop(at, colour));
    g.fillStyle = fill;
    g.fillRect(0, 0, 64, 64);
  }
  return c;
}

export function createIntroSnow(root: HTMLElement, moving: boolean): IntroSnow {
  const el = <T extends Element = HTMLElement>(name: string) => root.querySelector(`#intro-${name}`) as unknown as T;
  const hero = el("hero"), mover = el("mover");
  const layers = [el<HTMLCanvasElement>("ground"), el<HTMLCanvasElement>("snow-back"), el<HTMLCanvasElement>("snow-front")];
  const [ground, back, front] = layers.map((c) => c.getContext("2d"));

  const flake = dot([[0, "rgba(255,255,255,1)"], [0.55, "rgba(255,255,255,.9)"], [1, "rgba(255,255,255,0)"]]);
  const near = dot([[0, "rgba(255,255,255,.85)"], [0.4, "rgba(255,255,255,.55)"], [1, "rgba(255,255,255,0)"]]);
  // thrown snow: white all through, no rim (a rim reads as bubbles or water)
  const crumb = dot([[0, "rgba(255,255,255,1)"], [0.5, "rgba(255,255,255,.95)"], [0.75, "rgba(236,244,255,.6)"], [1, "rgba(225,236,252,0)"]]);
  const mist = dot([[0, "rgba(255,255,255,.95)"], [0.35, "rgba(240,247,255,.6)"], [0.7, "rgba(214,229,249,.22)"], [1, "rgba(214,229,249,0)"]]);

  let w = 0, h = 0, frame = 0, last = 0, clock = 0; // last = 0: no frame drawn yet
  let far: Flake[] = [], close: Flake[] = [];
  let grains: Grain[] = [];
  let puffs: Puff[] = [];

  const newFlake = (r: number, fall: number, alpha: number, y = between(0, h)): Flake =>
    ({ x: between(0, w), y, r, fall, sway: between(8, 26), phase: between(0, 6.3), alpha });

  /** The drift: its far edge behind the penguin's feet, level around the penguin, rolling further away. */
  function drawGround() {
    if (!ground) return;
    ground.clearRect(0, 0, w, h);
    const size = mover.offsetWidth;
    const feet = mover.offsetTop + size * FEET;
    const centre = mover.offsetLeft + size / 2; // offsetLeft ignores the way in: where the penguin will stand
    let seed = 11;
    const rnd = () => (seed = (seed * 9301 + 49297) % 233280) / 233280;

    const drift = (top: number, roll: number, shift: number, colours: [string, string, string]) => {
      ground.beginPath();
      ground.moveTo(-20, h + 20);
      for (let x = -20; x <= w + 20; x += 8) {
        const away = Math.min(1, Math.abs(x - centre) / (size * 1.4));
        ground.lineTo(x, top + away * roll * (Math.sin(x / 170 + shift) + 0.45 * Math.sin(x / 61 + shift * 3)) + Math.sin(x / 29 + shift) * 1.5);
      }
      ground.lineTo(w + 20, h + 20);
      ground.closePath();
      const fill = ground.createLinearGradient(0, top - roll, 0, h);
      fill.addColorStop(0, colours[0]);
      fill.addColorStop(0.35, colours[1]);
      fill.addColorStop(1, colours[2]);
      ground.shadowColor = colours[0];
      ground.shadowBlur = 9;
      ground.fillStyle = fill;
      ground.fill();
      ground.shadowBlur = 0;
    };
    drift(feet - size * 0.2, size * 0.09, 1.3, ["#dbe8f7", "#c3d6ee", "#b4c9e6"]);
    drift(feet - size * 0.1, size * 0.05, 4.1, ["#fbfdff", "#eef5fd", "#cfdff2"]);

    ground.save();
    ground.globalCompositeOperation = "source-atop"; // hollows and glints stay on the snow
    const depth = h - feet + size * 0.3;
    for (let i = 0; i < w / 45; i++) {
      const x = rnd() * w, y = feet - size * 0.15 + rnd() * depth, r = 18 + rnd() * 55;
      const shade = ground.createRadialGradient(x, y, 0, x, y, r);
      const light = rnd() > 0.5;
      shade.addColorStop(0, light ? "rgba(255,255,255,.75)" : "rgba(110,145,195,.2)");
      shade.addColorStop(1, light ? "rgba(255,255,255,0)" : "rgba(110,145,195,0)");
      ground.save();
      ground.translate(x, y);
      ground.scale(1, 0.34);
      ground.translate(-x, -y);
      ground.fillStyle = shade;
      ground.fillRect(x - r, y - r, r * 2, r * 2);
      ground.restore();
    }
    for (let i = 0; i < w * 0.9; i++) {
      const x = rnd() * w, y = feet - size * 0.18 + rnd() * depth;
      ground.fillStyle = rnd() > 0.45 ? "rgba(255,255,255,.95)" : "rgba(130,165,210,.35)";
      ground.fillRect(x, y, rnd() > 0.93 ? 2 : 1, 1);
    }
    ground.restore();
  }

  function resize() {
    w = hero.clientWidth;
    h = hero.clientHeight;
    if (!w || !h) return;
    const scale = Math.min(window.devicePixelRatio || 1, 2);
    layers.forEach((c) => {
      c.width = Math.round(w * scale);
      c.height = Math.round(h * scale);
      c.getContext("2d")?.setTransform(scale, 0, 0, scale, 0, 0);
    });
    drawGround();
    if (!moving) return;
    const area = w * h;
    far = [
      ...Array.from({ length: Math.min(220, Math.round(area / 3800)) }, () => newFlake(between(0.9, 2.1), between(24, 48), between(0.6, 0.95))),
      ...Array.from({ length: Math.min(90, Math.round(area / 11000)) }, () => newFlake(between(2.2, 3.8), between(48, 80), between(0.8, 1))),
    ];
    close = Array.from({ length: Math.min(22, Math.round(area / 45000) + 6) }, () => newFlake(between(4.5, 9.5), between(85, 140), between(0.5, 0.8)));
  }

  function fall(g: CanvasRenderingContext2D, flakes: Flake[], sprite: HTMLCanvasElement, dt: number) {
    for (const f of flakes) {
      f.y += f.fall * dt;
      f.x += (6 + Math.sin(clock * 0.9 + f.phase) * f.sway) * dt; // a light wind to the right
      if (f.y > h + f.r) Object.assign(f, { y: -f.r, x: between(0, w) });
      if (f.x > w + f.r) f.x = -f.r;
      else if (f.x < -f.r) f.x = w + f.r;
      g.globalAlpha = f.alpha;
      g.drawImage(sprite, f.x - f.r, f.y - f.r, f.r * 2, f.r * 2);
    }
  }

  function tick(now: number) {
    const dt = Math.min(0.05, (now - last) / 1000);
    last = now;
    clock += dt;
    if (back && front) {
      back.clearRect(0, 0, w, h);
      front.clearRect(0, 0, w, h);
      fall(back, far, flake, dt);

      const size = mover.offsetWidth, k = size / 300;
      const floor = mover.offsetTop + size * FEET + size * 0.05;
      puffs = puffs.filter((p) => (p.age += dt) < p.life);
      for (const p of puffs) {
        const t = p.age / p.life;
        const r = p.from + (p.to - p.from) * Math.sqrt(t);
        p.x += p.vx * dt;
        p.y -= r * 0.35 * dt; // the cloud lifts as it spreads
        front.globalAlpha = 0.85 * (1 - t);
        front.drawImage(mist, p.x - r, p.y - r * 0.7, r * 2, r * 1.4);
      }
      grains = grains.filter((p) => (p.age += dt) < p.life && (p.vy < 0 || p.y < floor));
      for (const p of grains) {
        p.vy += 900 * k * dt;
        p.x += p.vx * dt;
        p.y += p.vy * dt;
        // stretched along the flight, as a fast grain looks
        const long = p.r * Math.min(1.7, 1 + Math.hypot(p.vx, p.vy) / (700 * k));
        front.globalAlpha = Math.min(1, 2.2 * (1 - p.age / p.life));
        front.save();
        front.translate(p.x, p.y);
        front.rotate(Math.atan2(p.vy, p.vx));
        front.drawImage(crumb, -long, -p.r, long * 2, p.r * 2);
        front.restore();
      }
      fall(front, close, near, dt);
    }
    frame = requestAnimationFrame(tick);
  }

  const watch = new ResizeObserver(resize);
  watch.observe(hero);
  resize();
  if (moving) {
    last = performance.now();
    frame = requestAnimationFrame(tick);
  }

  return {
    splash: (kind) => {
      if (!moving) return;
      const box = mover.getBoundingClientRect(); // with the way in: where the penguin is now
      const size = box.width, k = size / 300;
      const x = box.left - hero.getBoundingClientRect().left + size / 2;
      const y = mover.offsetTop + size * FEET;
      const landing = kind === "landing";
      for (let i = 0; i < (landing ? 260 : 140); i++) {
        const side = Math.random() < 0.5 ? -1 : 1;
        grains.push({
          x: x + side * size * between(0.08, 0.4), y: y - between(0, size * 0.06),
          vx: side * (landing ? 420 : 270) * k * Math.random() ** 0.6, vy: -(landing ? 700 : 560) * k * between(0.15, 1) * Math.random() ** 0.35,
          r: (0.7 + 3.4 * Math.random() ** 3) * k + 0.4, age: 0, life: between(0.55, 1.3),
        });
      }
      for (let i = 0; i < (landing ? 22 : 12); i++) {
        const side = i % 2 ? 1 : -1;
        puffs.push({ x: x + side * size * between(0.12, 0.46), y: y - size * between(0, 0.16), vx: side * between(30, 170) * k,
                     from: size * 0.07, to: size * between(0.16, 0.3), age: 0, life: between(0.5, 0.95) });
      }
    },
    stop: () => {
      cancelAnimationFrame(frame);
      watch.disconnect();
    },
  };
}
