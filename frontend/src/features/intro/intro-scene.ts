// Alps + Neuschwanstein from the owner's sample (copied unchanged; ids prefixed). The pines are generated here, at import
// time, so the server already sends them and nothing pops in after the page loads.

function forest(): string {
  let seed = 7;
  const rnd = () => {
    seed = (seed * 9301 + 49297) % 233280;
    return seed / 233280;
  };
  let out = "";
  const pine = (x: number, y: number, s: string, c: string) => {
    const at = `translate(${x} ${y}) scale(${s})`;
    out += `<path d="M0 -62 L15 -34 H8 L21 -12 H12 L27 14 H-27 L-12 -12 H-21 L-8 -34 H-15Z" transform="${at}" fill="${c}"/>`;
    out += `<path d="M0 -62 L11 -41 L4 -45 L0 -39 L-5 -45 L-11 -41Z" transform="${at}" fill="#F4F9FF"/>`;
  };
  const rows: [number, number, string][] = [[712, 0.55, "#3D6B5A"], [764, 0.8, "#2B5445"], [824, 1.1, "#1D4035"]];
  rows.forEach((r) => {
    for (let x = -10; x < 1460; x += 30 * r[1] + rnd() * 14) {
      let y = r[0] + rnd() * 26;
      let s = r[1] * (0.75 + rnd() * 0.5);
      if (r[0] < 730 && x > 720 && x < 1100) {
        y += 22;
        s *= 0.7;
      }
      pine(Math.round(x), Math.round(y), s.toFixed(2), r[2]);
    }
  });
  return out;
}

export const INTRO_SCENE_SVG = `<defs>
<linearGradient id="intro-sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9CCAF3"/><stop offset=".6" stop-color="#D6EAFB"/><stop offset="1" stop-color="#FFE8CC"/></linearGradient>
<radialGradient id="intro-sun"><stop offset="0" stop-color="#FFF7D6"/><stop offset=".35" stop-color="#FFF0B8"/><stop offset="1" stop-color="#FFF0B8" stop-opacity="0"/></radialGradient>
</defs>
<rect x="0" y="-600" width="1440" height="601" fill="#9CCAF3"/>
<rect width="1440" height="900" fill="url(#intro-sky)"/>
<circle cx="1190" cy="200" r="130" fill="url(#intro-sun)"/>
<g fill="#FFFFFF" opacity=".85">
<path d="M640 170 a30 30 0 0 1 52-14 a42 42 0 0 1 76 8 a28 28 0 0 1 20 50 h-150 a24 24 0 0 1 2-44z"/>
<path d="M1010 196 a22 22 0 0 1 38-10 a32 32 0 0 1 58 6 a20 20 0 0 1 14 36 h-112 a18 18 0 0 1 2-32z"/>
</g>
<path d="M0 520 L110 400 L170 450 L300 300 L390 420 L470 370 L560 470 L660 330 L780 460 L900 280 L1010 420 L1100 350 L1220 470 L1330 330 L1440 440 V900 H0Z" fill="#94ACD0"/>
<g fill="#F7FAFF">
<path d="M300 300 L260 346 L282 340 L296 362 L314 342 L336 348Z"/>
<path d="M660 330 L631 370 L648 366 L662 388 L678 370 L700 373Z"/>
<path d="M900 280 L868 328 L886 322 L900 350 L920 326 L942 333Z"/>
<path d="M1330 330 L1302 366 L1318 362 L1330 384 L1346 366 L1368 368Z"/>
<path d="M110 400 L90 422 L106 418 L116 432 L126 418 L135 421Z"/>
</g>
<path d="M0 600 C150 500 260 540 360 580 C470 500 560 520 640 590 L760 540 C860 500 1000 560 1080 590 C1200 500 1320 520 1440 560 V900 H0Z" fill="#6789A6"/>
<path d="M0 650 C200 626 460 640 660 672 C460 716 200 724 0 712Z" fill="#A9D4F2"/>
<path d="M60 672 h120 M230 690 h160 M120 700 h70" stroke="#FFFFFF" stroke-width="3" stroke-linecap="round" opacity=".7"/>
<path d="M560 900 C620 780 670 700 730 640 L780 596 L1040 590 C1110 650 1190 730 1260 900Z" fill="#365F50"/>
<g id="intro-castle">
<path d="M716 652 L730 594 L770 600 L800 578 L1074 584 L1092 626 L1100 668 L1010 694 L930 660 L860 696 L800 668 L752 684Z" fill="#C9C4B7"/>
<path d="M730 594 L752 684 L800 668 L790 610Z M930 660 L1010 694 L990 610 L940 600Z M1074 584 L1100 668 L1060 640Z" fill="#AFA99B"/>
<g fill="#F8F4EA">
<rect x="752" y="440" width="140" height="150"/>
<rect x="890" y="480" width="64" height="108"/>
<rect x="950" y="420" width="36" height="170"/>
<rect x="984" y="500" width="48" height="92"/>
<rect x="738" y="398" width="20" height="196"/>
<rect x="884" y="398" width="18" height="120"/>
<rect x="842" y="328" width="28" height="140"/>
<rect x="868" y="362" width="13" height="50"/>
<path d="M752 442 L778 384 L804 442Z"/>
</g>
<g fill="#DDD5C3">
<rect x="750" y="398" width="8" height="196"/><rect x="895" y="398" width="7" height="82"/><rect x="861" y="328" width="9" height="112"/><rect x="974" y="420" width="12" height="170"/><rect x="872" y="440" width="20" height="150"/><rect x="944" y="480" width="6" height="108"/>
<rect x="836" y="346" width="40" height="9"/><rect x="734" y="432" width="28" height="7"/><rect x="946" y="420" width="44" height="8"/>
</g>
<g fill="#4C6283">
<path d="M796 442 L812 394 L872 394 L894 442Z"/>
<path d="M886 482 L898 454 L950 454 L962 482Z"/>
<path d="M980 502 L992 476 L1024 476 L1036 502Z"/>
<path d="M733 400 L748 340 L763 400Z"/>
<path d="M880 400 L893 348 L906 400Z"/>
<path d="M834 330 L856 258 L878 330Z"/>
<path d="M865 364 L874.5 330 L884 364Z"/>
<path d="M944 422 L968 356 L992 422Z"/>
<path d="M944 428 L950 398 L956 428Z M980 428 L986 398 L992 428Z"/>
<path d="M752 442 L778 378 L804 442 L796 442 L778 396 L760 442Z"/>
</g>
<path d="M856 258 v-16 M748 340 v-14 M968 356 v-14 M893 348 v-12 M778 378 v-14" stroke="#4C6283" stroke-width="3"/>
<g fill="#B25740">
<rect x="1030" y="514" width="44" height="90"/>
<rect x="1024" y="490" width="17" height="116"/>
<rect x="1064" y="490" width="17" height="116"/>
<path d="M1034 516 v-12 h8 v6 h8 v-6 h8 v6 h8 v-6 h6 v12Z"/>
</g>
<g fill="#4C6283"><path d="M1020 492 L1032.5 458 L1045 492Z"/><path d="M1060 492 L1072.5 458 L1085 492Z"/></g>
<path d="M1043 604 v-24 a10 10 0 0 1 20 0 v24Z" fill="#4A2A22"/>
<g stroke="#566A86" stroke-width="7" stroke-linecap="round">
<path d="M766 462 v9 M784 462 v9 M802 462 v9 M820 462 v9 M838 462 v9 M856 462 v9"/>
<path d="M766 496 v12 M784 496 v12 M802 496 v12 M820 496 v12 M838 496 v12 M856 496 v12"/>
<path d="M766 532 v12 M784 532 v12 M802 532 v12 M820 532 v12 M838 532 v12 M856 532 v12"/>
<path d="M766 566 v8 M802 566 v8 M838 566 v8 M900 502 v12 M916 502 v12 M932 502 v12 M900 536 v12 M916 536 v12 M932 536 v12"/>
</g>
<g stroke="#566A86" stroke-width="5" stroke-linecap="round">
<path d="M852 372 v10 M852 404 v10 M748 412 v10 M748 458 v10 M893 414 v10 M961 444 v10 M961 478 v10 M961 512 v10 M961 546 v10 M998 520 v10 M1012 520 v10 M998 552 v10 M1012 552 v10 M778 420 v10 M1032 522 v8 M1072 522 v8 M1046 536 v10 M1060 536 v10"/>
</g>
<path d="M758 518 h108" stroke="#C9C0AC" stroke-width="5"/>
</g>
<g id="intro-forest">` + forest() + `</g>
<path d="M0 812 C300 766 620 836 900 806 C1100 784 1300 790 1440 812 V900 H0Z" fill="#F4F9FF"/>
<path d="M0 856 C360 826 760 888 1080 852 C1220 838 1340 842 1440 852 V900 H0Z" fill="#E3EEFA"/>`;
