// Draws the pictures of the study reminders: the VIZU penguin with a scarf in the German colours, three variants.
//
//   node scripts/generate-reminder-art.mjs
//
// Writes frontend/public/reminders/ (web: icon 512, big picture 1024x512, badge 96) and the same art into the Android app's
// resources. To use other artwork, replace the PNG files; the names must stay.

import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

import sharp from "sharp";

const FRONTEND = join(dirname(fileURLToPath(import.meta.url)), "..");
const WEB = join(FRONTEND, "public", "reminders");
const APP_RES = join(FRONTEND, "..", "mobile", "android", "app", "src", "main", "res");
const FONT = "'Segoe UI', Arial, Helvetica, sans-serif";

const DEFS = `
<defs>
  <radialGradient id="body" cx="0.35" cy="0.3" r="0.9"><stop offset="0" stop-color="#4c63ab"/><stop offset="0.5" stop-color="#25346a"/><stop offset="1" stop-color="#101838"/></radialGradient>
  <radialGradient id="belly" cx="0.4" cy="0.3" r="0.85"><stop offset="0" stop-color="#ffffff"/><stop offset="0.65" stop-color="#eaeff8"/><stop offset="1" stop-color="#c6d1e6"/></radialGradient>
  <linearGradient id="beak" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffc94d"/><stop offset="1" stop-color="#ee8a00"/></linearGradient>
  <linearGradient id="flip" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#3a4e92"/><stop offset="1" stop-color="#141c40"/></linearGradient>
</defs>`;

/** A scarf band: black, red, gold stripes, on a light edge so the black one stands out from the dark body. */
const scarf = `
<g>
  <path d="M49 103 Q100 128 151 103 L153 128 Q100 154 47 128 Z" fill="#ffffff" opacity="0.85"/>
  <path d="M50 105 Q100 130 150 105 L150.6 112 Q100 137.5 49.4 112 Z" fill="#16161a"/>
  <path d="M49.4 112 Q100 137.5 150.6 112 L151.3 119.5 Q100 145 48.7 119.5 Z" fill="#dd1c1c"/>
  <path d="M48.7 119.5 Q100 145 151.3 119.5 L152 126.5 Q100 152 48 126.5 Z" fill="#ffc51f"/>
  <g transform="translate(126 122) rotate(-9)">
    <rect x="-1.5" y="-1.5" width="25" height="45" rx="4" fill="#ffffff" opacity="0.85"/>
    <rect x="0" y="0" width="7.4" height="42" fill="#16161a"/>
    <rect x="7.4" y="0" width="7.4" height="42" fill="#dd1c1c"/>
    <rect x="14.8" y="0" width="7.2" height="42" fill="#ffc51f"/>
    <path d="M1.5 42 v6 M6 42 v6 M10.5 42 v6 M15 42 v6 M19.5 42 v6" stroke="#ffc51f" stroke-width="2" stroke-linecap="round"/>
  </g>
</g>`;

const head = `
<ellipse cx="100" cy="66" rx="52" ry="46" fill="url(#body)"/>
<ellipse cx="85" cy="75" rx="23" ry="25" fill="url(#belly)"/>
<ellipse cx="115" cy="75" rx="23" ry="25" fill="url(#belly)"/>
<ellipse cx="100" cy="87" rx="24" ry="18" fill="url(#belly)"/>
<circle cx="70" cy="86" r="6" fill="#ff8fa3" opacity="0.55"/>
<circle cx="130" cy="86" r="6" fill="#ff8fa3" opacity="0.55"/>
<circle cx="86" cy="70" r="10" fill="#ffffff" stroke="#9fb0d2" stroke-width="0.8"/>
<circle cx="114" cy="70" r="10" fill="#ffffff" stroke="#9fb0d2" stroke-width="0.8"/>
<circle cx="87" cy="71" r="6" fill="#111a33"/><circle cx="113" cy="71" r="6" fill="#111a33"/>
<circle cx="89.4" cy="68.6" r="2.2" fill="#ffffff"/><circle cx="115.4" cy="68.6" r="2.2" fill="#ffffff"/>
<path d="M89 82 Q100 75 111 82 Q108 96 100 98 Q92 96 89 82 Z" fill="url(#beak)"/>
<path d="M91 86.5 Q100 90.5 109 86.5" fill="none" stroke="#c46a00" stroke-width="1.3" stroke-linecap="round" opacity="0.6"/>`;

const body = `
<ellipse cx="100" cy="186" rx="58" ry="7" fill="#0a1240" opacity="0.16"/>
<ellipse cx="78" cy="184" rx="17" ry="8" fill="url(#beak)"/>
<ellipse cx="122" cy="184" rx="17" ry="8" fill="url(#beak)"/>
<ellipse cx="100" cy="130" rx="56" ry="56" fill="url(#body)"/>
<ellipse cx="100" cy="143" rx="38" ry="41" fill="url(#belly)"/>`;

const flippers = `
<path d="M50 124 C32 134 30 160 48 168 C62 170 72 160 72 150 C60 152 54 140 56 126 Z" fill="url(#flip)"/>
<path d="M150 124 C168 134 170 160 152 168 C138 170 128 160 128 150 C140 152 146 140 144 126 Z" fill="url(#flip)"/>`;

const book = `
<g>
  <path d="M56 143 Q78 135 100 146 Q122 135 144 143 L144 177 Q122 169 100 180 Q78 169 56 177 Z" fill="#c1121f"/>
  <path d="M60 141 Q80 133 100 144 L100 174 Q80 164 60 171 Z" fill="#ffffff"/>
  <path d="M140 141 Q120 133 100 144 L100 174 Q120 164 140 171 Z" fill="#f1f4fb"/>
  <path d="M67 147 q14 -3 26 3 M67 154 q14 -3 26 3 M67 161 q14 -3 26 3 M107 150 q12 -6 26 -3 M107 157 q12 -6 26 -3 M107 164 q12 -6 26 -3" fill="none" stroke="#8a99c4" stroke-width="2" stroke-linecap="round"/>
  <path d="M100 144 V176" stroke="#c9d2ea" stroke-width="1.6"/>
</g>`;

const card = (x, y, angle, color, article, word) => `
<g transform="translate(${x} ${y}) rotate(${angle})">
  <rect x="-22" y="-27" width="44" height="54" rx="6" fill="#0a1240" opacity="0.18" transform="translate(1.5 2.5)"/>
  <rect x="-22" y="-27" width="44" height="54" rx="6" fill="#ffffff" stroke="#c9d2ea" stroke-width="1"/>
  <path d="M-22 -21 a6 6 0 0 1 6 -6 h32 a6 6 0 0 1 6 6 v7 h-44 z" fill="${color}"/>
  <text x="0" y="-16.6" text-anchor="middle" font-family="${FONT}" font-size="9" font-weight="700" fill="#ffffff">${article}</text>
  <text x="0" y="5" text-anchor="middle" font-family="${FONT}" font-size="14" font-weight="800" fill="#111a33">${word}</text>
  <path d="M-12 14 h24 M-8 20 h16" stroke="#c9d2ea" stroke-width="2.4" stroke-linecap="round"/>
</g>`;

const cards = card(68, 156, -17, "#1d4ed8", "der", "") + card(132, 156, 17, "#15803d", "das", "") + card(100, 152, 0, "#c1121f", "die", "Tür");

const headphones = `
<g>
  <path d="M48 66 C46 2 154 2 152 66" fill="none" stroke="#16161a" stroke-width="9" stroke-linecap="round"/>
  <path d="M52 52 C60 16 140 16 148 52" fill="none" stroke="#ffc51f" stroke-width="2.6" stroke-linecap="round" opacity="0.9"/>
  <rect x="36" y="52" width="22" height="38" rx="11" fill="#dd1c1c" stroke="#ffffff" stroke-width="2"/>
  <rect x="142" y="52" width="22" height="38" rx="11" fill="#dd1c1c" stroke="#ffffff" stroke-width="2"/>
  <rect x="42" y="60" width="8" height="22" rx="4" fill="#7a0811" opacity="0.55"/>
  <rect x="150" y="60" width="8" height="22" rx="4" fill="#7a0811" opacity="0.55"/>
</g>`;

const note = (x, y, s, color) => `
<g transform="translate(${x} ${y}) scale(${s})" fill="${color}">
  <ellipse cx="0" cy="14" rx="6" ry="4.6" transform="rotate(-18 0 14)"/><ellipse cx="18" cy="10" rx="6" ry="4.6" transform="rotate(-18 18 10)"/>
  <path d="M4 13 V-8 L24 -12 V9 H21 V-6 L7 -3 V13 Z"/>
</g>`;

const clapper = `
<g transform="translate(100 160)">
  <rect x="-32" y="-10" width="64" height="30" rx="4" fill="#16161a" stroke="#ffffff" stroke-width="1.6"/>
  <g transform="rotate(-9 -32 -12)">
    <rect x="-32" y="-22" width="64" height="11" rx="2" fill="#16161a" stroke="#ffffff" stroke-width="1.6"/>
    <path d="M-24 -22 l8 11 h8 l-8 -11 z M-4 -22 l8 11 h8 l-8 -11 z M16 -22 l8 11 h7 l-8 -11 z" fill="#ffffff"/>
  </g>
  <path d="M-6 -2 L12 6 L-6 14 Z" fill="#ffc51f"/>
</g>`;

const penguin = {
  kurs: `${body}${head}${scarf}${book}${flippers}`,
  wortschatz: `${body}${head}${scarf}${cards}${flippers}`,
  media: `${body}${head}${scarf}${clapper}${flippers}${headphones}${note(20, 18, 0.95, "#ffc51f")}${note(166, 100, 0.8, "#dd1c1c")}`,
};

const BIG = {
  kurs: { title: "Auf geht's!", sub: "Dars vaqti" },
  wortschatz: { title: "Neue Wörter!", sub: "So'z vaqti" },
  media: { title: "Feierabend!", sub: "Musiqa va film vaqti" },
};

const sticker = (kind) => `<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 200 200">${DEFS}${penguin[kind]}</svg>`;

const big = (kind) => `<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="512" viewBox="0 0 512 256">${DEFS}
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0e1834"/><stop offset="1" stop-color="#1f3a7a"/></linearGradient>
  <rect width="512" height="256" fill="url(#bg)"/>
  <circle cx="392" cy="128" r="112" fill="#ffffff" opacity="0.1"/>
  <circle cx="30" cy="250" r="90" fill="#ffc51f" opacity="0.08"/>
  <g transform="translate(272 14) scale(1.2)">${penguin[kind]}</g>
  <text x="32" y="112" font-family="${FONT}" font-size="38" font-weight="800" fill="#ffffff">${BIG[kind].title}</text>
  <text x="32" y="148" font-family="${FONT}" font-size="21" font-weight="600" fill="#cdd8f6">${BIG[kind].sub}</text>
  <rect x="32" y="170" width="30" height="7" rx="2" fill="#16161a"/><rect x="62" y="170" width="30" height="7" fill="#dd1c1c"/><rect x="92" y="170" width="30" height="7" rx="2" fill="#ffc51f"/>
</svg>`;

// the status-bar mark: only the shape counts (Android paints it in one colour)
const BADGE = `<svg xmlns="http://www.w3.org/2000/svg" width="96" height="96" viewBox="0 0 96 96">
  <mask id="m">
    <rect width="96" height="96" fill="#000"/>
    <ellipse cx="48" cy="34" rx="27" ry="28" fill="#fff"/>
    <ellipse cx="48" cy="62" rx="31" ry="28" fill="#fff"/>
    <ellipse cx="34" cy="89" rx="12" ry="5" fill="#fff"/><ellipse cx="62" cy="89" rx="12" ry="5" fill="#fff"/>
    <ellipse cx="39" cy="35" rx="11" ry="13" fill="#000"/><ellipse cx="57" cy="35" rx="11" ry="13" fill="#000"/>
    <circle cx="40" cy="33" r="5" fill="#fff"/><circle cx="56" cy="33" r="5" fill="#fff"/>
    <path d="M40 42 Q48 38 56 42 L48 52 Z" fill="#fff"/>
    <path d="M18 52 Q48 66 78 52 L78 61 Q48 76 18 61 Z" fill="#000"/>
    <ellipse cx="48" cy="79" rx="16" ry="9" fill="#000"/>
  </mask>
  <rect width="96" height="96" fill="#fff" mask="url(#m)"/>
</svg>`;

async function png(svg, width, height, ...targets) {
  const data = await sharp(Buffer.from(svg)).resize(width, height).png({ compressionLevel: 9 }).toBuffer();
  for (const target of targets) {
    mkdirSync(dirname(target), { recursive: true });
    writeFileSync(target, data);
  }
}

for (const kind of Object.keys(penguin)) {
  await png(sticker(kind), 512, 512, join(WEB, `${kind}.png`));
  await png(big(kind), 1024, 512, join(WEB, `${kind}-big.png`), join(APP_RES, "drawable-nodpi", `reminder_${kind}_big.png`));
  await png(sticker(kind), 256, 256, join(APP_RES, "drawable-nodpi", `reminder_${kind}.png`));
}
await png(BADGE, 96, 96, join(WEB, "badge.png"));
for (const [density, size] of [["mdpi", 24], ["hdpi", 36], ["xhdpi", 48], ["xxhdpi", 72], ["xxxhdpi", 96]]) {
  await png(BADGE, size, size, join(APP_RES, `drawable-${density}`, "ic_stat_reminder.png"));
}
console.log("reminder art written");
