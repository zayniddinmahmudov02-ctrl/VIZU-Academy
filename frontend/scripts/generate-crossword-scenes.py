#!/usr/bin/env python3
"""Generate the painterly SVG scenes + travel map for the crossword game "Deutschland Reise".

Deterministic (seeded random, stdlib only). Re-run any time:

    python frontend/scripts/generate-crossword-scenes.py

Writes:
    frontend/public/crossword/scenes/<slug>.svg   (10 city scenes, viewBox 1600x900)
    frontend/public/crossword/scenes/map.svg      (travel map, viewBox 1000x1250)
    frontend/src/features/games/crossword/lib/map-cities.json  (marker positions in percent)

All art is original and Ghibli-inspired (warm light, layered gradients, soft clouds). No text, no
scripts, no filters: layered shapes and gradients only, so it renders identically on mobile Safari.
"""
import json
import math
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
FRONTEND = os.path.normpath(os.path.join(HERE, ".."))
SCENE_DIR = os.path.join(FRONTEND, "public", "crossword", "scenes")
JSON_PATH = os.path.join(FRONTEND, "src", "features", "games", "crossword", "lib", "map-cities.json")
W, H = 1600, 900
TAU = math.pi * 2


# ----------------------------------------------------------------------------------------------
# number / colour helpers
# ----------------------------------------------------------------------------------------------
def n(v):
    s = "%.1f" % v
    if s.endswith(".0"):
        s = s[:-2]
    return "0" if s == "-0" else s


def n2(v):
    s = ("%.2f" % v).rstrip("0").rstrip(".")
    return s or "0"


def hx(c):
    c = c.lstrip("#")
    return [int(c[i:i + 2], 16) for i in (0, 2, 4)]


def rgb(t):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(round(v)))) for v in t)


def mix(a, b, t):
    a, b = hx(a), hx(b)
    return rgb([a[i] + (b[i] - a[i]) * t for i in range(3)])


def dark(c, k):
    return mix(c, "#1b2236", k)


def light(c, k):
    return mix(c, "#fff6e0", k)


# ----------------------------------------------------------------------------------------------
# SVG document + primitives
# ----------------------------------------------------------------------------------------------
class Svg:
    def __init__(self, w=W, h=H):
        self.w, self.h = w, h
        self.defs = []
        self.body = []
        self.k = 0

    def uid(self, p="a"):
        self.k += 1
        return "%s%d" % (p, self.k)

    @staticmethod
    def _stops(stops):
        out = []
        for s in stops:
            o, c = s[0], s[1]
            op = s[2] if len(s) > 2 else 1
            out.append('<stop offset="%s" stop-color="%s"%s/>' % (n2(o), c, "" if op >= 1 else ' stop-opacity="%s"' % n2(op)))
        return "".join(out)

    def lin(self, stops, x1, y1, x2, y2):
        i = self.uid("l")
        self.defs.append(
            '<linearGradient id="%s" gradientUnits="userSpaceOnUse" x1="%s" y1="%s" x2="%s" y2="%s">%s</linearGradient>'
            % (i, n(x1), n(y1), n(x2), n(y2), self._stops(stops)))
        return "url(#%s)" % i

    def vlin(self, stops, y1, y2):
        return self.lin(stops, 0, y1, 0, y2)

    def rad(self, stops, cx, cy, r, fx=None, fy=None):
        i = self.uid("r")
        self.defs.append(
            '<radialGradient id="%s" gradientUnits="userSpaceOnUse" cx="%s" cy="%s" r="%s">%s</radialGradient>'
            % (i, n(cx), n(cy), n(r), self._stops(stops)))
        return "url(#%s)" % i

    def clip(self, d):
        i = self.uid("c")
        self.defs.append('<clipPath id="%s"><path d="%s"/></clipPath>' % (i, d))
        return "url(#%s)" % i

    def add(self, *parts):
        for p in parts:
            if isinstance(p, (list, tuple)):
                self.add(*p)
            elif p:
                self.body.append(p)

    def render(self):
        return (
            '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            'viewBox="0 0 %d %d" width="%d" height="%d" preserveAspectRatio="xMidYMid slice">\n'
            "<defs>%s</defs>\n%s\n</svg>\n" % (self.w, self.h, self.w, self.h, "".join(self.defs), "\n".join(self.body)))


def _o(o):
    return "" if o is None or o >= 1 else ' opacity="%s"' % n2(o)


def P(d, fill, o=1, extra=""):
    return '<path d="%s" fill="%s"%s%s/>' % (d, fill, _o(o), extra)


def S_(d, stroke, w, o=1, extra=""):
    return '<path d="%s" fill="none" stroke="%s" stroke-width="%s"%s%s/>' % (d, stroke, n(w), _o(o), extra)


def poly(pts, fill, o=1, extra=""):
    d = "M" + "L".join("%s %s" % (n(x), n(y)) for x, y in pts) + "Z"
    return P(d, fill, o, extra)


def R(x, y, w, h, fill, o=1, rx=0):
    return '<rect x="%s" y="%s" width="%s" height="%s" fill="%s"%s%s/>' % (
        n(x), n(y), n(w), n(h), fill, _o(o), (' rx="%s"' % n(rx)) if rx else "")


def E(x, y, rx, ry, fill, o=1):
    return '<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="%s"%s/>' % (n(x), n(y), n(rx), n(ry), fill, _o(o))


def C(x, y, r, fill, o=1):
    return '<circle cx="%s" cy="%s" r="%s" fill="%s"%s/>' % (n(x), n(y), n(r), fill, _o(o))


def circles(items, fill, o=1):
    d = "".join("M%s %sa%s %s 0 1 0 %s 0a%s %s 0 1 0 %s 0" % (n(x - r), n(y), n(r), n(r), n(2 * r), n(r), n(r), n(-2 * r))
                for x, y, r in items)
    return P(d, fill, o)


def G(content, extra=""):
    if isinstance(content, (list, tuple)):
        content = "".join(content)
    return "<g%s>%s</g>" % ((" " + extra) if extra else "", content)


def smooth(pts):
    d = "M%s %s" % (n(pts[0][0]), n(pts[0][1]))
    for i in range(1, len(pts) - 1):
        mx, my = (pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2
        d += "Q%s %s %s %s" % (n(pts[i][0]), n(pts[i][1]), n(mx), n(my))
    d += "L%s %s" % (n(pts[-1][0]), n(pts[-1][1]))
    return d


def ridge_pts(rng, ybase, comps, x0=-20, x1=W + 20, step=40):
    comps = [(a, wl, rng.uniform(0, TAU)) for a, wl in comps]
    pts, x = [], x0
    while x <= x1 + step:
        pts.append((x, ybase + sum(a * math.sin(TAU * x / wl + ph) for a, wl, ph in comps)))
        x += step
    return pts


def ridge(rng, ybase, comps, fill, o=1, x0=-20, x1=W + 20, step=40, bottom=H + 20):
    pts = ridge_pts(rng, ybase, comps, x0, x1, step)
    return P(smooth(pts) + "L%s %sL%s %sZ" % (n(pts[-1][0]), bottom, n(pts[0][0]), bottom), fill, o)


def ridge_y(pts, x):
    for i in range(len(pts) - 1):
        if pts[i][0] <= x <= pts[i + 1][0]:
            t = (x - pts[i][0]) / (pts[i + 1][0] - pts[i][0])
            return pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t
    return pts[-1][1]


# ----------------------------------------------------------------------------------------------
# sky, light, clouds
# ----------------------------------------------------------------------------------------------
def sky(S, stops, y_end=640):
    S.add(R(0, 0, W, H, S.vlin(stops, 0, y_end)))


def glow(S, cx, cy, r, col, o=0.6):
    S.add(C(cx, cy, r, S.rad([(0, col, o), (0.35, col, o * 0.45), (1, col, 0)], cx, cy, r), 1))


def sun(S, cx, cy, r, core="#fffbe6", halo="#ffe9a8", o=0.9):
    glow(S, cx, cy, r * 5, halo, 0.45)
    glow(S, cx, cy, r * 2.2, halo, 0.6)
    S.add(C(cx, cy, r, core, o))


def rays(S, cx, cy, ang0, ang1, count, length, col, o, rng):
    out = []
    for i in range(count):
        a = math.radians(rng.uniform(ang0, ang1))
        wdt = math.radians(rng.uniform(1.5, 4.5))
        pts = [(cx, cy), (cx + length * math.cos(a - wdt), cy + length * math.sin(a - wdt)),
               (cx + length * math.cos(a + wdt), cy + length * math.sin(a + wdt))]
        out.append(poly(pts, col, o * rng.uniform(0.5, 1)))
    S.add(G(out))


def cloud(S, rng, cx, cy, s, top="#ffffff", shade="#d6e0f0", hi="#ffffff", bounce=None, o=1.0):
    """Big soft painted cumulus: flat base, shaded underside, bright upper-left rim."""
    k = rng.randint(5, 7)
    width = 300 * s
    pu = []
    for i in range(k):
        t = i / (k - 1)
        r = (34 + 46 * math.sin(math.pi * t) ** 0.7 + rng.uniform(-7, 7)) * s
        x = cx - width / 2 + t * width + rng.uniform(-10, 10) * s
        pu.append((x, cy - r * 0.62 + rng.uniform(-6, 6) * s, r))
    # two extra top puffs
    for _ in range(2):
        b = pu[rng.randint(1, k - 2)]
        pu.append((b[0] + rng.uniform(-30, 30) * s, b[1] - b[2] * 0.55, b[2] * 0.72))
    clipd = "M%s %sH%sV%sQ%s %s %s %sZ" % (n(cx - width), n(cy - 400 * s), n(cx + width), n(cy),
                                           n(cx), n(cy + 20 * s), n(cx - width), n(cy))
    cid = S.clip(clipd)
    top_y = min(y - r for x, y, r in pu)
    body = S.vlin([(0, hi), (0.45, top), (1, mix(top, shade, 0.7))], top_y, cy)
    layers = [circles(pu, shade),
              circles([(x - r * 0.09, y - r * 0.2, r * 0.9) for x, y, r in pu], body)]
    if bounce:
        layers.append(E(cx, cy + 4 * s, width * 0.5, 16 * s, bounce, 0.55))
    S.add(G(layers, 'clip-path="%s"%s' % (cid, _o(o))))


def streaks(S, rng, y0, y1, count, col, o, x0=-100, x1=W + 100, wmin=200, wmax=520):
    out = []
    for _ in range(count):
        w = rng.uniform(wmin, wmax)
        out.append(E(rng.uniform(x0, x1), rng.uniform(y0, y1), w / 2, rng.uniform(5, 13), col, o * rng.uniform(0.5, 1)))
    S.add(G(out))


def birds(S, rng, items, col="#3b4358", o=0.8):
    d = ""
    for x, y, s in items:
        d += "M%s %sq%s %s %s %sq%s %s %s %s" % (n(x - 9 * s), n(y), n(4.5 * s), n(-7 * s), n(9 * s), n(1 * s),
                                                   n(4.5 * s), n(-8 * s), n(9 * s), n(-1 * s))
    S.add(S_(d, col, 1.8, o, ' stroke-linecap="round" stroke-linejoin="round"'))


# ----------------------------------------------------------------------------------------------
# trees, bushes, ground texture
# ----------------------------------------------------------------------------------------------
GREENS = {
    "spring": ("#2f6f45", "#4f9a57", "#86c466", "#c4e68a"),
    "deep": ("#1f5a3e", "#3b8450", "#6aae64", "#a8d57a"),
    "olive": ("#3d6a3a", "#648f47", "#98b95a", "#d4dd8a"),
    "teal": ("#235a4c", "#3b7e68", "#68a98a", "#a4d3a8"),
    "autumn": ("#7c4a22", "#b4742a", "#dc9d3c", "#f2cd6a"),
    "mixed": ("#476b30", "#7e9a3a", "#b6b648", "#e1d57e"),
}


def fade_pal(pal, haze, t):
    return tuple(mix(c, haze, t) for c in pal)


def tree_round(rng, x, y, h, pal, trunk="#5a4331", shadow=True, shade_col="#1f3b2a"):
    r = h * 0.27
    cy = y - h * 0.58
    out = []
    if shadow:
        out.append(E(x + r * 0.45, y, r * 1.1, r * 0.18, shade_col, 0.25))
    tw = h * 0.035
    out.append(P("M%s %sL%s %sQ%s %s %s %sL%s %sQ%s %s %s %sZ" % (
        n(x - tw * 1.5), n(y), n(x - tw * 0.8), n(y - h * 0.3), n(x - tw), n(cy), n(x - tw * 0.2), n(cy),
        n(x + tw * 0.8), n(y - h * 0.3), n(x + tw), n(cy), n(x + tw * 1.5), n(y)), trunk))
    out.append(P("M%s %sL%s %sL%s %sZ" % (n(x + tw * 0.2), n(y), n(x + tw * 0.5), n(y - h * 0.3), n(x + tw * 1.5), n(y)), dark(trunk, 0.35), 0.8))
    j = lambda: rng.uniform(0.92, 1.08)
    blobs = [(x, cy, r * j()), (x - r * 0.78 * j(), cy + r * 0.3, r * 0.7), (x + r * 0.8 * j(), cy + r * 0.28, r * 0.72),
             (x - r * 0.36, cy - r * 0.62, r * 0.66), (x + r * 0.42, cy - r * 0.55, r * 0.62),
             (x - r * 0.25, cy + r * 0.55, r * 0.6), (x + r * 0.38, cy + r * 0.5, r * 0.56)]
    out.append(circles(blobs, pal[0]))
    out.append(circles([(bx - r * 0.1, by - r * 0.16, br * 0.78) for bx, by, br in blobs[:5]], pal[1]))
    out.append(circles([(bx - r * 0.26, by - r * 0.34, br * 0.46) for bx, by, br in blobs[:5]], pal[2]))
    out.append(circles([(bx - r * 0.36 + rng.uniform(-3, 3), by - r * 0.46, br * 0.16) for bx, by, br in blobs[:5]], pal[3], 0.9))
    return G(out)


def tree_far(x, y, h, col, col2=None):
    r = h * 0.3
    out = [circles([(x, y - h * 0.62, r), (x - r * 0.7, y - h * 0.46, r * 0.7), (x + r * 0.7, y - h * 0.46, r * 0.72),
                    (x, y - h * 0.9, r * 0.6)], col),
           R(x - h * 0.02, y - h * 0.4, h * 0.04, h * 0.4, col)]
    if col2:
        out.append(circles([(x - r * 0.25, y - h * 0.75, r * 0.5)], col2, 0.8))
    return "".join(out)


def conifer(x, y, h, pal, tiers=4):
    w = h * 0.34
    out = [R(x - h * 0.025, y - h * 0.12, h * 0.05, h * 0.12, "#4d3a2c")]
    dk, md = [], []
    for i in range(tiers):
        top = y - h + i * h * 0.2
        bot = top + h * (0.36 if i else 0.3)
        hw = w * (0.4 + 0.22 * i)
        dk.append(poly([(x, top), (x + hw, bot), (x + hw * 0.4, bot - h * 0.03), (x - hw * 0.4, bot - h * 0.03), (x - hw, bot)], pal[0]))
        md.append(poly([(x, top), (x - hw, bot), (x - hw * 0.4, bot - h * 0.03), (x, bot - h * 0.03)], pal[1]))
    # draw tiers from the top, each next one in front
    for a, b in zip(dk, md):
        out.append(a)
        out.append(b)
    return G(out)


def poplar(x, y, h, pal):
    w = h * 0.12
    return G([R(x - 1.5, y - h * 0.1, 3, h * 0.1, "#4d3a2c"),
              P("M%s %sQ%s %s %s %sQ%s %s %s %sZ" % (n(x - w), n(y - h * 0.08), n(x - w * 1.3), n(y - h * 0.6), n(x), n(y - h),
                                                       n(x + w * 1.3), n(y - h * 0.6), n(x + w), n(y - h * 0.08)), pal[0]),
              P("M%s %sQ%s %s %s %sQ%s %s %s %sZ" % (n(x - w * 0.8), n(y - h * 0.1), n(x - w * 1.2), n(y - h * 0.6), n(x - 1), n(y - h * 0.97),
                                                       n(x - w * 0.3), n(y - h * 0.55), n(x - w * 0.1), n(y - h * 0.12)), pal[1]),
              circles([(x - w * 0.5, y - h * 0.6, w * 0.22), (x - w * 0.3, y - h * 0.8, w * 0.2)], pal[2], 0.8)])


def bush(rng, x, y, w, pal):
    h = w * 0.5
    items = [(x, y - h * 0.5, h * 0.62), (x - w * 0.28, y - h * 0.3, h * 0.48), (x + w * 0.3, y - h * 0.32, h * 0.5)]
    return G([circles(items, pal[0]),
              circles([(a - h * 0.08, b - h * 0.12, c * 0.78) for a, b, c in items], pal[1]),
              circles([(a - h * 0.2, b - h * 0.26, c * 0.4) for a, b, c in items], pal[2], 0.9)])


def tree_line(rng, x0, x1, y, hmin, hmax, pal, step=(30, 60), kinds=("r",), haze=None, ht=0.0, shadow=True):
    out, x = [], x0
    while x < x1:
        h = rng.uniform(hmin, hmax)
        p = fade_pal(pal, haze, ht) if haze else pal
        k = rng.choice(kinds)
        yy = y + rng.uniform(-6, 6)
        if k == "r":
            out.append(tree_round(rng, x, yy, h, p, shadow=shadow))
        elif k == "c":
            out.append(conifer(x, yy, h, p))
        elif k == "p":
            out.append(poplar(x, yy, h, p))
        x += rng.uniform(*step)
    return "".join(out)


def far_trees(rng, x0, x1, y, hmin, hmax, col, col2=None, step=(14, 26)):
    out, x = [], x0
    while x < x1:
        out.append(tree_far(x, y + rng.uniform(-3, 3), rng.uniform(hmin, hmax), col, col2))
        x += rng.uniform(*step)
    return "".join(out)


def grass_tufts(rng, x0, x1, y0, y1, count, col, o=0.7):
    d = ""
    for _ in range(count):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        s = 3 + (y - y0) / max(1, (y1 - y0)) * 6
        d += "M%s %sl%s %sM%s %sl%s %sM%s %sl%s %s" % (n(x), n(y), n(-s * 0.5), n(-s), n(x), n(y), n(0), n(-s * 1.15), n(x), n(y), n(s * 0.5), n(-s))
    return S_(d, col, 1.4, o, ' stroke-linecap="round"')


def flowers(rng, x0, x1, y0, y1, count, cols):
    out = {c: [] for c in cols}
    for _ in range(count):
        y = rng.uniform(y0, y1)
        r = 1.2 + (y - y0) / max(1, (y1 - y0)) * 2.4
        out[rng.choice(cols)].append((rng.uniform(x0, x1), y, r))
    return "".join(circles(v, c, 0.9) for c, v in out.items() if v)


# ----------------------------------------------------------------------------------------------
# architecture helpers
# ----------------------------------------------------------------------------------------------
def window_grid(x, y, cols, rows, w, h, dx, dy, fill, o=1, arch=False):
    d = ""
    for r in range(rows):
        for c in range(cols):
            xx, yy = x + c * dx, y + r * dy
            if arch:
                d += "M%s %sv%sq0 %s %s %sq%s 0 %s %sv%sZ" % (n(xx), n(yy + h), n(-(h - w / 2)), n(-w / 2), n(w / 2), n(-w / 2), n(w / 2), n(w / 2), n(w / 2), n(h - w / 2))
            else:
                d += "M%s %sh%sv%sh%sZ" % (n(xx), n(yy), n(w), n(h), n(-w))
    return P(d, fill, o)


def tiles(S, clip_d, x0, y0, x1, y1, step, col, o=0.35, sw=1.1, dash="9 3"):
    """Roof / brick texture: staggered dashed lines clipped to the shape."""
    cid = S.clip(clip_d)
    a, b = "", ""
    y, i = y0, 0
    while y <= y1:
        row = "M%s %sH%s" % (n(x0), n(y), n(x1))
        if i % 2:
            b += row
        else:
            a += row
        y += step
        i += 1
    d1, d2 = dash.split()
    off = (float(d1) + float(d2)) / 2
    return G([S_(a, col, sw, o, ' stroke-dasharray="%s"' % dash),
              S_(b, col, sw, o, ' stroke-dasharray="%s" stroke-dashoffset="%s"' % (dash, n(off)))], 'clip-path="%s"' % cid)


def lit_windows(rng, x, y, cols, rows, w, h, dx, dy, col, p=0.5):
    d = ""
    for r in range(rows):
        for c in range(cols):
            if rng.random() < p:
                d += "M%s %sh%sv%sh%sZ" % (n(x + c * dx), n(y + r * dy), n(w), n(h), n(-w))
    return P(d, col)


def cobbles(rng, S, x0, x1, y0, y1, vx, vy, col, o=0.25, rows=14):
    """Perspective paving: horizontal bands that get taller towards the viewer + converging joints."""
    out = []
    ys = []
    for i in range(rows + 1):
        t = (i / rows) ** 1.7
        ys.append(y0 + (y1 - y0) * t)
    d = "".join("M%s %sH%s" % (n(x0), n(y), n(x1)) for y in ys[1:])
    out.append(S_(d, col, 1.2, o))
    dd = ""
    for i in range(0, 26):
        xx = x0 + (x1 - x0) * i / 25
        dd += "M%s %sL%s %s" % (n(vx + (xx - vx) * 0.0), n(vy), n(xx), n(y1))
    cid = S.clip("M%s %sH%sV%sH%sZ" % (n(x0), n(y0), n(x1), n(y1), n(x0)))
    out = [G(out + [S_(dd, col, 1, o * 0.7)], 'clip-path="%s"' % cid)]
    return "".join(out)


# ----------------------------------------------------------------------------------------------
# water
# ----------------------------------------------------------------------------------------------
def water(S, rng, y0, y1, top, bot, ripple, o=0.5, count=70, x0=0, x1=W):
    S.add(R(x0, y0, x1 - x0, y1 - y0, S.vlin([(0, top), (1, bot)], y0, y1)))
    d = ""
    for _ in range(count):
        t = rng.random() ** 1.4
        y = y0 + (y1 - y0) * t
        w = 14 + 90 * t + rng.uniform(0, 40)
        x = rng.uniform(x0, x1)
        d += "M%s %sh%s" % (n(x), n(y), n(w))
    S.add(S_(d, ripple, 2.2, o, ' stroke-linecap="round"'))


def reflect(S, ref_id, y_water, y_end, tint, o=0.38, bands=26, rng=None, x0=0, x1=W, fade_col=None):
    """Mirror the group #ref_id around y_water, clipped to the water, with ripple bands over it."""
    cid = S.clip("M%s %sH%sV%sH%sZ" % (n(x0), n(y_water), n(x1), n(y_end), n(x0)))
    out = ['<use xlink:href="#%s" transform="translate(0 %s) scale(1 -1)"/>' % (ref_id, n(2 * y_water))]
    S.add(G(out, 'clip-path="%s"%s' % (cid, _o(o))))
    # fade + ripples on top of the mirrored image
    S.add(R(x0, y_water, x1 - x0, y_end - y_water, S.vlin([(0, tint, 0.0), (1, tint, 0.85)], y_water, y_end)))
    if rng:
        d = ""
        for i in range(bands):
            t = (i + rng.random() * 0.6) / bands
            y = y_water + (y_end - y_water) * t ** 1.2
            d += "M%s %sh%s" % (n(rng.uniform(x0, x1 - 100)), n(y), n(rng.uniform(60, 240)))
        S.add(S_(d, tint, 3.2 + 0, 0.55, ' stroke-linecap="round"'))


def vignette(S, col="#2b2438", o=0.28):
    S.add(R(0, 0, W, H, S.rad([(0.55, col, 0), (1, col, o)], W / 2, H / 2, 1000)))


def calm_veil(S, col="#fff8ea", o=0.22):
    """Soft wash over the left 60% so a crossword grid and text stay readable on top."""
    S.add(R(0, 0, W, H, S.lin([(0, col, o), (0.5, col, o * 0.85), (0.72, col, 0)], 0, 0, W * 0.85, 0)))


def save_scene(slug, S):
    os.makedirs(SCENE_DIR, exist_ok=True)
    data = S.render()
    with open(os.path.join(SCENE_DIR, slug + ".svg"), "w", encoding="utf-8", newline="\n") as f:
        f.write(data)
    return len(data.encode("utf-8"))


SCENES = {}


def scene(slug, seed):
    def deco(fn):
        SCENES[slug] = (fn, seed)
        return fn
    return deco


# ----------------------------------------------------------------------------------------------
# BERLIN - bright noon, Brandenburg Gate
# ----------------------------------------------------------------------------------------------
def skyline_blocks(rng, x0, x1, base, hmin, hmax, col, wmin=22, wmax=60, o=1):
    out, x = [], x0
    while x < x1:
        w, h = rng.uniform(wmin, wmax), rng.uniform(hmin, hmax)
        out.append("M%s %sh%sv%sh%sZ" % (n(x), n(base), n(w), n(-h), n(-w)))
        x += w + rng.uniform(0, 8)
    return P("".join(out), col, o)


def brandenburg(S, rng, cx, base):
    st, mid, shd, deep = "#f1deb0", "#dcc590", "#b99d6f", "#8a7050"
    out = []
    # side houses (Torhaeuser)
    for sgn, tone in ((-1, "#ecd8aa"), (1, "#d9c28f")):
        x0 = cx + sgn * 190 + (-104 if sgn < 0 else 0)
        out += [R(x0 + (0 if sgn < 0 else 4), base - 92, 100, 92, tone),
                poly([(x0 + (0 if sgn < 0 else 4) - 4, base - 92), (x0 + (0 if sgn < 0 else 4) + 104, base - 92),
                      (x0 + (0 if sgn < 0 else 4) + 50, base - 122)], mix(tone, "#a87a52", 0.35)),
                window_grid(x0 + 14 + (0 if sgn < 0 else 4), base - 76, 3, 2, 14, 22, 28, 38, "#6e5b45", 0.75),
                R(x0 + (0 if sgn < 0 else 4), base - 6, 100, 6, shd, 0.5)]
    # steps and back wall
    out += [R(cx - 190, base - 12, 380, 12, "#d9c394"), R(cx - 182, base - 22, 364, 10, "#ead7a8"),
            R(cx - 170, base - 150, 340, 128, shd)]
    cols = [cx + (i - 2.5) * 62 for i in range(6)]
    for i in range(5):
        gx = (cols[i] + cols[i + 1]) / 2
        out.append(R(gx - 17, base - 140, 34, 118, "#5a4733"))
        out.append(R(gx - 17, base - 140, 34, 118, S.vlin([(0, "#2b2118", 0.45), (1, "#7d6648", 0)], base - 140, base - 22)))
    for x in cols:
        out.append(R(x + 11, base - 150, 9, 128, "#2f2519", 0.28))
        out.append(R(x - 11, base - 150, 22, 128, st))
        out.append(R(x + 2, base - 150, 9, 128, "#c9ad7b"))
        out.append(R(x - 9, base - 150, 2.5, 128, "#fff4d2", 0.8))
        out.append(S_("M%s %sV%sM%s %sV%s" % (n(x - 3), n(base - 148), n(base - 24), n(x + 4), n(base - 148), n(base - 24)), "#b79a69", 0.8, 0.5))
        out.append(R(x - 15, base - 156, 30, 7, "#f3e2b8"))
        out.append(R(x - 14, base - 26, 28, 5, "#d6bd88"))
    # entablature
    out += [R(cx - 178, base - 182, 356, 30, "#ead6a6"), R(cx - 178, base - 162, 356, 10, "#c4a977", 0.55),
            R(cx - 178, base - 198, 356, 16, "#dcc592")]
    d = "".join("M%s %sh4v12h-4Z" % (n(cx - 172 + k * 14), n(base - 196)) for k in range(25))
    out += [P(d, "#b59a6d"), R(cx - 187, base - 208, 374, 10, "#f4e3ba"), R(cx - 187, base - 198, 374, 3, deep, 0.4)]
    # attic
    out += [R(cx - 166, base - 258, 332, 50, "#e6d0a0"), R(cx - 170, base - 266, 340, 8, "#f2e0b4")]
    for k in range(5):
        px = cx - 150 + k * 62
        out.append(R(px, base - 250, 56, 34, "#d5bc88"))
        out.append(R(px + 4, base - 246, 48, 26, "#e9d6a8"))
        out.append(R(px + 14, base - 240, 28, 14, "#cdb27c", 0.8))
    out += [R(cx - 166, base - 258, 6, 50, "#fff0c8", 0.5), R(cx - 70, base - 280, 140, 14, "#dcc592"),
            R(cx - 70, base - 280, 140, 4, "#f4e3ba")]
    # quadriga (verdigris silhouette)
    vc, vl = "#47786a", "#8dbfa8"
    qb = base - 280
    qs = len(out)
    out.append(P("M%s %sL%s %sQ%s %s %s %sL%s %sZ" % (n(cx - 30), n(qb), n(cx - 25), n(qb - 28), n(cx), n(qb - 38),
                                                       n(cx + 25), n(qb - 28), n(cx + 30), n(qb)), vc))
    for dx, lean in ((-60, -7), (-21, -2), (21, 2), (60, 7)):
        hx_ = cx + dx
        hs = "M-10 0Q-12 -14 -8 -26Q-8 -34 -4 -40Q-6 -46 -2 -52L6 -50Q10 -46 7 -41Q8 -34 8 -26Q12 -14 10 0Z"
        out.append('<g transform="translate(%s %s) rotate(%s)">%s%s%s</g>' % (
            n(hx_), n(qb), n(lean), P(hs, vc), S_("M-9 -2Q-11 -14 -7 -26Q-7 -34 -4 -40", vl, 1.6, 0.8, ' stroke-linecap="round"'),
            P("M-9 0q-6 -8 -12 -6l1 4q6 -1 9 8Z", vc)))
    out += [P("M%s %sL%s %sL%s %sL%s %sZ" % (n(cx - 9), n(qb - 24), n(cx - 5), n(qb - 66), n(cx + 5), n(qb - 66), n(cx + 9), n(qb - 24)), vc),
            P("M%s %sQ%s %s %s %sQ%s %s %s %sZ" % (n(cx - 4), n(qb - 58), n(cx - 30), n(qb - 66), n(cx - 32), n(qb - 88),
                                                     n(cx - 14), n(qb - 78), n(cx - 4), n(qb - 68)), vc),
            P("M%s %sQ%s %s %s %sQ%s %s %s %sZ" % (n(cx + 4), n(qb - 58), n(cx + 30), n(qb - 66), n(cx + 32), n(qb - 88),
                                                     n(cx + 14), n(qb - 78), n(cx + 4), n(qb - 68)), vc),
            C(cx, qb - 72, 4.5, vc), S_("M%s %sV%s" % (n(cx), n(qb - 60), n(qb - 106)), vc, 1.8),
            C(cx, qb - 114, 9, "none", 1).replace('fill="none"', 'fill="none" stroke="%s" stroke-width="2.2"' % vc),
            P("M%s %sQ%s %s %s %sQ%s %s %s %sZ" % (n(cx - 8), n(qb - 126), n(cx), n(qb - 134), n(cx + 8), n(qb - 126),
                                                     n(cx), n(qb - 129), n(cx - 8), n(qb - 126)), vc)]
    out[qs:] = [G(out[qs:], 'transform="translate(%s %s) scale(1.35) translate(%s %s)"' % (n(cx), n(qb), n(-cx), n(-qb)))]
    return G(out, 'id="lm"')


@scene("berlin", 101)
def scene_berlin(S, rng):
    sky(S, [(0, "#3a93e2"), (0.4, "#74bff2"), (0.8, "#c3e6f7"), (1, "#f2f8ec")], 640)
    sun(S, 330, 120, 30, halo="#fff2c0", o=0.85)
    rays(S, 330, 120, 20, 75, 7, 900, "#fff6d0", 0.07, rng)
    streaks(S, rng, 380, 560, 5, "#ffffff", 0.35)
    cloud(S, rng, 470, 250, 1.55, "#ffffff", "#c9dcf2")
    cloud(S, rng, 1130, 145, 1.1, "#ffffff", "#c6d9f0")
    cloud(S, rng, 1530, 215, 0.8, "#fffefa", "#cbdcf0")
    cloud(S, rng, 140, 455, 0.8, "#ffffff", "#cfe0f2", o=0.9)
    cloud(S, rng, 830, 470, 0.7, "#ffffff", "#d3e3f3", o=0.85)
    birds(S, rng, [(1050, 215, 1.1), (1090, 198, 0.9), (1130, 222, 0.8), (700, 340, 0.7)])
    # distant city + TV tower
    S.add(skyline_blocks(rng, -20, W + 20, 612, 16, 54, "#b6cde0", 24, 62))
    tx, tb = 1425, 612
    S.add(poly([(tx - 5, tb), (tx - 2, tb - 330), (tx + 2, tb - 330), (tx + 5, tb)], "#a9c0d6"))
    S.add(C(tx, tb - 296, 17, "#a3bbd2"), C(tx, tb - 296, 17, "#ffffff", 0.18), R(tx - 1, tb - 380, 2, 50, "#a3bbd2"))
    S.add(R(tx - 10, tb - 296, 20, 5, "#8fa9c2", 0.5))
    # trees: far ridge, mid ridge
    S.add(ridge(rng, 604, [(10, 700), (6, 230)], "#a2cca9", bottom=700))
    S.add(far_trees(rng, -20, W + 20, 624, 40, 64, "#86b98f", "#9fcea4"))
    S.add(ridge(rng, 630, [(5, 500), (3, 160)], "#6faa78", bottom=700))
    # lawn + pavement
    S.add(R(0, 628, W, 272, S.vlin([(0, "#8cc673"), (0.5, "#6fb061"), (1, "#4e9150")], 628, 900)))
    S.add(poly([(900, 650), (1460, 650), (1740, 900), (560, 900)], S.vlin([(0, "#efe0b6"), (1, "#d9c595")], 650, 900)))
    S.add(cobbles(rng, S, 560, 1740, 652, 900, 1180, 600, "#b79d6a", 0.28))
    # trees left and right of the gate
    pal = GREENS["spring"]
    S.add(tree_line(rng, 150, 800, 664, 150, 230, fade_pal(pal, "#cfe6d0", 0.35), (60, 120), ("r", "r", "p"), shadow=False))
    S.add(tree_line(rng, 760, 900, 668, 220, 270, fade_pal(pal, "#cfe6d0", 0.12), (50, 70)))
    S.add(tree_line(rng, 1500, 1620, 668, 300, 360, pal, (50, 70), ("r", "r", "p")))
    # the gate (with soft ground shadow)
    S.add(E(1180, 662, 270, 14, "#6b5a3a", 0.25))
    S.add(G(brandenburg(S, rng, 1180, 650), 'transform="translate(1180 650) scale(1.12) translate(-1180 -650)"'))
    S.add(tree_round(rng, 790, 700, 300, pal))
    S.add(tree_round(rng, 1545, 705, 400, fade_pal(pal, "#1f4a30", 0.12)))
    # foreground
    S.add(grass_tufts(rng, 0, 900, 700, 900, 120, "#3f7f44", 0.5))
    S.add(flowers(rng, 0, 880, 720, 900, 90, ["#fff3b0", "#ffd6e0", "#ffffff"]))
    S.add(bush(rng, 1500, 890, 260, ("#2d6a40", "#478a4f", "#79b562")))
    S.add(bush(rng, 1330, 905, 180, ("#2f6e42", "#4d9052", "#86be68")))
    calm_veil(S, "#f4fbff", 0.2)
    vignette(S, "#1f3a2c", 0.2)


# ----------------------------------------------------------------------------------------------
# shared architecture / landscape pieces for the scenes below
# ----------------------------------------------------------------------------------------------
def pointed_windows(x, y, cols, rows, w, h, dx, dy, fill, o=1):
    d = ""
    for r in range(rows):
        for c in range(cols):
            xx, yy = x + c * dx, y + r * dy
            d += "M%s %sV%sL%s %sL%s %sV%sZ" % (n(xx), n(yy + h), n(yy + w * 0.7), n(xx + w / 2), n(yy), n(xx + w), n(yy + w * 0.7), n(yy + h))
    return P(d, fill, o)


def house(S, rng, x, base, w, h, wall, roof, trim, rh=None, haze=None, ht=0.0, lit=None, flowers_=True, tb=None, simple=False):
    """Gabled townhouse (front view) with tiled roof, shutters and flower boxes (tb = half-timber colour)."""
    if haze:
        wall, roof, trim = mix(wall, haze, ht), mix(roof, haze, ht), mix(trim, haze, ht)
        tb = mix(tb, haze, ht) if tb else None
    rh = rh or w * 0.62
    out = [R(x, base - h, w, h, wall), R(x + w * 0.64, base - h, w * 0.36, h, dark(wall, 0.14), 0.55),
           R(x, base - 4, w, 4, dark(wall, 0.25), 0.5)]
    roof_d = "M%s %sL%s %sL%s %sZ" % (n(x - 7), n(base - h + 3), n(x + w / 2), n(base - h - rh), n(x + w + 7), n(base - h + 3))
    out.append(P(roof_d, roof))
    out.append(tiles(S, roof_d, x - 7, base - h - rh, x + w + 7, base - h + 3, 6, dark(roof, 0.4), 0.45, 1.3, "7 2"))
    out.append(P("M%s %sL%s %sL%s %sL%s %sZ" % (n(x + w / 2), n(base - h - rh), n(x + w + 7), n(base - h + 3), n(x + w + 1), n(base - h + 3), n(x + w / 2 + 2), n(base - h - rh + 6)), dark(roof, 0.3), 0.55))
    out.append(R(x - 7, base - h + 1, w + 14, 4, dark(trim, 0.15)))
    cols = max(2, int(w / 36))
    rows = max(1, int((h - 8) / 38))
    if tb:
        d = "".join("M%s %sh%s" % (n(x), n(base - h + 9 + r * 38), n(w)) for r in range(rows + 1))
        d += "".join("M%s %sV%s" % (n(x + w / cols * c), n(base - h), n(base)) for c in range(cols + 1))
        out.append(S_(d, tb, 2.2, 0.85))
    ww, wh = 11, 19
    gap = w / cols
    pts = [(x + gap * (c + 0.5) - ww / 2, base - h + 14 + r * 38) for r in range(rows) for c in range(cols)]
    if simple:
        out.append(P("".join("M%s %sh%sv%sh%sZ" % (n(px), n(py), n(ww), n(wh), n(-ww)) for px, py in pts), "#56495a", 0.8))
        pts = []
    for px, py in pts:
        out.append(R(px - 5, py, 4, wh, trim))
        out.append(R(px + ww + 1, py, 4, wh, trim))
        out.append(R(px, py, ww, wh, "#ffd88a" if (lit and rng.random() < lit) else "#56495a", 0.92))
        out.append(R(px + ww / 2 - 0.5, py, 1, wh, trim, 0.6))
        if flowers_ and rng.random() < 0.5:
            out.append(R(px - 2, py + wh, ww + 4, 4, "#8a5b3c"))
            out.append(circles([(px + 1 + k * 4, py + wh - 1, 2) for k in range(3)], rng.choice(["#e86a5a", "#ff9fb0", "#f4d35e"])))
    out.append(R(x + w * 0.5 - 6, base - 22, 12, 22, dark(trim, 0.2)))
    if rng.random() < 0.7:
        out.append(R(x + w * 0.7, base - h - rh * 0.72, 8, rh * 0.5, dark(wall, 0.1)))
    return G(out)


def onion(cx, base, w, h, col, hi):
    d = "M%s %sC%s %s %s %s %s %s" % (n(cx - w / 2), n(base), n(cx - w * 0.78), n(base - h * 0.22), n(cx - w * 0.3), n(base - h * 0.55), n(cx), n(base - h))
    d += "C%s %s %s %s %s %s" % (n(cx + w * 0.3), n(base - h * 0.55), n(cx + w * 0.78), n(base - h * 0.22), n(cx + w / 2), n(base))
    left = "M%s %sC%s %s %s %s %s %sL%s %sZ" % (n(cx - w / 2), n(base), n(cx - w * 0.78), n(base - h * 0.22), n(cx - w * 0.3), n(base - h * 0.55), n(cx), n(base - h), n(cx - w * 0.02), n(base))
    return G([P(d + "Z", col), P(left, hi, 0.65), R(cx - w * 0.5, base - 2, w, 5, dark(col, 0.25)),
              S_("M%s %sV%s" % (n(cx), n(base - h), n(base - h - 14)), "#e8c35a", 1.6), R(cx - 4, base - h - 10, 8, 2, "#e8c35a")])


def mountain(rng, x, top, hw, base, col, shade, snow, snow_shade, sd=0.38):
    ts = [0, 0.12, 0.24, sd, 0.5, 0.65, 0.82, 1.0]
    lj = [rng.uniform(-0.1, 0.1) for _ in ts]
    rj = [rng.uniform(-0.1, 0.1) for _ in ts]
    L = [(x - hw * (t ** 0.9) * (1 + lj[i]), top + (base - top) * t) for i, t in enumerate(ts)]
    Rr = [(x + hw * (t ** 0.9) * (1 + rj[i]), top + (base - top) * t) for i, t in enumerate(ts)]
    mid = [(x + hw * 0.05 * rng.uniform(-1, 1) + hw * t * 0.12, top + (base - top) * t) for t in ts]
    out = [poly(L + Rr[::-1], col), poly(mid + Rr[::-1], shade, 0.75)]
    k = ts.index(sd)
    teeth = []
    xl, xr = L[k][0], Rr[k][0]
    cnt = 6
    for i in range(cnt + 1):
        xx = xl + (xr - xl) * i / cnt
        yy = L[k][1] + (base - top) * (0.07 if i % 2 else -0.02) * rng.uniform(0.7, 1.3)
        teeth.append((xx, yy))
    out.append(poly(L[:k + 1] + teeth + Rr[:k][::-1], snow))
    out.append(poly(mid[:k + 1] + teeth[3:] + Rr[:k][::-1], snow_shade, 0.65))
    return "".join(out)


# ----------------------------------------------------------------------------------------------
# MUENCHEN - golden morning, Neues Rathaus + Frauenkirche + Alps
# ----------------------------------------------------------------------------------------------
def neues_rathaus(S, rng, x0, x1, base):
    st, stl, sh = "#dccfb6", "#efe3cb", "#b3a287"
    slate, copper, copl = "#667b86", "#6aa08e", "#9fd0bd"
    cx = (x0 + x1) / 2 + 20
    out = []
    # roof behind facade
    roof = "M%s %sL%s %sL%s %sL%s %sZ" % (n(x0 + 8), n(base - 190), n(x0 + 30), n(base - 232), n(x1 - 30), n(base - 232), n(x1 - 8), n(base - 190))
    out.append(P(roof, slate))
    out.append(tiles(S, roof, x0, base - 232, x1, base - 190, 5, "#3f5560", 0.5, 1.2, "8 2"))
    # facade
    out += [R(x0, base - 190, x1 - x0, 190, st), R(x0, base - 190, (x1 - x0) * 0.4, 190, stl, 0.35),
            R(x1 - (x1 - x0) * 0.3, base - 190, (x1 - x0) * 0.3, 190, sh, 0.5)]
    for yy in (base - 150, base - 100, base - 52):
        out.append(R(x0, yy, x1 - x0, 3, sh, 0.7))
    cols = int((x1 - x0 - 30) / 34)
    out.append(pointed_windows(x0 + 18, base - 178, cols, 1, 12, 24, 34, 0, "#4c586c", 0.85))
    out.append(pointed_windows(x0 + 18, base - 140, cols, 1, 12, 28, 34, 0, "#4c586c", 0.85))
    out.append(pointed_windows(x0 + 18, base - 92, cols, 1, 14, 34, 34, 0, "#46516a", 0.9))
    for k in range(cols):
        out.append(R(x0 + 14 + k * 34 - 1, base - 188, 3, 186, sh, 0.35))
    # arcade
    d = "".join("M%s %sV%sL%s %sL%s %sV%sZ" % (n(x0 + 12 + k * 57), n(base), n(base - 30), n(x0 + 12 + k * 57 + 21), n(base - 50), n(x0 + 12 + k * 57 + 42), n(base - 30), n(base)) for k in range(int((x1 - x0 - 20) / 57)))
    out.append(P(d, "#3b3447", 0.85))
    # gables on the roofline
    for k in range(int((x1 - x0 - 60) / 46) + 1):
        gx = x0 + 34 + k * 46
        out.append(poly([(gx, base - 190), (gx + 20, base - 238 + (k % 2) * 6), (gx + 40, base - 190)], st))
        out.append(poly([(gx + 20, base - 238 + (k % 2) * 6), (gx + 40, base - 190), (gx + 28, base - 190)], sh, 0.5))
        out.append(R(gx + 18, base - 252 + (k % 2) * 6, 4, 16, stl))
    # end towers
    for tx in (x0 - 4, x1 - 32):
        out += [R(tx, base - 270, 36, 270, st), R(tx + 22, base - 270, 14, 270, sh, 0.5),
                pointed_windows(tx + 11, base - 250, 1, 3, 12, 28, 0, 44, "#46516a", 0.85),
                poly([(tx - 4, base - 270), (tx + 18, base - 335), (tx + 40, base - 270)], copper),
                poly([(tx + 18, base - 335), (tx - 4, base - 270), (tx + 10, base - 270)], copl, 0.5)]
    # main tower
    tw = 62
    tl, tr = cx - tw / 2, cx + tw / 2
    out += [R(tl, base - 360, tw, 270, st), R(tl, base - 360, tw * 0.35, 270, stl, 0.4), R(tr - tw * 0.38, base - 360, tw * 0.38, 270, sh, 0.55),
            pointed_windows(tl + 12, base - 340, 2, 1, 12, 36, 26, 0, "#46516a", 0.9),
            pointed_windows(tl + 22, base - 280, 1, 1, 18, 56, 0, 0, "#3a4258", 0.9),
            R(tl - 5, base - 366, tw + 10, 7, "#c9b99c"), R(tl - 5, base - 366, tw + 10, 2, stl)]
    for dx in (-tw / 2 - 2, tw / 2 + 2):
        out += [R(cx + dx - 6, base - 410, 12, 46, st), R(cx + dx, base - 410, 6, 46, sh, 0.5),
                poly([(cx + dx - 8, base - 410), (cx + dx, base - 446), (cx + dx + 8, base - 410)], copper)]
    out += [R(tl, base - 430, tw, 66, st), R(tr - tw * 0.38, base - 430, tw * 0.38, 66, sh, 0.55),
            pointed_windows(tl + 10, base - 420, 2, 1, 14, 40, 28, 0, "#46516a", 0.9),
            R(tl - 4, base - 436, tw + 8, 6, "#c9b99c")]
    out += [poly([(tl + 2, base - 436), (cx, base - 580), (tr - 2, base - 436)], copper),
            poly([(cx, base - 580), (tl + 2, base - 436), (cx - 10, base - 436)], copl, 0.55),
            R(cx - 12, base - 500, 24, 5, dark(copper, 0.2), 0.7),
            R(cx - 1, base - 596, 2, 18, "#e8c35a"), C(cx, base - 598, 3, "#e8c35a")]
    # tower clock (golden)
    out.append(C(cx, base - 395, 10, "#f4e3b0"))
    out.append(S_("M%s %sV%sM%s %sH%s" % (n(cx), n(base - 395), n(base - 402), n(cx), n(base - 395), n(cx + 5)), "#5a4a38", 1.4))
    return G(out)


def frauenkirche(S, rng, cx, base, haze, ht=0.18):
    br, brl, cop = mix("#bd7e60", haze, ht), mix("#d79a78", haze, ht), mix("#79ad9b", haze, ht)
    out = []
    nave = "M%s %sL%s %sL%s %sL%s %sZ" % (n(cx - 50), n(base - 150), n(cx - 36), n(base - 190), n(cx + 80), n(base - 190), n(cx + 94), n(base - 150))
    out += [R(cx - 52, base - 150, 150, 150, br), P(nave, mix("#9a6a5c", haze, ht))]
    out.append(tiles(S, nave, cx - 52, base - 190, cx + 98, base - 150, 5, mix("#6a4a44", haze, ht), 0.4, 1.2, "7 2"))
    for tx in (cx - 34, cx + 36):
        out += [R(tx - 24, base - 320, 48, 320, br), R(tx + 8, base - 320, 16, 320, dark(br, 0.15), 0.5), R(tx - 24, base - 320, 8, 320, brl, 0.5)]
        out.append(pointed_windows(tx - 8, base - 290, 1, 1, 16, 44, 0, 0, mix("#5a4452", haze, ht), 0.85))
        out.append(pointed_windows(tx - 8, base - 220, 1, 1, 16, 44, 0, 0, mix("#5a4452", haze, ht), 0.85))
        out.append(R(tx - 27, base - 330, 54, 9, mix("#a86e56", haze, ht)))
        out.append(onion(tx, base - 330, 50, 76, cop, mix("#b6e2d0", haze, ht)))
    return G(out)


@scene("muenchen", 202)
def scene_muenchen(S, rng):
    haze = "#f6dcc0"
    sky(S, [(0, "#79a9d6"), (0.4, "#b9cfe2"), (0.75, "#f7dcb8"), (1, "#ffe9c4")], 620)
    sun(S, 380, 470, 38, core="#fffbe8", halo="#ffd790", o=0.95)
    rays(S, 380, 470, -80, -10, 8, 1100, "#fff0c0", 0.09, rng)
    cloud(S, rng, 540, 190, 1.5, "#fff5e6", "#e5bfb0", "#ffffff", bounce="#ffc9a0")
    cloud(S, rng, 1240, 130, 1.15, "#fff6e8", "#e2c0b8", "#ffffff", bounce="#ffc9a0")
    cloud(S, rng, 120, 340, 1.0, "#fff1de", "#e8c4b6", "#fffaf0", bounce="#ffc4a0", o=0.92)
    cloud(S, rng, 1500, 330, 0.9, "#fff1de", "#e8c4b6", bounce="#ffc4a0")
    streaks(S, rng, 300, 480, 6, "#ffe2c0", 0.4)
    birds(S, rng, [(1000, 220, 1.0), (1040, 240, 0.8), (700, 300, 0.8)], "#5b4a55")
    # Alps: far + near range
    far, snowc = "#aebdd9", "#fff4e8"
    for x, top, hw in [(60, 360, 230), (330, 330, 260), (640, 400, 220), (930, 340, 250), (1230, 380, 240), (1520, 330, 250)]:
        S.add(mountain(rng, x, top, hw, 600, far, "#8c9dc4", snowc, "#d9d4e6"))
    S.add(R(0, 470, W, 160, S.vlin([(0, haze, 0), (1, haze, 0.75)], 470, 600)))
    for x, top, hw in [(180, 450, 220), (520, 470, 200), (860, 430, 230), (1180, 480, 220), (1480, 440, 230)]:
        S.add(mountain(rng, x, top, hw, 620, "#8fa6b8", "#6f89a0", "#fdf0e0", "#cdd0df", sd=0.3))
    S.add(R(0, 520, W, 120, S.vlin([(0, haze, 0), (1, haze, 0.55)], 520, 620)))
    S.add(ridge(rng, 600, [(14, 600), (7, 200)], "#a6b98a", bottom=700))
    S.add(far_trees(rng, -20, W + 20, 624, 30, 50, "#92ad7e", "#aec78e"))
    S.add(ridge(rng, 635, [(6, 400), (3, 140)], "#8aa670", bottom=700))
    # distant town: pale houses + church steeples
    xs = 560
    while xs < 1620:
        w = rng.uniform(36, 56)
        S.add(house(S, rng, xs, 664, w, rng.uniform(34, 56), rng.choice(["#f2dcc0", "#f0cfb4", "#e9dcc8", "#f4e6cc"]),
                    rng.choice(["#b8624a", "#c06e52", "#a85a48"]), "#8a6a58", haze=haze, ht=0.35, flowers_=False))
        xs += w + rng.uniform(2, 10)
    # Frauenkirche behind, Rathaus in front
    S.add(frauenkirche(S, rng, 990, 672, haze))
    S.add(R(0, 660, W, 240, S.vlin([(0, "#efd9b4"), (1, "#d9bf94")], 660, 900)))
    S.add(E(1270, 694, 300, 14, "#6a5568", 0.28))
    S.add(neues_rathaus(S, rng, 1090, 1450, 690))
    # near Bavarian houses at the right edge and left-mid (hazed)
    S.add(house(S, rng, 1470, 760, 150, 130, "#f4dcb4", "#b5543e", "#4f7f78", rh=90, lit=0.0))
    S.add(house(S, rng, 700, 700, 84, 70, "#f2c9b0", "#a8503e", "#3f6f76", haze=haze, ht=0.28))
    S.add(house(S, rng, 790, 700, 76, 80, "#f0e2c0", "#b25c46", "#6a8a6a", haze=haze, ht=0.28))
    S.add(house(S, rng, 872, 700, 88, 64, "#d9e4d4", "#a85a48", "#a8573e", haze=haze, ht=0.28))
    # square: long morning shadows + cobbles + Mariensaeule
    S.add(poly([(1090, 692), (1450, 692), (1600, 900), (1260, 900)], "#8c6f93", 0.16))
    S.add(cobbles(rng, S, 0, W, 694, 900, 1100, 640, "#a9895c", 0.3, rows=16))
    S.add(E(1010, 790, 40, 8, "#6a5568", 0.3))
    S.add(R(1004, 700, 12, 88, "#e6d8ba"), R(1004, 700, 5, 88, "#fff3d6", 0.7), R(996, 784, 28, 8, "#d3c2a0"), R(998, 692, 24, 10, "#cdbb98"))
    S.add(C(1010, 684, 7, "#e8b94a"), poly([(1004, 690), (1016, 690), (1010, 666)], "#e8b94a"), C(1007, 682, 2.4, "#fff2b0", 0.8))
    S.add(E(1010, 792, 30, 6, "#d9c5a0"))
    # lindens
    pal = GREENS["mixed"]
    S.add(tree_round(rng, 1560, 800, 330, fade_pal(pal, "#2a5030", 0.1)))
    S.add(tree_round(rng, 660, 720, 150, fade_pal(pal, haze, 0.3), shadow=False))
    S.add(bush(rng, 1380, 900, 230, ("#4a6a34", "#789a48", "#b2c866")))
    S.add(R(0, 694, W, 206, S.vlin([(0, "#fff0cc", 0.25), (1, "#8a6a5a", 0.2)], 694, 900)))
    calm_veil(S, "#fff2dc", 0.22)
    vignette(S, "#5a3a30", 0.22)


# ----------------------------------------------------------------------------------------------
# HAMBURG - misty lilac dusk, Speicherstadt canal
# ----------------------------------------------------------------------------------------------
def speicher(S, rng, x, base, w, floors, brick, trim, roof, kind, lit=0.3):
    fh = 34
    top = base - floors * fh
    cx = x + w / 2
    out = [R(x, top, w, floors * fh, brick),
           tiles(S, "M%s %sh%sv%sh%sZ" % (n(x), n(top), n(w), n(floors * fh), n(-w)), x, top, x + w, base, 5, dark(brick, 0.35), 0.28, 1.2, "10 3"),
           R(x + w * 0.7, top, w * 0.3, floors * fh, dark(brick, 0.25), 0.4), R(x, top, w * 0.12, floors * fh, light(brick, 0.2), 0.3)]
    for f in range(1, floors):
        out.append(R(x, top + f * fh - 1, w, 3, trim, 0.55))
    cols = max(2, int(w / 27))
    gap = w / cols
    ww = 11
    d1, d2 = "", ""
    for f in range(floors):
        for c in range(cols):
            wx, wy = x + gap * (c + 0.5) - ww / 2, top + f * fh + 8
            if f == floors - 1 and cols % 2 == 1 and c == cols // 2:
                continue
            d = "M%s %sv-14q0 -6 %s -6q%s 0 %s 6v14Z" % (n(wx), n(wy + 20), n(ww / 2), n(ww / 2), n(ww / 2))
            if rng.random() < lit:
                d2 += d
            else:
                d1 += d
    out += [P(d1, "#4a3a4c", 0.85), P(d2, "#ffcf7a", 0.95), R(x, base - 8, w, 8, "#4a4258", 0.8)]
    # centre hoist doors
    if cols % 2 == 1:
        dx = cx - 6
        out.append(R(dx, top + 6, 12, floors * fh - 14, "#6a4a3a", 0.9))
        out.append(R(dx, top + 6, 12, 2, trim))
    if kind == "gable":
        sw, sh = w / 8, 15
        pts = [(x, top)]
        for i in range(4):
            pts += [(x + i * sw, top - (i + 1) * sh), (x + (i + 1) * sw, top - (i + 1) * sh)]
        pts += [(2 * x + w - px, py) for px, py in pts[::-1]]
        out.append(poly(pts, brick))
        out.append(S_("M" + "L".join("%s %s" % (n(a), n(b)) for a, b in pts), trim, 2.4))
        out.append(R(cx - 5, top - 3 * sh, 10, 16, "#4a3a4c", 0.8))
        out.append(circles([(x + (i + 1) * sw, top - (i + 1) * sh - 3, 2.6) for i in range(3)] + [(x + w - (i + 1) * sw, top - (i + 1) * sh - 3, 2.6) for i in range(3)], trim))
        out.append(S_("M%s %sV%sh14" % (n(cx), n(top - 4 * sh), n(top - 4 * sh - 16)), "#3c3448", 2))
    else:
        rd = "M%s %sL%s %sL%s %sL%s %sZ" % (n(x - 5), n(top + 2), n(x + w * 0.1), n(top - 54), n(x + w * 0.9), n(top - 54), n(x + w + 5), n(top + 2))
        out.append(P(rd, roof))
        out.append(tiles(S, rd, x - 5, top - 54, x + w + 5, top + 2, 6, dark(roof, 0.4), 0.5, 1.3, "8 2"))
        out.append(R(x - 5, top - 1, w + 10, 4, dark(roof, 0.3)))
        for k in range(2 if w > 80 else 1):
            dxk = x + w * (0.3 if k == 0 else 0.7) - 11 if w > 80 else cx - 11
            out += [R(dxk, top - 34, 22, 26, dark(brick, 0.1)), poly([(dxk - 3, top - 34), (dxk + 11, top - 50), (dxk + 25, top - 34)], roof),
                    R(dxk + 6, top - 28, 10, 15, "#4a3a4c", 0.85)]
    return G(out)


def michel(S, cx, base, haze, ht):
    st, cop, copl = mix("#d5c8bc", haze, ht), mix("#86b3a6", haze, ht), mix("#b4dccb", haze, ht)
    out = [R(cx - 28, base - 190, 56, 190, st), R(cx + 8, base - 190, 20, 190, dark(st, 0.12), 0.5),
           R(cx - 34, base - 196, 68, 8, mix("#bcae9e", haze, ht)),
           R(cx - 18, base - 170, 14, 40, mix("#6c6478", haze, ht), 0.8), R(cx + 4, base - 170, 14, 40, mix("#6c6478", haze, ht), 0.8),
           C(cx, base - 108, 12, mix("#f1e2bc", haze, ht)),
           R(cx - 24, base - 230, 48, 34, st), R(cx + 6, base - 230, 18, 34, dark(st, 0.12), 0.5),
           R(cx - 14, base - 224, 10, 22, mix("#6c6478", haze, ht), 0.8), R(cx + 4, base - 224, 10, 22, mix("#6c6478", haze, ht), 0.8),
           R(cx - 30, base - 238, 60, 8, mix("#bcae9e", haze, ht))]
    out += [onion(cx, base - 238, 52, 56, cop, copl),
            R(cx - 7, base - 296, 14, 16, st), onion(cx, base - 296, 22, 50, cop, copl)]
    return G(out)


def ship_masts(S, rng, x, waterline, col, rig):
    out = [poly([(x - 90, waterline - 22), (x + 100, waterline - 22), (x + 82, waterline), (x - 70, waterline)], col),
           R(x - 90, waterline - 24, 190, 4, "#d9cbb4", 0.85), R(x - 100, waterline - 30, 30, 8, col)]
    for mx, mh in ((x - 50, 250), (x + 5, 285), (x + 62, 235)):
        top = waterline - mh
        out.append(R(mx - 2, top, 4, mh - 22, col))
        for k, wd in enumerate((70, 56, 40)):
            yy = top + 36 + k * 62
            out.append(R(mx - wd / 2, yy, wd, 3.5, col))
            out.append(poly([(mx - wd / 2 + 4, yy + 3), (mx + wd / 2 - 4, yy + 3), (mx + wd / 2 - 8, yy + 14), (mx - wd / 2 + 8, yy + 14)], "#e9dfd2", 0.85))
        out.append(S_("M%s %sL%s %sM%s %sL%s %sM%s %sL%s %s" % (n(mx), n(top + 4), n(mx - 60), n(waterline - 24), n(mx), n(top + 4), n(mx + 60), n(waterline - 24),
                                                                   n(mx), n(top + 60), n(mx + 70), n(waterline - 24)), rig, 1.1, 0.8))
    out.append(S_("M%s %sL%s %sL%s %s" % (n(x - 50), n(waterline - 240), n(x + 5), n(waterline - 280), n(x + 62), n(waterline - 230)), rig, 1.1, 0.7))
    return G(out)


@scene("hamburg", 303)
def scene_hamburg(S, rng):
    haze = "#d6cde0"
    sky(S, [(0, "#8ea4c6"), (0.45, "#c3c8de"), (0.8, "#f1d9dc"), (1, "#fbe6dc")], 560)
    sun(S, 520, 400, 40, core="#fff4ec", halo="#ffd2c8", o=0.8)
    cloud(S, rng, 420, 170, 1.4, "#f6eef2", "#bcc1da", "#ffffff", bounce="#f6c6c6", o=0.95)
    cloud(S, rng, 1180, 110, 1.2, "#efe9f1", "#b5bbd6", "#ffffff", bounce="#f2c4c8", o=0.92)
    cloud(S, rng, 1500, 290, 0.9, "#f4ebf0", "#bcc1da", bounce="#f6c6c6", o=0.9)
    cloud(S, rng, 120, 330, 1.0, "#f3eaf0", "#bcc1da", bounce="#f6c6c6", o=0.85)
    streaks(S, rng, 280, 470, 7, "#f6dfe4", 0.45)
    birds(S, rng, [(800, 200, 1.0), (850, 215, 0.8), (1330, 410, 0.8)], "#5b5870")
    # far skyline, bridge, Michel (all hazy)
    S.add(skyline_blocks(rng, -20, 900, 575, 14, 40, "#c2bcd6", 24, 60, 0.9))
    S.add(skyline_blocks(rng, 360, W + 20, 580, 10, 34, "#cbc3da", 24, 60, 0.9))
    S.add(G(michel(S, 770, 590, "#e8d6e0", 0.5), 'transform="translate(770 590) scale(1.25) translate(-770 -590)"'))
    S.add(R(0, 440, W, 150, S.vlin([(0, "#f1d9e0", 0), (1, "#f1d9e0", 0.7)], 440, 590)))
    # water
    water(S, rng, 600, 900, "#c9c3dc", "#5d6d93", "#e9dcea", 0.35, 60)
    # far bank group (reflected)
    lm = []
    bridge_body = "#a98a96"
    lm.append(R(430, 566, 460, 36, bridge_body, 0.9))
    lm.append(R(430, 560, 460, 7, "#8a6f80", 0.85))
    for k in range(4):
        ax = 430 + k * 115 + 16
        lm.append(P("M%s 602V590Q%s 570 %s 590V602Z" % (n(ax), n(ax + 41), n(ax + 82)), "#d3cbe0"))
    lm.append(R(430, 576, 460, 3, "#c4a8b2", 0.5))
    lm.append(ship_masts(S, rng, 900, 603, "#4a4560", "#59546e"))
    x = 985
    specs = [(95, 5, "#a24c3a", "gable"), (80, 4, "#b65c44", "hip"), (110, 6, "#9b4638", "gable"), (90, 5, "#bd6a50", "hip"),
             (100, 4, "#a8503c", "gable"), (80, 5, "#b05844", "hip")]
    wh = []
    for w, fl, brick, kind in specs:
        if x > W + 10:
            break
        wh.append(speicher(S, rng, x, 600, w, fl, brick, "#e8dccb", "#6fa393", kind))
        x += w + 3
    lm.append(G(wh, 'transform="translate(985 600) scale(1.18) translate(-985 -600)"'))
    S.add(G(lm, 'id="lm"'))
    reflect(S, "lm", 600, 900, "#6c7aa0", 0.5, 34, rng)
    # re-draw the far bank on top of the reflection layers
    S.add('<use xlink:href="#lm"/>')
    S.add(R(0, 560, W, 60, S.vlin([(0, "#f1d9e0", 0), (0.55, "#efd6e0", 0.38), (1, "#efd6e0", 0)], 560, 620)))
    # quay in the foreground
    S.add(R(0, 806, W, 94, S.vlin([(0, "#6e6a8c"), (1, "#3e3a58")], 806, 900)))
    S.add(R(0, 800, W, 10, "#8d88a8"))
    S.add(cobbles(rng, S, 0, W, 812, 900, 800, 760, "#58547a", 0.5, rows=5))
    S.add(poly([(0, 806), (W, 806), (W, 800), (0, 800)], "#a6a2c0"))
    for bx in (260, 880, 1330):
        S.add(R(bx, 770, 18, 34, "#2f2b44"), E(bx + 9, 770, 9, 4, "#4a4666"))
    S.add(S_("M269 778Q420 812 880 778", "#2f2b44", 3, 0.8))
    # lamp, warm glow
    lx = 1500
    glow(S, lx, 600, 150, "#ffcf8a", 0.55)
    S.add(R(lx - 3, 610, 6, 196, "#2b2740"), R(lx - 9, 800, 18, 8, "#2b2740"), R(lx - 14, 584, 28, 24, "#2b2740"),
          R(lx - 10, 588, 20, 17, "#ffe3a0"), poly([(lx - 18, 584), (lx, 566), (lx + 18, 584)], "#2b2740"))
    calm_veil(S, "#f6e9f0", 0.18)
    vignette(S, "#3a3458", 0.25)


# ----------------------------------------------------------------------------------------------
# KOELN - bright afternoon, cathedral across the Rhine
# ----------------------------------------------------------------------------------------------
def spire_lattice(S, tx, ytop, ybase, hw, col, o=0.4):
    clip = "M%s %sL%s %sL%s %sZ" % (n(tx - hw), n(ybase), n(tx), n(ytop), n(tx + hw), n(ybase))
    d = ""
    step = 10
    k = -hw * 2
    while k < hw * 2:
        d += "M%s %sl%s %s" % (n(tx + k), n(ybase), n(hw * 1.2), n(-(ybase - ytop)))
        d += "M%s %sl%s %s" % (n(tx + k + hw * 1.2), n(ybase), n(-hw * 1.2), n(-(ybase - ytop)))
        k += step
    return G(S_(d, col, 1, o), 'clip-path="%s"' % S.clip(clip))


def koeln_tower(S, tx, base, st, stl, sh, win):
    out = [R(tx - 56, 420, 112, base - 420, st), R(tx - 56, 420, 20, base - 420, stl, 0.45), R(tx + 22, 420, 34, base - 420, sh, 0.55),
           R(tx - 61, 440, 9, base - 440, sh, 0.45), R(tx + 52, 440, 9, base - 440, sh, 0.6)]
    for yy in (470, 530):
        out.append(R(tx - 56, yy, 112, 4, sh, 0.5))
    out.append(pointed_windows(tx - 32, 484, 2, 1, 20, 44, 44, 0, win, 0.85))
    out.append(pointed_windows(tx - 32, 542, 2, 1, 22, 76, 44, 0, win, 0.85))
    out.append(R(tx - 56, 415, 112, 8, mix(sh, st, 0.4)))
    out += [R(tx - 46, 290, 92, 130, st), R(tx - 46, 290, 16, 130, stl, 0.45), R(tx + 20, 290, 26, 130, sh, 0.55),
            pointed_windows(tx - 30, 306, 2, 1, 24, 96, 36, 0, win, 0.9), R(tx - 46, 284, 92, 8, mix(sh, st, 0.4))]
    out += [R(tx - 33, 222, 66, 68, st), R(tx + 12, 222, 21, 68, sh, 0.55)]
    out.append(P("".join("M%s 232h5v50h-5Z" % n(tx - 26 + k * 12) for k in range(5)), win, 0.85))
    out += [poly([(tx - 36, 224), (tx, 62), (tx + 36, 224)], st), poly([(tx, 62), (tx - 36, 224), (tx - 4, 224)], stl, 0.5),
            poly([(tx, 62), (tx + 36, 224), (tx + 2, 224)], sh, 0.5), spire_lattice(S, tx, 62, 224, 34, dark(sh, 0.3), 0.45)]
    d = ""
    for k in range(9):
        t = 0.12 + k * 0.1
        yy = 62 + 162 * t
        hw = 36 * t
        d += "M%s %sl-5 3l5 -9Z" % (n(tx - hw), n(yy)) + "M%s %sl5 3l-5 -9Z" % (n(tx + hw), n(yy))
    out += [P(d, st), S_("M%s 62V40M%s 48h10" % (n(tx), n(tx - 5)), dark(sh, 0.2), 2)]
    for dx, y0, h in ((-52, 290, 70), (52, 290, 70), (-58, 420, 80), (58, 420, 80)):
        out += [R(tx + dx - 5, y0 - h, 10, h, st), R(tx + dx + 1, y0 - h, 4, h, sh, 0.55), poly([(tx + dx - 7, y0 - h), (tx + dx, y0 - h - 34), (tx + dx + 7, y0 - h)], st),
                poly([(tx + dx, y0 - h - 34), (tx + dx + 7, y0 - h), (tx + dx + 1, y0 - h)], sh, 0.5)]
    return G(out)


def koeln_cathedral(S, rng, cx, base, haze, ht):
    st, stl, sh, win = (mix(c, haze, ht) for c in ("#968c7c", "#bdb29b", "#5f574f", "#3b3a44"))
    slate = mix("#566570", haze, ht)
    out = []
    # nave, choir and flying buttresses
    out.append(R(cx - 600, base - 190, 560, 190, st))
    out.append(R(cx - 600, base - 190, 560, 38, sh, 0.18))
    out.append(tiles(S, "M%s %sh560v190h-560Z" % (n(cx - 600), n(base - 190)), cx - 600, base - 190, cx - 40, base, 9, sh, 0.22, 1, "14 5"))
    roof = "M%s %sL%s %sL%s %sL%s %sZ" % (n(cx - 610), n(base - 190), n(cx - 590), n(base - 262), n(cx - 40), n(base - 262), n(cx - 20), n(base - 190))
    out.append(P(roof, slate))
    out.append(tiles(S, roof, cx - 610, base - 262, cx - 20, base - 190, 5, dark(slate, 0.4), 0.5, 1.2, "10 3"))
    out.append(R(cx - 592, base - 264, 556, 4, mix("#7d8e98", haze, ht)))
    d = "".join("M%s %sh6v-58h-6Z" % (n(cx - 560 + k * 46), n(base - 190)) for k in range(12))
    out.append(P(d, sh, 0.7))
    out.append(pointed_windows(cx - 565, base - 175, 12, 1, 18, 110, 46, 0, win, 0.55))
    for k in range(12):
        x0 = cx - 557 + k * 46
        out.append(S_("M%s %sQ%s %s %s %s" % (n(x0), n(base - 210), n(x0 + 12), n(base - 236), n(x0 + 23), n(base - 226)), sh, 3, 0.8))
        out.append(poly([(x0 - 6, base - 250), (x0, base - 292 + (k % 2) * 6), (x0 + 6, base - 250)], st))
        out.append(R(x0 - 5, base - 250, 10, 40, st))
    out.append(R(cx - 372, base - 300, 6, 40, st))
    out.append(poly([(cx - 380, base - 262), (cx - 369, base - 370), (cx - 358, base - 262)], st))
    out.append(G(R(cx - 620, base - 270, 600, 270, S.lin([(0, haze, 0.55), (0.65, haze, 0.0)], cx - 600, 0, cx - 150, 0)),
                 'clip-path="%s"' % S.clip(roof + "M%s %sh560v190h-560Z" % (n(cx - 600), n(base - 190)))))
    # facade body between the towers + portal gable
    out.append(R(cx - 70, 440, 140, base - 440, st))
    out.append(poly([(cx - 52, 470), (cx, 392), (cx + 52, 470)], stl))
    out.append(poly([(cx, 392), (cx + 52, 470), (cx + 3, 470)], sh, 0.4))
    out.append(C(cx, 500, 20, win, 0.8))
    out.append(S_("M%s 500h40M%s 480v40" % (n(cx - 20), n(cx)), stl, 1.6, 0.6))
    out.append(P("M%s %sV%sL%s %sL%s %sV%sZ" % (n(cx - 22), n(base), n(base - 80), n(cx), n(base - 118), n(cx + 22), n(base - 80), n(base)), win, 0.9))
    out.append(P("M%s %sV%sL%s %sL%s %sV%sZ" % (n(cx - 52), n(base), n(base - 56), n(cx - 40), n(base - 78), n(cx - 28), n(base - 56), n(base)), win, 0.8))
    out.append(P("M%s %sV%sL%s %sL%s %sV%sZ" % (n(cx + 28), n(base), n(base - 56), n(cx + 40), n(base - 78), n(cx + 52), n(base - 56), n(base)), win, 0.8))
    for tx in (cx - 85, cx + 85):
        out.append(koeln_tower(S, tx, base, st, stl, sh, win))
    return G(out)


def hohenzollern(S, x0, x1, deck, col, o=1):
    out = [R(x0, deck, x1 - x0, 7, col), R(x0, deck + 7, x1 - x0, 3, dark(col, 0.3), 0.6)]
    d, arch = "", ""
    span = 230
    a = x0 + 20
    while a < x1:
        b = a + span
        arch += "M%s %sQ%s %s %s %s" % (n(a), n(deck), n((a + b) / 2), n(deck - 150), n(b), n(deck))
        for k in range(1, 17):
            t = k / 17
            px = a + (b - a) * t
            py = (1 - t) ** 2 * deck + 2 * t * (1 - t) * (deck - 150) + t * t * deck
            d += "M%s %sV%s" % (n(px), n(py), n(deck))
        a = b
    out += [S_(arch, col, 5), S_(d, col, 1.4, 0.8)]
    out.append(R(x0 - 18, deck - 70, 38, 90, mix(col, "#a08470", 0.5)))
    out.append(poly([(x0 - 20, deck - 70), (x0 - 1, deck - 100), (x0 + 22, deck - 70)], col))
    return G(out, _o(o).strip())


@scene("koeln", 404)
def scene_koeln(S, rng):
    haze = "#cfe3e4"
    sky(S, [(0, "#2c7db4"), (0.4, "#62aed0"), (0.78, "#bde0e0"), (1, "#f4e8c8")], 640)
    sun(S, 300, 130, 30, core="#fffdf0", halo="#fff0b8", o=0.9)
    rays(S, 300, 130, 15, 80, 8, 1000, "#fff6cc", 0.08, rng)
    cloud(S, rng, 520, 215, 1.7, "#ffffff", "#aebfd8", "#ffffff", bounce="#ffe6b8")
    cloud(S, rng, 1060, 80, 1.25, "#ffffff", "#a8bbd6", bounce="#ffe6b8")
    cloud(S, rng, 1480, 190, 1.1, "#fffaf0", "#adbed8", bounce="#ffe6b8")
    cloud(S, rng, 110, 410, 1.0, "#ffffff", "#b4c6dc", o=0.92)
    cloud(S, rng, 820, 440, 0.85, "#fffaf0", "#b8c9de", o=0.9)
    streaks(S, rng, 330, 520, 5, "#ffffff", 0.3)
    birds(S, rng, [(760, 300, 1.0), (800, 280, 0.8), (835, 305, 0.8)], "#40506a")
    S.add(R(0, 520, W, 120, S.vlin([(0, haze, 0), (1, haze, 0.55)], 520, 640)))
    # far bank group (mirrored in the Rhine)
    lm = []
    lm.append(R(0, 616, W, 24, "#8a9aa0", 0.8))
    lm.append(skyline_blocks(rng, -20, 600, 626, 20, 50, mix("#b7a99a", haze, 0.4), 26, 60))
    xs = 0
    while xs < 1090:
        w = rng.uniform(40, 62)
        lm.append(house(S, rng, xs, 640, w, rng.uniform(40, 72), rng.choice(["#f2dcc0", "#e8c9a8", "#dfe3d0", "#f4d3c0", "#e9d8c4"]),
                        rng.choice(["#a8573f", "#9a5340", "#6f6a72"]), "#7a6a60", haze=haze, ht=0.3, flowers_=False, lit=0.25))
        xs += w + rng.uniform(0, 5)
    lm.append(R(560, 500, 44, 140, mix("#a8998a", haze, 0.38)))
    lm.append(poly([(555, 500), (582, 450), (609, 500)], mix("#6a7078", haze, 0.38)))
    for dx in (556, 596):
        lm.append(R(dx, 486, 8, 20, mix("#a8998a", haze, 0.38)))
        lm.append(poly([(dx - 2, 486), (dx + 4, 464), (dx + 10, 486)], mix("#6a7078", haze, 0.38)))
    lm.append(koeln_cathedral(S, rng, 1195, 640, haze, 0.12))
    xs = 1370
    while xs < 1620:
        w = rng.uniform(40, 62)
        lm.append(house(S, rng, xs, 640, w, rng.uniform(40, 80), rng.choice(["#f2dcc0", "#e8c9a8", "#f4d3c0", "#e9d8c4"]),
                        rng.choice(["#a8573f", "#9a5340"]), "#7a6a60", haze=haze, ht=0.2, flowers_=False, lit=0.2))
        xs += w + 2
    S.add(R(0, 640, W, 260, S.vlin([(0, "#9cc4c4"), (1, "#25607c")], 640, 900)))
    S.add(G(lm, 'id="lm"'))
    S.add(R(0, 630, W, 30, S.vlin([(0, haze, 0), (1, haze, 0.35)], 630, 660)))
    reflect(S, "lm", 640, 900, "#3b7f93", 0.45, 40, rng)
    ripple = "".join("M%s %sh%s" % (n(rng.uniform(0, W)), n(650 + (rng.random() ** 1.3) * 240), n(rng.uniform(30, 120))) for _ in range(90))
    S.add(S_(ripple, "#e8f4ea", 2.4, 0.4, ' stroke-linecap="round"'))
    S.add(hohenzollern(S, 1330, 1760, 650, "#46535e", 0.92))
    # little riverboat with wake
    bx, by = 760, 770
    S.add(E(bx - 20, by + 8, 150, 6, "#e8f4ea", 0.35), E(bx - 120, by + 12, 220, 8, "#e8f4ea", 0.2))
    S.add(poly([(bx - 80, by - 14), (bx + 80, by - 14), (bx + 62, by + 8), (bx - 62, by + 8)], "#f5efe3"),
          R(bx - 80, by - 14, 160, 5, "#c2453a"), R(bx - 50, by - 38, 90, 24, "#f9f5ea"), R(bx - 40, by - 32, 70, 11, "#4b6a86", 0.9),
          R(bx - 56, by - 42, 102, 5, "#d4cdbd"), R(bx + 30, by - 58, 8, 18, "#c2453a"), S_("M%s %sV%s" % (n(bx - 66), n(by - 14), n(by - 50)), "#4a4a56", 1.6),
          poly([(bx - 66, by - 50), (bx - 66, by - 40), (bx - 52, by - 45)], "#e8b94a"))
    S.add(poly([(bx - 70, by + 9), (bx + 68, by + 9), (bx + 60, by + 40), (bx - 60, by + 40)], "#f5efe3", 0.22))
    # embankment + trees
    S.add(R(0, 850, W, 50, S.vlin([(0, "#b9a98c"), (1, "#8d7e68")], 850, 900)))
    S.add(R(0, 846, W, 8, "#d8cbb0"))
    pal = GREENS["deep"]
    S.add(tree_round(rng, 1560, 912, 250, fade_pal(pal, "#143a30", 0.1)))
    S.add(tree_round(rng, 1440, 920, 150, pal))
    S.add(bush(rng, 60, 905, 240, ("#2f6a44", "#4d8c52", "#84bb68")))
    calm_veil(S, "#eef9ff", 0.2)
    vignette(S, "#1f3a3c", 0.22)


# ----------------------------------------------------------------------------------------------
# FRANKFURT - sunset, glass skyline over the Main + old gabled houses
# ----------------------------------------------------------------------------------------------
def glass_tower(S, rng, x, base, w, top, kind, haze, ht=0.0, lit=0.2):
    left, mid_, right = mix("#ffb88a", haze, ht), mix("#9a7fb4", haze, ht), mix("#40407a", haze, ht)
    fill = S.lin([(0, left), (0.45, mid_), (1, right)], x, 0, x + w, 0)
    mist = S.vlin([(0, haze, 0), (1, haze, 0.5 + ht * 0.4)], top, base)
    out = []
    cx = x + w / 2
    if kind == "pyr":
        out.append(poly([(x, top), (cx, top - 52), (x + w, top)], fill))
        out.append(poly([(cx, top - 52), (x + w, top), (cx + 2, top)], mix("#40407a", haze, ht), 0.5))
        out.append(R(cx - 1, top - 70, 2, 20, mix("#d9c0c8", haze, ht)))
    if kind == "slant":
        body = [(x, base), (x, top + 38), (x + w, top), (x + w, base)]
        out.append(poly(body, fill))
    elif kind == "notch":
        out.append(poly([(x, base), (x, top), (x + w * 0.38, top), (x + w * 0.38, top - 14), (x + w * 0.62, top - 14), (x + w * 0.62, top), (x + w, top), (x + w, base)], fill))
        out.append(R(cx - 1, top - 70, 2, 56, mix("#e8c8c8", haze, ht)))
    elif kind == "step":
        out.append(R(x, top, w, base - top, fill))
        out.append(R(x + w * 0.15, top - 16, w * 0.7, 16, fill))
        out.append(R(x + w * 0.3, top - 30, w * 0.4, 14, fill))
        out.append(R(cx - 1, top - 74, 2, 44, mix("#e8c8c8", haze, ht)))
    else:
        out.append(R(x, top, w, base - top, fill))
    # mullions, floor bands, window lights
    d = "".join("M%s %sV%s" % (n(x + k), n(top), n(base)) for k in range(6, int(w), 8))
    out.append(S_(d, mix("#ffe0d0", haze, ht), 0.8, 0.22))
    d = "".join("M%s %sH%s" % (n(x), n(top + k), n(x + w)) for k in range(12, int(base - top), 16))
    out.append(S_(d, mix("#2c2a58", haze, ht), 0.8, 0.22))
    out.append(R(x + w * 0.88, top, w * 0.12, base - top, "#20204a", 0.18))
    out.append(R(x, top, 3, base - top, "#ffe2c0", 0.4))
    out.append(R(x, top, w, base - top, mist))
    if lit:
        d = ""
        for yy in range(int(top + 10), int(base - 20), 16):
            for xx in range(int(x + 4), int(x + w - 8), 8):
                if rng.random() < lit:
                    d += "M%s %sh4v6h-4Z" % (n(xx), n(yy))
        out.append(P(d, "#ffd88a", 0.75 * (1 - ht)))
    return G(out)


def timber(x, top, w, floors, fh, col):
    d = ""
    for f in range(1, floors):
        d += "M%s %sh%s" % (n(x), n(top + f * fh - 1), n(w))
    cols = max(2, int(w / 27))
    gap = w / cols
    for c in range(cols + 1):
        d += "M%s %sV%s" % (n(x + c * gap), n(top), n(top + (floors - 1) * fh))
    return S_(d, col, 1.8, 0.85)


@scene("frankfurt", 505)
def scene_frankfurt(S, rng):
    haze = "#f0a0a0"
    sky(S, [(0, "#4a4f96"), (0.3, "#9a62a2"), (0.62, "#f08a7c"), (0.88, "#ffc486"), (1, "#ffe0a0")], 600)
    sun(S, 780, 548, 44, core="#fffbe0", halo="#ffc070", o=1)
    rays(S, 780, 548, -150, -30, 10, 1300, "#ffe0a8", 0.09, rng)
    streaks(S, rng, 250, 520, 8, "#ffc28a", 0.55, wmin=300, wmax=700)
    cloud(S, rng, 380, 180, 1.5, "#f6b0b0", "#a2679e", "#ffe0c8", bounce="#ffb67a", o=0.95)
    cloud(S, rng, 1200, 110, 1.2, "#f3a6b0", "#8a5c9c", "#ffd8c0", bounce="#ffa874", o=0.95)
    cloud(S, rng, 1520, 250, 0.9, "#f8b4a8", "#9b629c", bounce="#ffb67a", o=0.95)
    cloud(S, rng, 110, 360, 1.05, "#f9bca4", "#a66a9c", bounce="#ffc084", o=0.95)
    cloud(S, rng, 560, 450, 0.7, "#ffc8a0", "#b87898", bounce="#ffd08c", o=0.85)
    birds(S, rng, [(900, 250, 1.0), (940, 232, 0.8), (990, 255, 0.8), (500, 330, 0.7)], "#4a3a66")
    # far hazy skyline
    S.add(skyline_blocks(rng, -20, W + 20, 604, 14, 46, "#d89aa6", 24, 60, 0.9))
    # far bank group (mirrored)
    lm = [R(0, 598, W, 12, "#6a4a78", 0.9)]
    towers = [(990, 62, 330, "box", 0.18), (1055, 56, 250, "step", 0.1), (1125, 70, 345, "pyr", 0.06), (1215, 48, 290, "slant", 0.08),
              (1265, 78, 410, "notch", 0.0), (1352, 56, 300, "box", 0.08), (1418, 54, 370, "step", 0.02), (1482, 50, 270, "slant", 0.1),
              (1540, 60, 320, "box", 0.14)]
    for x, w, h in [(960, 50, 150), (1030, 44, 120), (1100, 52, 170), (1190, 44, 140), (1330, 40, 130), (1395, 40, 160), (1460, 44, 120), (1520, 40, 150), (1575, 40, 130)]:
        lm.append(glass_tower(S, rng, x, 604, w, 604 - h, "box", haze, 0.3, lit=0.2))
    for x, w, h, kind, ht in towers:
        lm.append(glass_tower(S, rng, x, 604, w, 604 - h, kind, haze, ht, lit=0.22))
    S.add(G(lm, 'id="lm"'))
    S.add(R(0, 560, W, 60, S.vlin([(0, "#ffc08a", 0), (0.6, "#ffb48a", 0.5), (1, "#ffb48a", 0)], 560, 620)))
    # river
    S.add(R(0, 604, W, 296, S.vlin([(0, "#f7a688"), (0.35, "#c47a9c"), (1, "#52488a")], 604, 900)))
    reflect(S, "lm", 604, 900, "#8a5f96", 0.55, 40, rng, fade_col=None)
    sparkle = ""
    for _ in range(120):
        t = rng.random() ** 1.2
        y = 610 + t * 250
        sp = 40 + t * 300
        sparkle += "M%s %sh%s" % (n(780 + rng.uniform(-sp, sp)), n(y), n(rng.uniform(10, 40) * (0.5 + t)))
    S.add(S_(sparkle, "#ffe6a8", 2.6, 0.55, ' stroke-linecap="round"'))
    ripple = "".join("M%s %sh%s" % (n(rng.uniform(0, W)), n(620 + (rng.random() ** 1.3) * 270), n(rng.uniform(30, 120))) for _ in range(60))
    S.add(S_(ripple, "#ffd0b0", 2.2, 0.28, ' stroke-linecap="round"'))
    # Eiserner Steg (hazy, steel green)
    sc = mix("#5d7f6f", "#c4909c", 0.45)
    S.add(R(360, 626, 640, 6, sc), R(360, 632, 640, 3, dark(sc, 0.3), 0.6))
    d, hang = "M360 628Q415 590 470 556M470 556Q665 668 860 556M860 556Q930 590 1000 628", ""
    for k in range(1, 20):
        t = k / 20
        px = 470 + 390 * t
        py = (1 - t) ** 2 * 556 + 2 * t * (1 - t) * 668 + t * t * 556
        hang += "M%s %sV627" % (n(px), n(py))
    S.add(S_(d, sc, 2.4), S_(hang, sc, 1, 0.8))
    for px in (470, 860):
        S.add(poly([(px - 9, 632), (px - 4, 548), (px + 4, 548), (px + 9, 632)], sc), R(px - 14, 626, 28, 30, mix("#a58a96", haze, 0.3)))
    # near-bank old town (stepped gables, half-timbered)
    S.add(R(0, 858, 1250, 42, S.vlin([(0, "#4a3d70"), (1, "#2c2650")], 858, 900)), R(0, 852, 1250, 8, "#7a6a98"))
    wh = []
    x = 940
    for w, fl, plaster in [(95, 4, "#dcc2a0"), (80, 5, "#d8b394"), (110, 4, "#e2cbae")]:
        wh.append(speicher(S, rng, x, 905, w, fl, plaster, "#6d3b30", "#7a3a2e", "gable", lit=0.4))
        wh.append(timber(x, 905 - fl * 34, w, fl, 34, "#7a3a2e"))
        x += w + 3
    S.add(G(wh, 'transform="translate(1640 905) scale(1.3) translate(-1290 -905)"'))
    # quay in the foreground (left), lamp glow
    glow(S, 1180, 780, 130, "#ffc480", 0.4)
    S.add(R(1176, 780, 5, 90, "#2a2444"), R(1170, 764, 16, 18, "#ffe0a0"), poly([(1166, 764), (1178, 752), (1190, 764)], "#2a2444"))
    calm_veil(S, "#ffe8d8", 0.16)
    vignette(S, "#2a1f48", 0.3)


# ----------------------------------------------------------------------------------------------
# DRESDEN - lavender dusk, Frauenkirche dome, Elbe, paddle steamer
# ----------------------------------------------------------------------------------------------
def frauenkirche_dresden(S, rng, cx, base, haze, ht):
    st, stl, sh, win = (mix(c, haze, ht) for c in ("#a69b88", "#cfc3ac", "#6e6471", "#403a50"))
    out = []
    # body + corner stair towers
    out += [R(cx - 112, base - 150, 224, 150, st), R(cx - 112, base - 150, 36, 150, stl, 0.4), R(cx + 56, base - 150, 56, 150, sh, 0.5)]
    out.append(R(cx - 116, base - 156, 232, 9, mix("#8c8272", haze, ht)))
    out.append(window_grid(cx - 98, base - 135, 6, 1, 14, 38, 38, 0, win, 0.8, arch=True))
    out.append(window_grid(cx - 98, base - 82, 6, 1, 14, 40, 38, 0, win, 0.8, arch=True))
    for tx in (cx - 100, cx + 100):
        out += [R(tx - 18, base - 210, 36, 60, st), R(tx + 4, base - 210, 14, 60, sh, 0.5), R(tx - 21, base - 214, 42, 6, mix("#8c8272", haze, ht)),
                P("M%s %sC%s %s %s %s %s %sC%s %s %s %s %s %sZ" % (n(tx - 17), n(base - 214), n(tx - 20), n(base - 234), n(tx - 6), n(base - 246), n(tx), n(base - 262),
                                                                    n(tx + 6), n(base - 246), n(tx + 20), n(base - 234), n(tx + 17), n(base - 214)), mix("#8d8574", haze, ht)),
                R(tx - 0.8, base - 276, 1.6, 16, "#d9b85a")]
    # drum + bell dome with ribs
    out += [R(cx - 80, base - 190, 160, 40, st), R(cx + 30, base - 190, 50, 40, sh, 0.5), R(cx - 86, base - 195, 172, 8, mix("#8c8272", haze, ht))]
    out.append(window_grid(cx - 66, base - 184, 5, 1, 12, 26, 33, 0, win, 0.8, arch=True))
    dome = "M%s %sC%s %s %s %s %s %sL%s %sC%s %s %s %s %s %sZ" % (n(cx - 76), n(base - 192), n(cx - 86), n(base - 252), n(cx - 60), n(base - 312), n(cx - 16), n(base - 352),
                                                                 n(cx + 16), n(base - 352), n(cx + 60), n(base - 312), n(cx + 86), n(base - 252), n(cx + 76), n(base - 192))
    out.append(P(dome, mix("#8f8575", haze, ht)))
    out.append(P("M%s %sC%s %s %s %s %s %sL%s %sZ" % (n(cx - 76), n(base - 192), n(cx - 86), n(base - 252), n(cx - 60), n(base - 312), n(cx - 16), n(base - 352), n(cx), n(base - 192)), stl, 0.38))
    out.append(P("M%s %sC%s %s %s %s %s %sL%s %sZ" % (n(cx + 76), n(base - 192), n(cx + 86), n(base - 252), n(cx + 60), n(base - 312), n(cx + 16), n(base - 352), n(cx), n(base - 192)), sh, 0.45))
    d = ""
    for k in range(-3, 4):
        d += "M%s %sC%s %s %s %s %s %s" % (n(cx + k * 22), n(base - 194), n(cx + k * 24), n(base - 250), n(cx + k * 10), n(base - 310), n(cx + k * 4.5), n(base - 351))
    out.append(S_(d, stl, 1.6, 0.4))
    out.append(P("".join("M%s %sa5 7 0 1 0 10 0a5 7 0 1 0 -10 0" % (n(cx + dx - 5), n(base - yy)) for dx, yy in ((-40, 235), (0, 240), (40, 235), (-22, 300), (22, 300))), win, 0.7))
    # lantern + cupola + cross
    out += [R(cx - 18, base - 392, 36, 42, st), R(cx + 4, base - 392, 14, 42, sh, 0.5), R(cx - 22, base - 396, 44, 6, mix("#8c8272", haze, ht)),
            window_grid(cx - 11, base - 386, 2, 1, 7, 26, 13, 0, win, 0.85, arch=True),
            onion(cx, base - 396, 34, 40, mix("#8d8574", haze, ht), stl)]
    return G(out)


def hofkirche(S, cx, base, haze, ht):
    st, sh, roof, cop = mix("#b3a591", haze, ht), mix("#7c7078", haze, ht), mix("#6a7284", haze, ht), mix("#7fae9c", haze, ht)
    out = [R(cx - 40, base - 120, 86, 120, st), R(cx + 20, base - 120, 26, 120, sh, 0.5),
           poly([(cx - 46, base - 120), (cx - 28, base - 168), (cx + 38, base - 168), (cx + 52, base - 120)], roof),
           R(cx - 44, base - 124, 92, 6, mix("#8f8374", haze, ht)),
           R(cx - 74, base - 250, 34, 250, st), R(cx - 56, base - 250, 16, 250, sh, 0.5),
           R(cx - 78, base - 256, 42, 7, mix("#8f8374", haze, ht)),
           window_grid(cx - 66, base - 232, 1, 3, 12, 30, 0, 52, mix("#403a50", haze, ht), 0.8, arch=True),
           R(cx - 70, base - 282, 26, 30, st), onion(cx - 57, base - 282, 30, 52, cop, mix("#b6e2d0", haze, ht)),
           R(cx - 62, base - 318, 10, 16, st), onion(cx - 57, base - 318, 16, 34, cop, mix("#b6e2d0", haze, ht))]
    out.append(P("".join("M%s %sh3v-9h-3Z" % (n(cx - 36 + k * 7), n(base - 126)) for k in range(12)), mix("#e8dcc8", haze, ht)))
    return G(out)


def paddle_steamer(S, x, y, s=1.0):
    out = [poly([(x - 100, y - 16), (x + 110, y - 16), (x + 92, y + 6), (x - 86, y + 6)], "#f4ede0"), R(x - 100, y - 16, 210, 5, "#b8483c"),
           R(x - 70, y - 40, 140, 24, "#fbf6ea"), R(x - 56, y - 64, 100, 24, "#fbf6ea"), R(x - 62, y - 68, 112, 5, "#c9bfae"),
           R(x - 76, y - 44, 152, 4, "#c9bfae"),
           P("".join("M%s %sh9v10h-9Z" % (n(x - 60 + k * 16), n(y - 36)) for k in range(8)), "#4b5878", 0.85),
           P("".join("M%s %sh9v9h-9Z" % (n(x - 46 + k * 16), n(y - 60)) for k in range(6)), "#4b5878", 0.85),
           R(x + 18, y - 104, 16, 40, "#2f2a40"), R(x + 18, y - 90, 16, 7, "#c4473c"), R(x + 15, y - 106, 22, 4, "#2f2a40"),
           R(x - 28, y - 96, 10, 32, "#2f2a40"), R(x - 28, y - 84, 10, 5, "#c4473c"),
           S_("M%s %sV%s" % (n(x - 94), n(y - 16), n(y - 60)), "#3a3548", 1.6), poly([(x - 94, y - 60), (x - 94, y - 50), (x - 78, y - 55)], "#d9a43c")]
    # paddle wheel box
    out += [P("M%s %sa22 18 0 0 1 44 0Z" % (n(x - 48), n(y - 14)), "#c4473c"), P("M%s %sa22 18 0 0 1 44 0Z" % (n(x - 40), n(y - 14)), "#e8dccb", 0.4)]
    out += [E(x + 36, y - 118, 38, 10, "#c9bfd4", 0.45), E(x + 80, y - 132, 36, 11, "#cfc6da", 0.32), E(x + 120, y - 148, 32, 12, "#d6cde0", 0.22)]
    return G(out, 'transform="translate(%s %s) scale(%s) translate(%s %s)"' % (n(x), n(y), n2(s), n(-x), n(-y)))


@scene("dresden", 606)
def scene_dresden(S, rng):
    haze = "#e4b9c8"
    sky(S, [(0, "#6663a8"), (0.35, "#a290c4"), (0.7, "#f1b8bc"), (0.92, "#ffd9ae"), (1, "#ffe6b8")], 620)
    sun(S, 560, 520, 34, core="#fff6e0", halo="#ffcfa0", o=0.85)
    streaks(S, rng, 270, 480, 6, "#f8c8c0", 0.5, wmin=300, wmax=640)
    cloud(S, rng, 430, 175, 1.45, "#f1cdd8", "#9a82b6", "#ffeee8", bounce="#ffc7a8", o=0.95)
    cloud(S, rng, 1180, 95, 1.2, "#efc4d6", "#8f78b2", "#ffe8e4", bounce="#ffc2a6", o=0.95)
    cloud(S, rng, 1500, 270, 0.9, "#f6d0cc", "#a38ab8", bounce="#ffc7a8", o=0.92)
    cloud(S, rng, 100, 350, 1.0, "#f6d4d0", "#a88cba", bounce="#ffcaa8", o=0.92)
    birds(S, rng, [(860, 250, 1.0), (905, 270, 0.8), (1330, 150, 0.7)], "#53466a")
    S.add(skyline_blocks(rng, -20, W + 20, 610, 12, 40, "#d4a8bc", 24, 60, 0.9))
    # far bank group
    lm = [R(0, 604, W, 40, "#8a7a94", 0.95)]
    # baroque town houses
    xs = 900
    while xs < 1640:
        w = rng.uniform(46, 72)
        if not (1060 < xs < 1330):
            lm.append(house(S, rng, xs, 604, w, rng.uniform(46, 90), rng.choice(["#f0d8c0", "#e6c8b0", "#dfd2c4", "#efd0bc"]),
                            rng.choice(["#7f6a7e", "#6a7084", "#8a5f60"]), "#8a7a80", rh=rng.uniform(36, 58), haze=haze, ht=0.28, flowers_=False, lit=0.4))
        xs += w + rng.uniform(0, 4)
    lm.append(hofkirche(S, 1015, 604, haze, 0.18))
    lm.append(frauenkirche_dresden(S, rng, 1200, 604, haze, 0.0))
    # Hausmannsturm
    lm += [R(1394, 360, 40, 244, mix("#b8a894", haze, 0.22)), R(1416, 360, 18, 244, mix("#7c7078", haze, 0.22), 0.5),
           window_grid(1406, 380, 1, 3, 12, 28, 0, 52, "#403a50", 0.8, arch=True), R(1390, 354, 48, 8, mix("#8f8374", haze, 0.22)),
           onion(1414, 354, 44, 58, mix("#7fae9c", haze, 0.22), mix("#b6e2d0", haze, 0.22))]
    # Bruehl terrace wall with balustrade
    lm += [R(860, 596, W - 860, 46, "#b9a79a"), R(860, 590, W - 860, 8, "#d8c8b8"), R(860, 628, W - 860, 14, "#8e7e8a", 0.8)]
    lm.append(P("".join("M%s 600h4v26h-4Z" % n(x) for x in range(866, W, 12)), "#d8c8b8", 0.9))
    lm.append(P("".join("M%s 626v16h20v-16Z" % n(x) for x in range(880, W, 60)), "#6e5e7a", 0.5))
    # Augustus bridge (arched stone)
    lm.append(R(330, 614, 560, 14, "#c4aeb4", 0.95))
    lm.append(R(330, 628, 560, 22, "#b49ca8", 0.95))
    for k in range(6):
        ax = 346 + k * 90
        lm.append(P("M%s 650V638Q%s 616 %s 638V650Z" % (n(ax), n(ax + 37), n(ax + 74)), "#b8a2b8"))
    lm.append(R(330, 608, 560, 7, "#e0cfd2", 0.9))
    S.add(R(0, 604, W, 296, S.vlin([(0, "#f2b6b0"), (0.3, "#b894b8"), (1, "#5a529a")], 604, 900)))
    S.add(G(lm, 'id="lm"'))
    reflect(S, "lm", 640, 900, "#8470a8", 0.5, 38, rng)
    S.add(R(0, 560, W, 100, S.vlin([(0, "#ffd0b4", 0), (0.6, "#ffcfb6", 0.38), (1, "#ffd0b4", 0)], 560, 660)))
    ripple = "".join("M%s %sh%s" % (n(rng.uniform(0, W)), n(650 + (rng.random() ** 1.3) * 250), n(rng.uniform(30, 120))) for _ in range(70))
    S.add(S_(ripple, "#ffe0cc", 2.2, 0.3, ' stroke-linecap="round"'))
    S.add(poly([(480, 735), (760, 735), (720, 830), (520, 830)], "#fff0e0", 0.0))
    # paddle steamer + wake
    S.add(E(560, 748, 190, 7, "#fff0e0", 0.3), E(500, 758, 260, 7, "#fff0e0", 0.2))
    S.add(paddle_steamer(S, 640, 742, 1.1))
    S.add(poly([(530, 752), (760, 752), (740, 800), (550, 800)], "#f4ede0", 0.2))
    # near bank: meadow, trees
    S.add(P("M0 840Q300 810 640 836T1300 846T1600 830V900H0Z", S.vlin([(0, "#5c8a68"), (1, "#2f5a4e")], 810, 900)))
    S.add(P("M0 860Q260 838 560 856T1100 868T1600 856V900H0Z", "#3e6e58", 0.7))
    S.add(grass_tufts(rng, 0, 1100, 845, 900, 50, "#7aa87a", 0.5))
    pal = GREENS["teal"]
    S.add(tree_round(rng, 1450, 905, 250, fade_pal(pal, "#1d2f4a", 0.2)))
    S.add(tree_round(rng, 1560, 910, 340, fade_pal(pal, "#1d2f4a", 0.25)))
    S.add(bush(rng, 1330, 915, 190, ("#2c5a4c", "#3f7a62", "#6aa886")))
    calm_veil(S, "#fff0e8", 0.16)
    vignette(S, "#2a2050", 0.3)


# ----------------------------------------------------------------------------------------------
# LEIPZIG - fresh spring morning, Altes Rathaus on the market square
# ----------------------------------------------------------------------------------------------
BLOSSOM = ("#b25479", "#e280a0", "#f6b6c8", "#fde4ec")


def market_stall(S, rng, x, base, w, c1, c2):
    out = [R(x + 4, base - 44, 4, 44, "#6a4a38"), R(x + w - 8, base - 44, 4, 44, "#6a4a38"), R(x + 6, base - 20, w - 12, 20, "#a87a52"),
           R(x + 6, base - 20, w - 12, 5, "#8a5e3c")]
    sw = w / 8
    for k in range(8):
        out.append(P("M%s %sh%sv%sh%sZ" % (n(x + k * sw), n(base - 66), n(sw), n(26), n(-sw)), c1 if k % 2 == 0 else c2))
        out.append(P("M%s %sa%s %s 0 0 0 %s 0Z" % (n(x + k * sw), n(base - 40), n(sw / 2), n(sw * 0.45), n(sw)), c1 if k % 2 == 0 else c2))
    out.append(P("M%s %sL%s %sL%s %sL%s %sZ" % (n(x - 4), n(base - 66), n(x + 8), n(base - 80), n(x + w - 8), n(base - 80), n(x + w + 4), n(base - 66)), c1))
    out.append(circles([(x + 12 + k * 9, base - 22, 4) for k in range((w - 24) // 9)], rng.choice(["#e8553a", "#f2c13c", "#8cc453"])))
    out.append(E(x + w / 2, base + 3, w * 0.55, 4, "#4a3a4a", 0.2))
    return G(out)


def altes_rathaus(S, rng, x0, x1, base):
    wall, wl, sh = "#efdcae", "#fff2cc", "#c9ab78"
    roofc, roofd = "#b4573f", "#7e3a30"
    wh = 112
    top = base - wh
    cx = (x0 + x1) / 2
    out = []
    # tower behind the roof ridge
    out += [R(cx - 30, top - 262, 60, 120, wall), R(cx + 8, top - 262, 22, 120, sh, 0.5), R(cx - 36, top - 270, 72, 9, "#d9c18c"),
            window_grid(cx - 15, top - 248, 2, 1, 11, 30, 19, 0, "#4a4054", 0.85, arch=True),
            R(cx - 26, top - 318, 52, 48, "#f4e4b8"), R(cx + 6, top - 318, 20, 48, sh, 0.4),
            window_grid(cx - 16, top - 310, 3, 1, 8, 34, 14, 0, "#4a4054", 0.8, arch=True),
            onion(cx, top - 318, 62, 64, "#6aa896", "#b8e4d2"), R(cx - 6, top - 394, 12, 16, "#d9c18c"), onion(cx, top - 394, 22, 36, "#6aa896", "#b8e4d2")]
    # big steep roof
    roof = "M%s %sL%s %sL%s %sL%s %sZ" % (n(x0 - 14), n(top + 4), n(x0 + 46), n(top - 196), n(x1 - 46), n(top - 196), n(x1 + 14), n(top + 4))
    out.append(P(roof, roofc))
    out.append(tiles(S, roof, x0 - 14, top - 196, x1 + 14, top + 4, 7, roofd, 0.5, 1.4, "9 3"))
    out.append(P("M%s %sL%s %sL%s %sL%s %sZ" % (n(x0 - 14), n(top + 4), n(x0 + 46), n(top - 196), n(x0 + 120), n(top - 196), n(x0 + 70), n(top + 4)), "#ffd9a0", 0.16))
    out.append(P("M%s %sL%s %sL%s %sL%s %sZ" % (n(x1 + 14), n(top + 4), n(x1 - 46), n(top - 196), n(x1 - 150), n(top - 196), n(x1 - 90), n(top + 4)), roofd, 0.28))
    out.append(R(x0 + 40, top - 200, x1 - x0 - 80, 7, "#d98a60"))
    for xc in (x0 + 140, cx + 120, x1 - 130):
        out.append(R(xc, top - 232, 14, 44, "#9a5a48"))
        out.append(R(xc - 3, top - 236, 20, 6, "#6a3a30"))
    # dormers (renaissance scroll gables)
    for row, (yy, cnt, inset) in enumerate(((top - 52, 7, 38), (top - 118, 5, 100))):
        step = (x1 - x0 - 2 * inset) / (cnt - 1)
        for k in range(cnt):
            dx = x0 + inset + k * step
            out += [R(dx - 13, yy - 22, 26, 26, "#efdcae"), R(dx + 3, yy - 22, 10, 26, sh, 0.5), R(dx - 6, yy - 16, 12, 18, "#4a4054", 0.85),
                    poly([(dx - 17, yy - 22), (dx, yy - 44), (dx + 17, yy - 22)], "#efdcae"), poly([(dx, yy - 44), (dx + 17, yy - 22), (dx + 3, yy - 22)], sh, 0.45),
                    circles([(dx - 15, yy - 26, 4), (dx + 15, yy - 26, 4)], "#e0c690"), C(dx, yy - 47, 2.4, "#d9a43c")]
    # facade
    out += [R(x0, top, x1 - x0, wh, wall), R(x0, top, 90, wh, wl, 0.4), R(x1 - 120, top, 120, wh, sh, 0.35), R(x0 - 4, top - 4, x1 - x0 + 8, 8, "#d9c18c"),
            R(x0, top + 50, x1 - x0, 4, "#d4b884")]
    cols = int((x1 - x0 - 40) / 46)
    gap = (x1 - x0) / cols
    out.append(window_grid(x0 + gap / 2 - 8, top + 12, cols, 1, 16, 32, gap, 0, "#4a4054", 0.85))
    out.append(P("".join("M%s %sh20v3h-20Z" % (n(x0 + gap * (c + 0.5) - 10), n(top + 44)) for c in range(cols)), "#fff2cc", 0.8))
    out.append(window_grid(x0 + 6, base - 56, int((x1 - x0 - 12) / 62), 1, 40, 56, 62, 0, "#3d3040", 0.9, arch=True))
    out.append(P("".join("M%s %sh6v56h-6Z" % (n(x0 + 2 + k * 62), n(base - 56)) for k in range(int((x1 - x0 - 12) / 62) + 1)), wl, 0.9))
    out.append(R(x0, base - 3, x1 - x0, 3, sh, 0.7))
    # projecting central bay + clock
    out += [R(cx - 40, top - 8, 80, wh + 8, "#f4e4b8"), R(cx + 16, top - 8, 24, wh + 8, sh, 0.4), R(cx - 44, top - 12, 88, 8, "#d9c18c"),
            C(cx, top + 22, 14, "#fff6dc"), S_("M%s %sV%sM%s %sH%s" % (n(cx), n(top + 22), n(top + 12), n(cx), n(top + 22), n(cx + 8)), "#4a4054", 1.8),
            C(cx, top + 22, 14, "none").replace('fill="none"', 'fill="none" stroke="#d9a43c" stroke-width="2.4"')]
    return G(out)


@scene("leipzig", 707)
def scene_leipzig(S, rng):
    haze = "#e4f2dc"
    sky(S, [(0, "#79c8e0"), (0.4, "#b2e2dc"), (0.8, "#eaf2d2"), (1, "#fbf3cc")], 600)
    sun(S, 250, 130, 30, core="#fffdf0", halo="#fff0b0", o=0.9)
    rays(S, 250, 130, 10, 70, 8, 1000, "#fff8d0", 0.08, rng)
    cloud(S, rng, 520, 215, 1.5, "#ffffff", "#bfe0e4", "#ffffff", bounce="#fff0c0")
    cloud(S, rng, 1230, 100, 1.1, "#ffffff", "#bfdfe4", bounce="#fff0c0")
    cloud(S, rng, 1500, 290, 0.85, "#fffef4", "#c4e2e4", bounce="#fff0c0")
    cloud(S, rng, 110, 400, 0.95, "#ffffff", "#c8e4e4", o=0.9)
    cloud(S, rng, 800, 440, 0.7, "#ffffff", "#c8e4e4", o=0.85)
    birds(S, rng, [(1000, 180, 1.0), (1045, 196, 0.8), (1090, 176, 0.8), (600, 360, 0.7)], "#3d5a5a")
    # far town: Nikolaikirche + Neues Rathaus tower (hazy)
    S.add(skyline_blocks(rng, -20, W + 20, 610, 12, 40, "#bcd8d0", 24, 60, 0.9))
    nt = mix("#a89c90", haze, 0.38)
    S.add(R(1516, 250, 44, 360, nt), R(1544, 250, 16, 360, mix("#7c7078", haze, 0.38), 0.5), R(1510, 244, 56, 9, mix("#8f8374", haze, 0.38)),
          window_grid(1528, 270, 1, 3, 14, 36, 0, 64, mix("#403a50", haze, 0.38), 0.8, arch=True),
          poly([(1512, 244), (1538, 150), (1564, 244)], mix("#6a7886", haze, 0.38)), R(1537, 134, 2, 18, "#d9b85a"))
    for dx in (1504, 1556):
        S.add(R(dx, 226, 10, 20, nt), poly([(dx - 1, 226), (dx + 5, 202), (dx + 11, 226)], mix("#6a7886", haze, 0.38)))
    S.add(R(870, 400, 38, 210, mix("#b5a999", haze, 0.4)), R(890, 400, 18, 210, mix("#7c7078", haze, 0.4), 0.45),
          window_grid(880, 420, 1, 2, 12, 30, 0, 60, mix("#403a50", haze, 0.4), 0.7, arch=True))
    S.add(onion(889, 400, 50, 56, mix("#7fae9c", haze, 0.4), mix("#b6e2d0", haze, 0.4)), R(884, 332, 10, 14, mix("#b5a999", haze, 0.4)),
          onion(889, 344, 20, 36, mix("#7fae9c", haze, 0.4), mix("#b6e2d0", haze, 0.4)))
    S.add(far_trees(rng, -20, W + 20, 628, 40, 66, "#8fc28a", "#a9d49a"))
    S.add(R(0, 520, W, 120, S.vlin([(0, haze, 0), (1, haze, 0.5)], 520, 640)))
    # ground: park lawn left, cobbled square right
    S.add(R(0, 628, W, 272, S.vlin([(0, "#9ad07c"), (0.5, "#74b866"), (1, "#559a52")], 628, 900)))
    sq = [(780, 700), (1600, 700), (1600, 900), (330, 900)]
    S.add(poly(sq, S.vlin([(0, "#f1e2b8"), (1, "#d6c294")], 700, 900)))
    S.add(poly([(780, 700), (1600, 700), (1600, 706), (780, 706)], "#b09a6c", 0.0))
    S.add(cobbles(rng, S, 330, 1600, 702, 900, 1190, 650, "#a88f5c", 0.3, rows=13))
    S.add(E(1190, 706, 320, 12, "#6a5a3a", 0.22))
    S.add(altes_rathaus(S, rng, 940, 1440, 702))
    # market stalls
    for sx, c1, c2 in ((1010, "#d94f3d", "#fff6e6"), (1130, "#4a9a5a", "#fff6e6"), (1250, "#e8a63a", "#fff6e6"), (1370, "#4a7fb8", "#fff6e6")):
        S.add(market_stall(S, rng, sx, 768, 92, c1, c2))
    # trees: blossoming, spring greens
    S.add(tree_line(rng, 60, 700, 660, 120, 190, fade_pal(BLOSSOM, haze, 0.25), (110, 190), shadow=False))
    S.add(tree_line(rng, 140, 780, 668, 150, 220, fade_pal(GREENS["spring"], haze, 0.2), (90, 160), shadow=False))
    S.add(tree_round(rng, 800, 716, 280, GREENS["spring"]))
    S.add(tree_round(rng, 1560, 740, 400, fade_pal(GREENS["deep"], "#1f4a30", 0.1)))
    S.add(tree_round(rng, 905, 706, 130, GREENS["spring"], shadow=False))
    S.add(grass_tufts(rng, 0, 780, 700, 900, 120, "#3f8a45", 0.5))
    S.add(flowers(rng, 0, 760, 700, 900, 110, ["#fff2a0", "#ffffff", "#ffc4d6", "#f4d03c"]))
    S.add(bush(rng, 1450, 905, 230, ("#2e6a42", "#4a8c50", "#86c068")))
    calm_veil(S, "#f6fff0", 0.2)
    vignette(S, "#1f4a30", 0.18)


# ----------------------------------------------------------------------------------------------
# STUTTGART - golden afternoon, Neues Schloss, vineyards, TV tower
# ----------------------------------------------------------------------------------------------
def vineyard_hill(S, rng, ybase, comps, fill, s1, s2, spacing=11, sw=4.5, so=0.5, tilt=0.0):
    pts = ridge_pts(rng, ybase, comps, step=70)
    body = smooth(pts) + "L%s %sL%s %sZ" % (n(pts[-1][0]), H + 20, n(pts[0][0]), H + 20)
    a, b = "", ""
    for k in range(1, 30):
        off = k * spacing * (1 + 0.025 * k)
        line = smooth([(x, y + off + tilt * (x - W / 2) * 0.02 * k) for x, y in pts])
        if k % 2:
            a += line
        else:
            b += line
    return pts, G([P(body, fill), G([S_(a, s1, sw, so), S_(b, s2, sw * 0.6, so)], 'clip-path="%s"' % S.clip(body))])


def tiny_house(x, y, w, wall, roof):
    return G([R(x, y - w * 0.55, w, w * 0.55, wall), poly([(x - 2, y - w * 0.55), (x + w / 2, y - w * 0.98), (x + w + 2, y - w * 0.55)], roof),
              R(x + w * 0.4, y - w * 0.3, w * 0.2, w * 0.3, "#6a5a58", 0.7)])


def tv_tower(x, base, col, hi):
    return G([poly([(x - 5, base), (x - 1.8, base - 190), (x + 1.8, base - 190), (x + 5, base)], col),
              R(x - 0.8, base - 250, 1.6, 64, col),
              poly([(x - 14, base - 176), (x + 14, base - 176), (x + 20, base - 190), (x + 14, base - 202), (x - 14, base - 202), (x - 20, base - 190)], col),
              E(x, base - 206, 12, 4, col), R(x - 2, base - 150, 4, 12, hi, 0.5), R(x - 2.2, base - 120, 4.4, 5, col)])


def mansard(S, xa, xb, ytop, cop, copd, copl, dormers=True):
    low = "M%s %sL%s %sL%s %sL%s %sZ" % (n(xa - 6), n(ytop + 3), n(xa + 14), n(ytop - 34), n(xb - 14), n(ytop - 34), n(xb + 6), n(ytop + 3))
    up = "M%s %sL%s %sL%s %sL%s %sZ" % (n(xa + 14), n(ytop - 34), n(xa + 36), n(ytop - 50), n(xb - 36), n(ytop - 50), n(xb - 14), n(ytop - 34))
    out = [P(low, cop), tiles(S, low, xa - 6, ytop - 34, xb + 6, ytop + 3, 5, copd, 0.5, 1.2, "7 2"), P(up, mix(cop, copl, 0.3)),
           tiles(S, up, xa + 14, ytop - 50, xb - 14, ytop - 34, 5, copd, 0.4, 1.2, "7 2"), R(xa + 36, ytop - 52, xb - xa - 72, 3, copl, 0.8)]
    if dormers:
        x = xa + 26
        while x < xb - 30:
            out += [R(x - 7, ytop - 26, 14, 18, "#f1e2b4"), R(x - 4, ytop - 22, 8, 12, "#4a4a5a", 0.85), poly([(x - 9, ytop - 26), (x, ytop - 38), (x + 9, ytop - 26)], copd)]
            x += 38
    return G(out)


def neues_schloss(S, rng, x0, x1, base):
    wall, wl, sh = "#f2e3b6", "#fff6d8", "#c8ac7c"
    cop, copd, copl = "#69a795", "#3f7d6c", "#a4d6c2"
    wh = 96
    top = base - wh
    cx = (x0 + x1) / 2
    out = []
    out.append(mansard(S, x0 + 50, cx - 80, top, cop, copd, copl))
    out.append(mansard(S, cx + 80, x1 - 50, top, cop, copd, copl))
    # central drum and dome
    out += [R(cx - 52, top - 92, 104, 40, wall), R(cx + 14, top - 92, 38, 40, sh, 0.45), R(cx - 58, top - 96, 116, 7, "#d9c18c"),
            window_grid(cx - 38, top - 86, 5, 1, 10, 26, 18, 0, "#4a4a5a", 0.85, arch=True),
            P("M%s %sC%s %s %s %s %s %sC%s %s %s %s %s %sZ" % (n(cx - 56), n(top - 96), n(cx - 60), n(top - 140), n(cx - 24), n(top - 168), n(cx), n(top - 176),
                                                                 n(cx + 24), n(top - 168), n(cx + 60), n(top - 140), n(cx + 56), n(top - 96)), cop),
            P("M%s %sC%s %s %s %s %s %sL%s %sZ" % (n(cx - 56), n(top - 96), n(cx - 60), n(top - 140), n(cx - 24), n(top - 168), n(cx), n(top - 176), n(cx), n(top - 96)), copl, 0.32),
            R(cx - 7, top - 200, 14, 24, wall), onion(cx, top - 200, 22, 30, cop, copl)]
    # body
    out += [R(x0, top, x1 - x0, wh, wall), R(x0, top, 120, wh, wl, 0.4), R(x1 - 130, top, 130, wh, sh, 0.4),
            R(x0 - 3, top - 4, x1 - x0 + 6, 7, "#d9c18c"), R(x0, base - 22, x1 - x0, 22, sh, 0.35)]
    cols = int((x1 - x0 - 80) / 36)
    gap = (x1 - x0) / cols
    out.append(window_grid(x0 + gap / 2 - 7, top + 14, cols, 1, 14, 30, gap, 0, "#4a4a5a", 0.85))
    out.append(window_grid(x0 + gap / 2 - 7, top + 54, cols, 1, 14, 24, gap, 0, "#4a4a5a", 0.85, arch=True))
    out.append(P("".join("M%s %sh18v3h-18Z" % (n(x0 + gap * (c + 0.5) - 9), n(top + 10)) for c in range(cols)), wl, 0.8))
    # corner pavilions
    for px in (x0 - 4, x1 - 64):
        out += [R(px, top - 24, 68, wh + 24, "#f6e8be"), R(px + 44, top - 24, 24, wh + 24, sh, 0.4), R(px - 3, top - 28, 74, 7, "#d9c18c"),
                window_grid(px + 12, top - 8, 3, 2, 10, 24, 20, 38, "#4a4a5a", 0.85, arch=False),
                P("M%s %sQ%s %s %s %sL%s %sZ" % (n(px - 4), n(top - 28), n(px + 34), n(top - 86), n(px + 72), n(top - 28), n(px - 4), n(top - 28)), cop),
                P("M%s %sQ%s %s %s %sL%s %sZ" % (n(px - 4), n(top - 28), n(px + 14), n(top - 70), n(px + 34), n(top - 62), n(px + 34), n(top - 28)), copl, 0.3),
                R(px + 33, top - 98, 2, 14, "#d9b85a")]
    # central risalit with pediment
    out += [R(cx - 96, top - 28, 192, wh + 28, "#f8ecc6"), R(cx + 52, top - 28, 44, wh + 28, sh, 0.35), R(cx - 100, top - 32, 200, 7, "#d9c18c"),
            poly([(cx - 104, top - 32), (cx, top - 70), (cx + 104, top - 32)], "#f8ecc6"), poly([(cx, top - 70), (cx + 104, top - 32), (cx + 4, top - 32)], sh, 0.35),
            poly([(cx - 104, top - 32), (cx, top - 70), (cx + 104, top - 32), (cx + 92, top - 32), (cx, top - 62), (cx - 92, top - 32)], "#dcc590"),
            C(cx, top - 46, 9, "#e6cf98"), C(cx, top - 46, 5, "#cdb27c")]
    for k in range(6):
        out.append(R(cx - 90 + k * 36, top - 22, 7, wh + 16, wl, 0.9))
    out.append(window_grid(cx - 80, top - 10, 5, 1, 16, 44, 36, 0, "#4a4a5a", 0.85, arch=True))
    out.append(window_grid(cx - 80, top + 46, 5, 1, 16, 38, 36, 0, "#3d3a4a", 0.9, arch=True))
    out.append(R(cx - 96, top + 38, 192, 5, "#d9c18c"))
    return G(out)


def topiary(rng, x, y, s):
    return G([R(x - 1.5 * s, y - 14 * s, 3 * s, 14 * s, "#5a4331"), C(x, y - 24 * s, 12 * s, "#2f6a3e"), C(x - 2 * s, y - 27 * s, 9 * s, "#4a8c4c"),
              C(x - 5 * s, y - 31 * s, 3.5 * s, "#8cc46a", 0.9), E(x + 4 * s, y, 13 * s, 3 * s, "#1f3a2a", 0.22)])


def fountain(S, rng, cx, cy, s):
    out = [E(cx, cy + 6 * s, 96 * s, 22 * s, "#5a4a3a", 0.25), E(cx, cy, 90 * s, 20 * s, "#d8cbb0"), E(cx, cy - 3 * s, 80 * s, 16 * s, "#9fd4e0"),
           E(cx, cy - 4 * s, 66 * s, 11 * s, "#c4e8ee", 0.6), R(cx - 5 * s, cy - 44 * s, 10 * s, 44 * s, "#d8cbb0"), R(cx - 5 * s, cy - 44 * s, 4 * s, 44 * s, "#f3ead4", 0.8),
           E(cx, cy - 46 * s, 22 * s, 5 * s, "#d8cbb0"), E(cx, cy - 48 * s, 18 * s, 3.5 * s, "#9fd4e0")]
    d = ""
    for k in (-1, 1):
        d += "M%s %sQ%s %s %s %s" % (n(cx), n(cy - 50 * s), n(cx + k * 20 * s), n(cy - 84 * s), n(cx + k * 44 * s), n(cy - 6 * s))
        d += "M%s %sQ%s %s %s %s" % (n(cx), n(cy - 50 * s), n(cx + k * 8 * s), n(cy - 96 * s), n(cx + k * 20 * s), n(cy - 8 * s))
    d += "M%s %sV%s" % (n(cx), n(cy - 50 * s), n(cy - 96 * s))
    out.append(S_(d, "#ffffff", 2.4 * s, 0.85, ' stroke-linecap="round"'))
    out.append(circles([(cx + rng.uniform(-40, 40) * s, cy - rng.uniform(0, 8) * s, 1.6 * s) for _ in range(10)], "#ffffff", 0.9))
    return G(out)


@scene("stuttgart", 808)
def scene_stuttgart(S, rng):
    haze = "#f4ecc4"
    sky(S, [(0, "#76bcd8"), (0.4, "#b4dccc"), (0.75, "#f4e6b0"), (1, "#fcecb8")], 560)
    sun(S, 330, 250, 36, core="#fffbe0", halo="#ffe49a", o=0.95)
    rays(S, 330, 250, 0, 80, 9, 1100, "#fff3c0", 0.1, rng)
    cloud(S, rng, 640, 150, 1.5, "#fffdf2", "#c4dcdc", "#ffffff", bounce="#ffe6a8")
    cloud(S, rng, 1230, 100, 1.1, "#fffbea", "#c0d8da", bounce="#ffe6a8")
    cloud(S, rng, 120, 140, 1.0, "#fffcec", "#c8e0dc", bounce="#ffe6a8", o=0.92)
    cloud(S, rng, 1500, 270, 0.8, "#fffaec", "#c4dcdc", bounce="#ffe6a8")
    birds(S, rng, [(900, 250, 1.0), (940, 265, 0.8), (990, 245, 0.8)], "#4a5a46")
    # vineyard hills
    pts1, h1 = vineyard_hill(S, rng, 430, [(40, 1500), (14, 480), (6, 190)], "#9bc59a", "#b6d890", "#7fb27a", 12, 5, 0.45)
    ty = ridge_y(pts1, 1480)
    S.add(h1, tv_tower(1480, ty + 6, mix("#8fa49a", haze, 0.15), "#fff0b0"))
    S.add(R(0, 360, W, 160, S.vlin([(0, haze, 0), (1, haze, 0.5)], 360, 520)))
    for hx_ in (260, 520, 700, 1180, 880, 400):
        S.add(tiny_house(hx_, ridge_y(pts1, hx_) + 46, 15, mix("#f0e0c0", haze, 0.35), mix("#b5573f", haze, 0.4)))
    pts2, h2 = vineyard_hill(S, rng, 520, [(26, 1100), (10, 360), (5, 150)], "#86b87a", "#a4cf78", "#6aa468", 13, 5.5, 0.5, tilt=-0.4)
    S.add(h2)
    S.add(R(0, 480, W, 150, S.vlin([(0, haze, 0), (1, haze, 0.38)], 480, 630)))
    for hx_ in (180, 470, 760, 1120, 620):
        S.add(tiny_house(hx_, ridge_y(pts2, hx_) + 58, 22, mix("#f2e2c4", haze, 0.2), mix("#b8573e", haze, 0.25)))
    S.add(tree_line(rng, 0, W, 640, 40, 70, fade_pal(GREENS["olive"], haze, 0.3), (24, 48), ("r", "p"), shadow=False))
    # garden ground
    S.add(R(0, 640, W, 260, S.vlin([(0, "#a2d472"), (0.5, "#7fba5c"), (1, "#5e9c4c")], 640, 900)))
    S.add(poly([(1155, 662), (1225, 662), (1560, 900), (820, 900)], S.vlin([(0, "#f4e6c0"), (1, "#dcc898")], 662, 900)))
    S.add(E(1190, 672, 330, 12, "#5a6a3a", 0.25))
    S.add(neues_schloss(S, rng, 930, 1450, 664))
    # topiary alleys in perspective
    for i in range(6):
        t = i / 5
        y = 690 + t ** 1.5 * 190
        sz = 0.5 + t * 1.2
        off = 40 + t * 260
        S.add(topiary(rng, 1190 - off - 90 * t, y, sz), topiary(rng, 1190 + off + 90 * t, y, sz))
    S.add(fountain(S, rng, 1190, 810, 1.15))
    # flower beds
    for bx0, bx1, by0, by1 in ((880, 1010, 700, 760), (1370, 1500, 700, 760)):
        S.add(poly([(bx0, by0), (bx1, by0), (bx1 + 30, by1), (bx0 - 30, by1)], "#6a9a48", 0.7))
        S.add(flowers(rng, bx0 - 20, bx1 + 20, by0 + 4, by1 - 2, 40, ["#e8553a", "#ffd23c", "#ff9fb4", "#ffffff"]))
    S.add(tree_round(rng, 1580, 780, 360, fade_pal(GREENS["olive"], "#1f4a30", 0.1)))
    S.add(tree_round(rng, 760, 700, 170, fade_pal(GREENS["olive"], haze, 0.15), shadow=False))
    S.add(tree_line(rng, 60, 700, 690, 130, 190, fade_pal(GREENS["olive"], haze, 0.25), (110, 200), ("r", "r", "p"), shadow=False))
    S.add(grass_tufts(rng, 0, 800, 720, 900, 90, "#4a8a44", 0.5))
    S.add(flowers(rng, 0, 780, 740, 900, 70, ["#fff2a0", "#ffffff", "#ffc4d6"]))
    S.add(bush(rng, 1460, 915, 250, ("#2e6a42", "#4a8c50", "#86c068")))
    S.add(R(0, 0, W, H, S.rad([(0, "#ffd890", 0.22), (1, "#ffd890", 0)], 120, 800, 700)))
    calm_veil(S, "#fffbe8", 0.2)
    vignette(S, "#3a4a22", 0.2)


# ----------------------------------------------------------------------------------------------
# NUERNBERG - crisp autumn morning, Kaiserburg above the old town, Pegnitz
# ----------------------------------------------------------------------------------------------
def battlements(x0, x1, y, w=9, gap=7, h=8):
    d, x = "", x0
    while x + w <= x1:
        d += "M%s %sh%sv%sh%sZ" % (n(x), n(y), n(w), n(-h), n(-w))
        x += w + gap
    return d


def kaiserburg(S, rng, base):
    stone, stl, sh = "#dcc08e", "#f0dcae", "#a8845c"
    roof, roofd = "#b4573f", "#7a3a30"
    out = []
    # curtain wall
    out += [R(1000, base - 62, 440, 62, stone), R(1000, base - 62, 90, 62, stl, 0.4), R(1330, base - 62, 110, 62, sh, 0.45),
            P(battlements(1000, 1440, base - 62), stone), P("".join("M%s %sh3v16h-3Z" % (n(x), n(base - 44)) for x in range(1020, 1430, 34)), "#4a3a3c", 0.7)]
    # Kaiserstallung (right) with big roof
    kr = "M%s %sL%s %sL%s %sL%s %sZ" % (n(1350), n(base - 62), n(1366), n(base - 150), n(1444), n(base - 150), n(1458), n(base - 62))
    out += [R(1356, base - 100, 96, 40, "#e8d2a2"), P(kr, roof), tiles(S, kr, 1350, base - 150, 1458, base - 62, 6, roofd, 0.5, 1.3, "8 2"),
            R(1366, base - 154, 78, 5, "#d98a60")]
    for dx in (1380, 1420):
        out += [R(dx - 8, base - 118, 16, 16, "#e8d2a2"), poly([(dx - 10, base - 118), (dx, base - 132), (dx + 10, base - 118)], roofd), R(dx - 3, base - 114, 6, 10, "#4a3a4c", 0.8)]
    # Palas, half-timbered gable
    out += [R(1148, base - 110, 116, 48, "#ecd8ac"), R(1148, base - 150, 116, 48, "#ecd8ac")]
    pr = "M%s %sL%s %sL%s %sZ" % (n(1140), n(base - 150), n(1206), n(base - 236), n(1272), n(base - 150))
    out += [P(pr, roof), tiles(S, pr, 1140, base - 236, 1272, base - 150, 6, roofd, 0.5, 1.3, "8 2"),
            S_("M1148 %dV%dM1206 %dV%dM1264 %dV%dM1148 %dh116M1148 %dh116" % (base - 62, base - 150, base - 62, base - 150, base - 62, base - 150, base - 110, base - 130), "#6a3a30", 2.4, 0.85),
            window_grid(1160, base - 100, 5, 1, 10, 20, 21, 0, "#4a3a4c", 0.8), window_grid(1160, base - 142, 5, 1, 10, 20, 21, 0, "#4a3a4c", 0.8),
            R(1264, base - 150, 8, 88, sh, 0.35)]
    # Sinwell round tower (left) and pentagonal tower
    out += [R(1032, base - 190, 54, 190, stone), R(1032, base - 190, 14, 190, stl, 0.45), R(1066, base - 190, 20, 190, sh, 0.5),
            R(1028, base - 196, 62, 8, "#c4a478"), pointed_windows(1052, base - 170, 1, 1, 12, 34, 0, 0, "#4a3a4c", 0.8),
            poly([(1024, base - 196), (1059, base - 286), (1094, base - 196)], roof), poly([(1059, base - 286), (1024, base - 196), (1048, base - 196)], "#ffc88a", 0.28),
            R(1058, base - 306, 2, 22, "#d9b85a")]
    out += [R(1300, base - 160, 46, 160, stone), R(1300, base - 160, 12, 160, stl, 0.4), R(1328, base - 160, 18, 160, sh, 0.5),
            R(1296, base - 166, 54, 8, "#c4a478"), pointed_windows(1316, base - 140, 1, 1, 12, 30, 0, 0, "#4a3a4c", 0.8),
            P("M1292 %dC1296 %d 1316 %d 1323 %dC1330 %d 1350 %d 1354 %dZ" % (base - 166, base - 190, base - 244, base - 262, base - 244, base - 190, base - 166), roofd),
            P("M1292 %dC1296 %d 1316 %d 1323 %dL1323 %dZ" % (base - 166, base - 190, base - 244, base - 262, base - 166), "#c8643f", 0.45),
            R(1322, base - 284, 2, 24, "#d9b85a")]
    return G(out)


def rock_castle_hill(S, rng, base_y):
    """Sandstone rock under the castle, as one jagged polygon with strata."""
    top = [(810, base_y), (890, 520), (950, 470), (985, 420), (1005, 372), (1050, 364), (1440, 364), (1465, 395), (1500, 450), (1545, 520), (1600, 590), (1650, base_y)]
    pts = [(x + rng.uniform(-8, 8), y + rng.uniform(-8, 8)) if 0 < i < len(top) - 1 else (x, y) for i, (x, y) in enumerate(top)]
    d = smooth(pts) + "Z"
    out = [P(d, S.lin([(0, "#e8bd84"), (0.55, "#c9935f"), (1, "#8f6048")], 830, 0, 1640, 0))]
    cid = S.clip(d)
    strata = ""
    for k in range(12):
        y = 380 + k * 22 + rng.uniform(-5, 5)
        strata += smooth([(x, y + rng.uniform(-6, 6) + math.sin(x / 80 + k) * 5) for x in range(800, 1670, 90)])
    cracks = "".join("M%s %sl%s %s" % (n(x), n(rng.uniform(380, 480)), n(rng.uniform(-6, 6)), n(rng.uniform(40, 100))) for x in range(1020, 1460, 34))
    out.append(G([S_(strata, "#7a4a38", 1.6, 0.22), S_(cracks, "#6a3e30", 1.3, 0.2)], 'clip-path="%s"' % cid))
    return G(out)


@scene("nuernberg", 909)
def scene_nuernberg(S, rng):
    haze = "#f6e6c0"
    sky(S, [(0, "#66aed6"), (0.4, "#aedcdc"), (0.78, "#fbe4b2"), (1, "#fff0c0")], 640)
    sun(S, 300, 420, 34, core="#fffbe4", halo="#ffd890", o=0.95)
    rays(S, 300, 420, -75, -5, 9, 1100, "#fff0c0", 0.09, rng)
    streaks(S, rng, 200, 440, 7, "#ffffff", 0.45, wmin=260, wmax=600)
    cloud(S, rng, 560, 170, 1.4, "#fffaf0", "#bcd4dc", "#ffffff", bounce="#ffe2a8")
    cloud(S, rng, 1250, 90, 1.0, "#fffaf0", "#b8d2dc", bounce="#ffe2a8")
    cloud(S, rng, 1520, 220, 0.8, "#fff6e8", "#bcd4dc", bounce="#ffe2a8")
    cloud(S, rng, 100, 300, 0.9, "#fff6e8", "#c0d8dc", bounce="#ffe2a8", o=0.9)
    birds(S, rng, [(800, 260, 1.0), (840, 280, 0.8), (890, 250, 0.8), (1200, 150, 0.8)], "#5a4636")
    S.add(skyline_blocks(rng, -20, 900, 640, 10, 40, "#d5cfae", 24, 60, 0.9))
    S.add(ridge(rng, 625, [(12, 700), (5, 220)], "#c3c98e", bottom=720))
    S.add(far_trees(rng, -20, 900, 640, 30, 54, "#c9a35a", "#e0bd70"))
    S.add(far_trees(rng, 1560, W + 20, 640, 30, 54, "#c9a35a", "#e0bd70"))
    S.add(R(0, 560, W, 90, S.vlin([(0, haze, 0), (1, haze, 0.5)], 560, 650)))
    # bank group (mirrored): rock, castle, houses, wall
    lm = [rock_castle_hill(S, rng, 640)]
    lm.append(kaiserburg(S, rng, 362))
    # tree tufts on the rock
    lm.append(tree_far(1470, 420, 46, "#b4742f", "#e0a448") + tree_far(1500, 495, 50, "#a8662c", "#d9993e") + tree_far(1005, 450, 44, "#b4742f", "#e0a448") + tree_far(960, 520, 54, "#c47c34", "#e8ae50"))
    # old town rows climbing the slope
    plasters = ["#f2dcba", "#ecc9a2", "#e8d6b0", "#f0cfb6", "#dcdcb8", "#f4e2c2"]
    roofs = ["#b4573f", "#a24c3a", "#8a4a40", "#9a5a4a", "#6f5a5e"]
    for r, (yy, ht, hmin, hmax, xstart) in enumerate(((572, 0.28, 40, 58, 900), (612, 0.18, 46, 66, 860), (652, 0.08, 54, 76, 820), (700, 0.0, 60, 84, 780))):
        x = xstart + rng.uniform(-10, 10)
        while x < 1560:
            w = rng.uniform(56, 84)
            lm.append(house(S, rng, x, yy, w, rng.uniform(hmin, hmax), rng.choice(plasters), rng.choice(roofs), rng.choice(["#6a4a3c", "#3f6a5a", "#7a3a30"]),
                            rh=w * rng.uniform(0.62, 0.8), haze=haze, ht=ht, lit=0.1, tb="#6a3a30" if rng.random() < 0.6 else None,
                            simple=r < 3, flowers_=r == 3))
            x += w + rng.uniform(-2, 8)
    # city wall and round tower at the right bank
    lm += [R(1380, 650, 230, 56, "#d9bb8c"), R(1380, 650, 40, 56, "#f0dcae", 0.4), P(battlements(1380, 1610, 650), "#d9bb8c"),
           R(1490, 560, 62, 146, "#d4b484"), R(1490, 560, 18, 146, "#f0dcae", 0.4), R(1532, 560, 20, 146, "#9a7a58", 0.5), R(1484, 554, 74, 8, "#bc9c6e"),
           P(battlements(1484, 1558, 554, 9, 5, 7), "#bc9c6e"), poly([(1486, 548), (1521, 480), (1556, 548)], "#8a3f34"), poly([(1521, 480), (1486, 548), (1506, 548)], "#c8643f", 0.45),
           window_grid(1512, 590, 1, 2, 9, 22, 0, 50, "#4a3a3c", 0.8)]
    lm.append(R(780, 700, 840, 8, "#9a8a78", 0.9))
    S.add(R(0, 705, W, 195, S.vlin([(0, "#a8d6cc"), (0.4, "#5a9aa2"), (1, "#2f5f78")], 705, 900)))
    S.add(G(lm, 'id="lm"'))
    reflect(S, "lm", 705, 900, "#4a8a96", 0.5, 30, rng)
    ripple = "".join("M%s %sh%s" % (n(rng.uniform(0, W)), n(712 + (rng.random() ** 1.3) * 180), n(rng.uniform(30, 110))) for _ in range(70))
    S.add(S_(ripple, "#fff0c8", 2.2, 0.35, ' stroke-linecap="round"'))
    # little stone bridge (soft, left of the old town)
    S.add(P("M470 705V692Q470 680 490 680H850Q870 680 870 692V705Z", "#cdb090", 0.9))
    S.add(P("M520 705Q520 668 600 668Q680 668 680 705Z", "#8ec0c4"), P("M690 705Q690 674 760 674Q830 674 830 705Z", "#8ec0c4"))
    S.add(R(470, 676, 400, 6, "#e6d0b0"), R(470, 705, 400, 3, "#6a8a8a", 0.5))
    # falling leaves on the water and in the air
    leaves = []
    for _ in range(46):
        leaves.append(E(rng.uniform(0, W), rng.uniform(300, 880), rng.uniform(3, 5.5), rng.uniform(1.6, 2.6), rng.choice(["#e8892e", "#d9622f", "#f2b844", "#c4472c"]), 0.85))
    S.add(G(leaves))
    # bank, reeds, autumn trees
    S.add(P("M0 850Q300 828 640 846T1250 852T1600 836V900H0Z", S.vlin([(0, "#8e9a52"), (1, "#5a6a3a")], 828, 900)))
    reeds = ""
    for _ in range(46):
        x, y = rng.uniform(0, 520), rng.uniform(850, 900)
        hgt = rng.uniform(40, 90)
        reeds += "M%s %sQ%s %s %s %s" % (n(x), n(y), n(x + rng.uniform(-10, 10)), n(y - hgt * 0.6), n(x + rng.uniform(-24, 24)), n(y - hgt))
    S.add(S_(reeds, "#6f8a3c", 2, 0.6, ' stroke-linecap="round"'))
    pal = GREENS["autumn"]
    S.add(tree_round(rng, 1450, 905, 280, fade_pal(pal, "#a8421e", 0.0)))
    S.add(tree_round(rng, 1565, 915, 420, ("#8a3a1c", "#c4561e", "#e88a2e", "#ffd060")))
    S.add(tree_round(rng, 1330, 915, 150, ("#8a5a1c", "#c4882a", "#e8b440", "#fff0a0")))
    S.add(tree_round(rng, 70, 905, 200, fade_pal(pal, haze, 0.2)))
    S.add(bush(rng, 1220, 915, 200, ("#8a4a1c", "#c4701e", "#e8a43a")))
    calm_veil(S, "#fff4dc", 0.2)
    vignette(S, "#4a2a1a", 0.22)


# ----------------------------------------------------------------------------------------------
# HEIDELBERG - blue hour, castle ruin, Old Bridge over the Neckar
# ----------------------------------------------------------------------------------------------
def heidelberg_castle(S, rng, haze):
    sand, sandl, sandd = "#c46a4b", "#e8895a", "#8e4338"
    glow_c = "#ffb070"
    out = []
    # terrace + retaining wall with buttress arches
    out += [R(990, 478, 440, 70, sandd), R(990, 478, 440, 6, sand)]
    out.append(P("".join("M%s 548V516Q%s 492 %s 516V548Z" % (n(1004 + k * 52), n(1004 + k * 52 + 22), n(1004 + k * 52 + 44)) for k in range(8)), "#4a2a34", 0.85))
    # Friedrichsbau (right) with steep roof
    fr = "M1346 380L1366 300L1412 300L1432 380Z"
    out += [R(1350, 380, 78, 100, sand), R(1350, 380, 22, 100, sandl, 0.5), R(1404, 380, 24, 100, sandd, 0.5), P(fr, "#a24c3a"),
            tiles(S, fr, 1346, 300, 1432, 380, 6, "#6a2a2c", 0.5, 1.3, "8 2"), pointed_windows(1362, 398, 3, 2, 12, 26, 20, 36, "#33222c", 0.85),
            poly([(1380, 300), (1389, 270), (1398, 300)], "#7a3a30")]
    # Ottheinrichsbau ruin facade
    top = [(1130, 470), (1130, 334), (1166, 324), (1200, 340), (1236, 330), (1262, 352), (1290, 346), (1290, 470)]
    out += [poly(top, sand), R(1130, 330, 40, 140, sandl, 0.4), R(1262, 360, 28, 110, sandd, 0.5)]
    for fl, y in enumerate((356, 398, 440)):
        out.append(R(1130, y - 4, 160, 4, sandd, 0.55))
    out.append(window_grid(1142, 352, 4, 1, 16, 34, 36, 0, "#2a1c2c", 0.9, arch=True))
    out.append(window_grid(1142, 394, 4, 1, 16, 34, 36, 0, "#2a1c2c", 0.9, arch=True))
    out.append(window_grid(1142, 436, 4, 1, 16, 30, 36, 0, "#2a1c2c", 0.9, arch=True))
    out.append(P("M1150 394h8v10h-8ZM1222 352h8v10h-8ZM1186 436h8v10h-8Z", "#ffcf7a", 0.8))
    out.append(poly([(1134, 336), (1148, 308), (1160, 330)], sand))
    out.append(poly([(1236, 332), (1250, 312), (1262, 350)], sandd))
    # blown-up round tower: right half sheared off
    out += [P("M1024 478V372L1048 352L1066 352L1096 396L1096 478Z", sand), P("M1024 478V372L1040 360V478Z", sandl, 0.5),
            P("M1066 352L1096 396V478H1070Z", sandd, 0.7), poly([(1066, 352), (1096, 396), (1090, 400), (1060, 360)], "#4a2a34", 0.5),
            window_grid(1050, 390, 1, 1, 10, 26, 0, 0, "#2a1c2c", 0.85, arch=True), R(1020, 474, 80, 7, sandd)]
    # octagonal bell tower with slate cap
    out += [R(1296, 392, 44, 90, sand), R(1296, 392, 12, 90, sandl, 0.5), R(1322, 392, 18, 90, sandd, 0.5), R(1292, 388, 52, 8, sandd),
            pointed_windows(1310, 408, 1, 1, 14, 34, 0, 0, "#2a1c2c", 0.85), poly([(1290, 388), (1318, 322), (1346, 388)], "#5a6a8e"),
            poly([(1318, 322), (1290, 388), (1306, 388)], "#9aa6c4", 0.4), R(1317, 306, 2, 18, "#d9b85a")]
    out.append(C(1230, 420, 220, S.rad([(0, glow_c, 0.4), (1, glow_c, 0)], 1230, 420, 220), 1))
    return G(out)


@scene("heidelberg", 1010)
def scene_heidelberg(S, rng):
    haze = "#9a7aa8"
    sky(S, [(0, "#1c3568"), (0.3, "#3d5a98"), (0.58, "#a8809c"), (0.82, "#f2a48a"), (1, "#ffcf94")], 620)
    glow(S, 380, 600, 380, "#ffb878", 0.55)
    sun(S, 380, 618, 26, core="#fff0c8", halo="#ffb070", o=0.9)
    stars = "".join("M%s %sh2v2h-2Z" % (n(rng.uniform(0, W)), n(rng.uniform(0, 230))) for _ in range(46))
    S.add(P(stars, "#fff6e0", 0.7))
    S.add(C(280, 120, 20, "#fff6dc", 0.95), C(290, 114, 18, S.vlin([(0, "#1f3a70"), (1, "#2c4a84")], 90, 150), 1))
    streaks(S, rng, 280, 470, 6, "#f4b4a0", 0.4, wmin=260, wmax=600)
    cloud(S, rng, 640, 190, 1.3, "#d49ab0", "#6a5a9a", "#f6c0b4", bounce="#ffb08a", o=0.9)
    cloud(S, rng, 1180, 100, 1.0, "#c890b0", "#5c5090", "#f4b4b0", bounce="#ffa88a", o=0.9)
    cloud(S, rng, 120, 330, 0.95, "#e0a4ac", "#7a609c", "#f8c8b4", bounce="#ffb890", o=0.9)
    cloud(S, rng, 1520, 250, 0.8, "#c890b0", "#5c5090", bounce="#ffa88a", o=0.85)
    # far and mid hills
    S.add(ridge(rng, 400, [(30, 900), (14, 300), (6, 120)], "#7c74a8", bottom=700))
    S.add(R(0, 330, W, 200, S.vlin([(0, "#c08aa8", 0), (1, "#d89aa8", 0.6)], 330, 530)))
    S.add(ridge(rng, 470, [(24, 800), (10, 240), (5, 100)], "#4c5e8c", bottom=700))
    S.add(far_trees(rng, -20, 900, 520, 30, 50, "#3c5280", "#566c98", step=(18, 30)))
    S.add(R(0, 430, W, 220, S.vlin([(0, "#d8949e", 0), (1, "#e8a098", 0.55)], 430, 650)))
    # the castle hill (right) with forest
    hill = [(760, 650), (860, 560), (960, 470), (1060, 400), (1180, 330), (1300, 262), (1420, 214), (1520, 190), (1620, 176), (1640, 650)]
    hd = smooth(hill) + "Z"
    S.add(P(hd, S.lin([(0, "#43665e"), (0.5, "#2a4a4a"), (1, "#1c3440")], 760, 0, 1640, 0)))
    forest = []
    for i in range(70):
        x = rng.uniform(780, 1620)
        yy = ridge_y(hill, x)
        y = rng.uniform(yy + 12, 640)
        if 960 < x < 1450 and 300 < y < 550:
            continue
        s = 30 + (y - yy) * 0.2
        col = rng.choice(["#2c4c46", "#33564c", "#234038"])
        forest.append((y, tree_far(x, y, s, col, "#4a7058")))
    forest.sort(key=lambda t: t[0])
    S.add("".join(f for _, f in forest))
    S.add(C(1230, 420, 260, S.rad([(0, "#ffb070", 0.14), (1, "#ffb070", 0)], 1230, 420, 260), 1))
    S.add(heidelberg_castle(S, rng, haze))
    S.add(tree_line(rng, 940, 1010, 560, 40, 60, ("#1c3a36", "#2c4c46", "#3f6652", "#6a8a64"), (24, 34), ("c", "r"), shadow=False))
    S.add(R(0, 500, W, 160, S.vlin([(0, "#c08aa8", 0), (1, "#d89aa8", 0.5)], 500, 660)))
    # town + bridge group (mirrored)
    lm = [R(520, 646, 1100, 14, "#4a3858")]
    x = 1000
    while x < 1620:
        w = rng.uniform(46, 70)
        lm.append(house(S, rng, x, 650, w, rng.uniform(44, 76), rng.choice(["#e8c8a8", "#e0b898", "#d8c0a4"]), rng.choice(["#a0483c", "#8a4040", "#6a4a5a"]),
                        "#6a5a6a", rh=w * rng.uniform(0.62, 0.8), haze=haze, ht=0.2, lit=0.55, flowers_=False, simple=True))
        x += w + rng.uniform(0, 4)
    # Heiliggeistkirche
    lm.append(G([R(1150, 566, 150, 84, "#c8a890"), poly([(1142, 566), (1160, 520), (1290, 520), (1308, 566)], "#8a4a46"),
                 R(1236, 440, 52, 126, "#c8a890"), R(1270, 440, 18, 126, "#8a7080", 0.5), pointed_windows(1252, 462, 1, 2, 14, 32, 0, 48, "#33222c", 0.85),
                 onion(1262, 440, 62, 54, "#5a7a82", "#9ac0c4"), R(1257, 392, 10, 14, "#c8a890"), onion(1262, 392, 22, 36, "#5a7a82", "#9ac0c4")],
                'transform="translate(-290 0)"'))
    # Alte Bruecke: arches, parapet, gate towers
    bs = "#b8735a"
    lm += [R(560, 626, 880, 32, bs), R(560, 616, 880, 10, "#d89a78"), R(560, 626, 880, 4, "#7a4a44", 0.6)]
    arches = ""
    for k in range(8):
        ax = 568 + k * 108
        arches += "M%s 658V648Q%s 612 %s 648V658Z" % (n(ax), n(ax + 46), n(ax + 92))
        lm.append(poly([(ax + 92, 658), (ax + 98, 640), (ax + 104, 658)], "#8a5048", 0.8))
    lm.append(P(arches, "#4a3a66"))
    lm += [R(1396, 520, 46, 136, "#c07860"), R(1396, 520, 14, 136, "#e8a07a", 0.5), R(1450, 520, 46, 136, "#a8624e"), R(1396, 586, 100, 70, "#b66e58"),
           P("M1424 658V620Q1446 596 1468 620V658Z", "#3a2a4a"), window_grid(1410, 540, 1, 1, 12, 24, 0, 0, "#ffcf7a", 0.9, arch=True),
           window_grid(1464, 540, 1, 1, 12, 24, 0, 0, "#ffcf7a", 0.9, arch=True),
           onion(1419, 520, 56, 58, "#5a7a82", "#9ac0c4"), onion(1473, 520, 56, 58, "#5a7a82", "#9ac0c4"),
           R(1414, 456, 10, 8, "#b66e58"), R(1468, 456, 10, 8, "#b66e58")]
    S.add(R(0, 656, W, 244, S.vlin([(0, "#f09a86"), (0.3, "#8a62a0"), (1, "#1e3066")], 656, 900)))
    S.add(G(lm, 'id="lm"'))
    reflect(S, "lm", 658, 900, "#3a4a86", 0.5, 34, rng)
    # warm lamp reflections + bridge lamps
    lamps = [572 + k * 108 for k in range(9)]
    for lx in lamps:
        S.add(C(lx, 612, 10, S.rad([(0, "#ffd890", 0.9), (1, "#ffd890", 0)], lx, 612, 10), 1), C(lx, 612, 2.2, "#fff0c0"))
    streak = "".join("M%s %sV%s" % (n(lx + rng.uniform(-3, 3)), n(668 + rng.uniform(0, 8)), n(668 + rng.uniform(40, 100))) for lx in lamps for _ in range(2))
    S.add(S_(streak, "#ffcf80", 3, 0.35, ' stroke-linecap="round" stroke-dasharray="14 7"'))
    ripple = "".join("M%s %sh%s" % (n(rng.uniform(0, W)), n(670 + (rng.random() ** 1.3) * 220), n(rng.uniform(30, 110))) for _ in range(60))
    S.add(S_(ripple, "#f6c4a8", 2.2, 0.28, ' stroke-linecap="round"'))
    # boat with lantern
    bx, by = 760, 790
    S.add(poly([(bx - 50, by - 8), (bx + 50, by - 8), (bx + 36, by + 8), (bx - 36, by + 8)], "#2a2442"), R(bx - 50, by - 9, 100, 3, "#a8604a"),
          S_("M%s %sV%s" % (n(bx + 24), n(by - 9), n(by - 40)), "#2a2442", 2), C(bx + 24, by - 42, 12, S.rad([(0, "#ffd890", 0.9), (1, "#ffd890", 0)], bx + 24, by - 42, 14), 1),
          C(bx + 24, by - 42, 3, "#fff0c0"), E(bx, by + 16, 60, 4, "#ffd890", 0.2))
    # near bank, silhouette trees, lantern
    S.add(P("M0 852Q320 828 700 848T1300 856T1600 840V900H0Z", S.vlin([(0, "#2a3a62"), (1, "#18224a")], 830, 900)))
    S.add(grass_tufts(rng, 0, 700, 860, 900, 30, "#4a6a8a", 0.4))
    dk = ("#14203a", "#1c2c4c", "#2a4060", "#4a6a7a")
    S.add(tree_round(rng, 1540, 915, 380, dk), tree_round(rng, 1410, 925, 220, dk))
    S.add(tree_round(rng, 60, 910, 190, ("#18264a", "#243658", "#34506e", "#587888")))
    lx = 1300
    glow(S, lx, 760, 120, "#ffc880", 0.5)
    S.add(R(lx - 2.5, 770, 5, 90, "#141e38"), R(lx - 11, 756, 22, 18, "#141e38"), R(lx - 7, 759, 14, 12, "#ffe0a0"), poly([(lx - 14, 756), (lx, 744), (lx + 14, 756)], "#141e38"))
    flies = [(rng.uniform(900, 1300), rng.uniform(700, 860)) for _ in range(14)]
    S.add("".join(C(fx, fy, 6, S.rad([(0, "#ffe9a0", 0.9), (1, "#ffe9a0", 0)], fx, fy, 6), 1) + C(fx, fy, 1.4, "#fff6c8") for fx, fy in flies))
    calm_veil(S, "#c8b0d8", 0.12)
    vignette(S, "#101830", 0.35)


# __SCENES__


def write_all(only=None):
    sizes = {}
    for slug, (fn, seed) in SCENES.items():
        if only and slug not in only:
            continue
        S = Svg()
        fn(S, random.Random(seed))
        sizes[slug] = save_scene(slug, S)
    return sizes


# ----------------------------------------------------------------------------------------------
# TRAVEL MAP - stylised painted Germany (equirectangular, cos(lat) corrected)
# ----------------------------------------------------------------------------------------------
MW, MH = 1000, 1250
LON0, LON1, LAT0, LAT1 = 5.9, 15.0, 47.3, 55.1
COS0 = math.cos(math.radians(51.2))
MS = 150.0  # px per degree of latitude
MOX = (MW - (LON1 - LON0) * COS0 * MS) / 2
MOY = (MH - (LAT1 - LAT0) * MS) / 2

CITIES = {
    "berlin": (13.405, 52.52), "muenchen": (11.582, 48.135), "hamburg": (9.994, 53.551), "koeln": (6.96, 50.938),
    "frankfurt": (8.682, 50.11), "dresden": (13.738, 51.05), "leipzig": (12.373, 51.34), "stuttgart": (9.18, 48.775),
    "nuernberg": (11.077, 49.452), "heidelberg": (8.694, 49.399),
}
ROUTE = ["berlin", "muenchen", "hamburg", "koeln", "frankfurt", "dresden", "leipzig", "stuttgart", "nuernberg", "heidelberg"]

# (lon, lat), clockwise. Baltic coast, east/south/west land border, North Sea coast, Danish border.
BALTIC_COAST = [(9.78, 54.83), (9.95, 54.62), (10.02, 54.50), (10.17, 54.42), (10.40, 54.43), (10.65, 54.36), (10.98, 54.37), (10.95, 54.20),
                (10.82, 54.08), (10.87, 53.96), (11.10, 54.00), (11.40, 53.97), (11.46, 53.90), (11.74, 54.15), (12.09, 54.18), (12.35, 54.30),
                (12.60, 54.40), (12.90, 54.45), (13.05, 54.40), (13.10, 54.31), (13.40, 54.20), (13.62, 54.16), (13.95, 54.08), (14.25, 53.93)]
LAND_BORDER = [(14.12, 53.75), (14.30, 53.55), (14.30, 53.35), (14.38, 53.20), (14.28, 53.05), (14.14, 52.85), (14.40, 52.70), (14.66, 52.58),
               (14.56, 52.35), (14.66, 52.15), (14.72, 51.95), (14.63, 51.74), (14.72, 51.55), (14.95, 51.37), (14.99, 51.15), (14.81, 50.90),
               (14.60, 50.93), (14.40, 50.98), (14.23, 50.89), (13.95, 50.82), (13.75, 50.73), (13.35, 50.66), (13.00, 50.45), (12.70, 50.42),
               (12.47, 50.36), (12.30, 50.22), (12.15, 50.20), (12.30, 50.00), (12.45, 49.80), (12.50, 49.65), (12.85, 49.30), (13.20, 49.12),
               (13.70, 48.85), (13.84, 48.77), (13.46, 48.56), (13.43, 48.40), (13.20, 48.30), (13.03, 48.26), (12.83, 48.17), (12.76, 48.06),
               (12.93, 47.94), (12.98, 47.83), (12.88, 47.70), (13.10, 47.62), (12.95, 47.55), (12.75, 47.68), (12.45, 47.68), (12.20, 47.64),
               (11.90, 47.60), (11.65, 47.58), (11.30, 47.50), (11.25, 47.40), (10.98, 47.40), (10.70, 47.55), (10.45, 47.52), (10.35, 47.30),
               (10.18, 47.28), (10.00, 47.40), (9.85, 47.50), (9.68, 47.54), (9.48, 47.65), (9.27, 47.69), (9.17, 47.66), (8.98, 47.66),
               (8.70, 47.69), (8.60, 47.66), (8.45, 47.60), (8.22, 47.62), (8.00, 47.56), (7.80, 47.56), (7.59, 47.59), (7.55, 47.70),
               (7.52, 47.88), (7.58, 48.03), (7.70, 48.25), (7.80, 48.55), (8.00, 48.80), (8.20, 48.98), (7.95, 49.05), (7.60, 49.17),
               (7.35, 49.20), (7.00, 49.20), (6.75, 49.30), (6.52, 49.45), (6.37, 49.47), (6.38, 49.60), (6.45, 49.72), (6.50, 49.80),
               (6.30, 49.88), (6.15, 50.00), (6.10, 50.12), (6.20, 50.28), (6.35, 50.35), (6.40, 50.45), (6.30, 50.55), (6.20, 50.62),
               (6.03, 50.75), (6.02, 50.90), (5.95, 51.00), (5.87, 51.05), (6.05, 51.18), (6.15, 51.33), (6.00, 51.45), (6.20, 51.50),
               (5.95, 51.78), (6.15, 51.84), (6.45, 51.85), (6.75, 51.92), (6.90, 52.05), (7.05, 52.22), (7.05, 52.40), (7.05, 52.64),
               (7.05, 52.85), (7.19, 53.00), (7.20, 53.19)]
NORTH_COAST = [(7.20, 53.33), (7.08, 53.48), (7.25, 53.64), (7.60, 53.70), (7.95, 53.72), (8.15, 53.62), (8.10, 53.52), (8.22, 53.44),
               (8.40, 53.48), (8.45, 53.62), (8.58, 53.56), (8.55, 53.72), (8.72, 53.87), (8.88, 53.98), (8.85, 54.12), (8.62, 54.25),
               (8.60, 54.35), (8.90, 54.38), (9.05, 54.48), (8.85, 54.62), (8.65, 54.88)]
DANISH_BORDER = [(8.95, 54.89), (9.30, 54.88), (9.50, 54.80)]
RHINE = [(9.17, 47.66), (8.70, 47.69), (8.45, 47.60), (7.95, 47.55), (7.59, 47.59), (7.62, 47.80), (7.58, 48.03), (7.75, 48.35), (7.82, 48.58),
         (8.05, 48.85), (8.30, 49.05), (8.43, 49.32), (8.47, 49.49), (8.35, 49.80), (8.27, 50.00), (7.93, 50.02), (7.60, 50.36), (7.10, 50.73),
         (6.96, 50.94), (6.77, 51.23), (6.75, 51.43), (6.62, 51.65), (6.20, 51.83), (5.90, 51.90)]
ELBE = [(14.23, 50.89), (13.74, 51.05), (13.48, 51.16), (13.29, 51.31), (13.00, 51.56), (12.65, 51.87), (12.25, 51.84), (11.64, 52.12), (11.98, 52.54),
        (11.75, 53.00), (11.25, 53.14), (10.55, 53.37), (9.99, 53.55), (9.40, 53.78), (8.85, 53.95)]
MAIN = [(8.27, 50.00), (8.68, 50.11), (9.15, 49.97), (9.26, 49.70), (9.50, 49.76), (9.93, 49.79), (10.23, 50.05), (10.89, 49.89), (11.45, 50.10)]
NECKAR = [(8.47, 49.49), (8.69, 49.40), (9.00, 49.35), (9.22, 49.14), (9.22, 48.90), (9.25, 48.75), (9.05, 48.52), (8.63, 48.17), (8.50, 48.07)]
DANUBE = [(8.50, 47.95), (8.82, 47.98), (9.21, 48.09), (9.73, 48.28), (9.99, 48.40), (10.28, 48.45), (10.78, 48.72), (11.18, 48.73), (11.42, 48.76),
          (12.10, 49.02), (12.57, 48.88), (12.96, 48.83), (13.46, 48.57)]
FOREST_CLUSTERS = [(8.2, 48.35, 0.30, 0.55, 46), (13.1, 49.05, 0.45, 0.42, 40), (10.6, 51.72, 0.38, 0.14, 30), (10.8, 50.62, 0.45, 0.12, 24),
                   (6.8, 50.28, 0.35, 0.18, 22), (12.9, 50.45, 0.40, 0.12, 20), (9.0, 49.62, 0.22, 0.28, 18)]
TERRAIN_DARK = [(8.2, 51.2, 0.7, 0.4), (10.6, 51.7, 0.5, 0.25), (10.8, 50.6, 0.7, 0.2), (13.0, 50.5, 0.7, 0.2), (9.9, 50.5, 0.4, 0.3),
                (8.2, 48.3, 0.5, 0.8), (9.6, 48.4, 0.8, 0.3), (13.1, 49.0, 0.6, 0.6), (6.8, 50.3, 0.7, 0.3), (7.5, 49.9, 0.7, 0.3),
                (12.0, 50.1, 0.5, 0.3), (9.0, 49.6, 0.4, 0.4)]
TERRAIN_LIGHT = [(7.6, 52.0, 0.9, 0.4), (10.0, 52.8, 1.4, 0.4), (12.2, 53.1, 1.2, 0.35), (8.4, 50.0, 0.5, 0.25), (8.2, 49.0, 0.35, 0.6),
                 (14.0, 51.6, 0.6, 0.35), (12.0, 52.0, 0.9, 0.3), (11.0, 54.0, 0.7, 0.25)]


def mproj(lon, lat):
    return MOX + (lon - LON0) * COS0 * MS, MOY + (LAT1 - lat) * MS


def mpts(seq):
    return [mproj(lo, la) for lo, la in seq]


def in_poly(x, y, poly_):
    inside = False
    j = len(poly_) - 1
    for i in range(len(poly_)):
        xi, yi = poly_[i]
        xj, yj = poly_[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-9) + xi:
            inside = not inside
        j = i
    return inside


def mini_pines(rng, cx, cy, rx, ry, count, c_dark, c_light):
    items = []
    for _ in range(count):
        a, r = rng.uniform(0, TAU), math.sqrt(rng.random())
        items.append((cy + math.sin(a) * r * ry, cx + math.cos(a) * r * rx, rng.uniform(15, 23)))
    items.sort()
    dk, lt = "", ""
    for y, x, h in items:
        for i in range(3):
            top = y - h + i * h * 0.3
            bot = top + h * 0.45
            hw = h * (0.2 + 0.08 * i)
            dk += "M%s %sL%s %sL%s %sZ" % (n(x), n(top), n(x + hw), n(bot), n(x - hw), n(bot))
            lt += "M%s %sL%s %sL%s %sZ" % (n(x), n(top), n(x), n(bot), n(x - hw), n(bot))
        dk += "M%s %sh2v4h-2Z" % (n(x - 1), n(y - h * 0.1))
    return P(dk, c_dark) + P(lt, c_light, 0.85)


def compass_rose(cx, cy, r):
    out = [C(cx, cy, r * 1.04, "#f8efcf", 0.8), C(cx, cy, r, "none").replace('fill="none"', 'fill="none" stroke="#7a5a3a" stroke-width="2.4"'),
           C(cx, cy, r * 0.78, "none").replace('fill="none"', 'fill="none" stroke="#9a7a4a" stroke-width="1.2"')]
    ticks = ""
    for k in range(48):
        a = k * TAU / 48
        r0 = r * (0.8 if k % 4 else 0.74)
        ticks += "M%s %sL%s %s" % (n(cx + r0 * math.cos(a)), n(cy + r0 * math.sin(a)), n(cx + r * 0.93 * math.cos(a)), n(cy + r * 0.93 * math.sin(a)))
    out.append(S_(ticks, "#9a7a4a", 1.1, 0.8))
    for k in range(8):
        a = -math.pi / 2 + k * TAU / 8
        main = k % 2 == 0
        L = r * (0.98 if main else 0.62)
        wd = r * (0.17 if main else 0.1)
        dx, dy = math.cos(a), math.sin(a)
        px, py = -dy, dx
        tip = (cx + dx * L, cy + dy * L)
        bl = (cx + dx * r * 0.2 + px * wd, cy + dy * r * 0.2 + py * wd)
        br = (cx + dx * r * 0.2 - px * wd, cy + dy * r * 0.2 - py * wd)
        ctr = (cx, cy)
        north = k == 0
        c1 = "#b83c34" if north else ("#2f3f6a" if main else "#7a5a3a")
        c2 = "#e88a78" if north else ("#9ab0d6" if main else "#d8bf8a")
        out.append(poly([tip, bl, ctr], c1))
        out.append(poly([tip, br, ctr], c2))
    out.append(C(cx, cy, r * 0.09, "#e8c35a"))
    out.append(C(cx, cy, r * 0.09, "none").replace('fill="none"', 'fill="none" stroke="#7a5a3a" stroke-width="1.4"'))
    return G(out)


def sailboat(x, y, s=1.0):
    return G([poly([(x - 14 * s, y), (x + 14 * s, y), (x + 9 * s, y + 6 * s), (x - 9 * s, y + 6 * s)], "#7a4a38"),
              S_("M%s %sV%s" % (n(x), n(y), n(y - 24 * s)), "#5a4030", 1.4 * s),
              poly([(x + 1 * s, y - 23 * s), (x + 1 * s, y - 2 * s), (x + 13 * s, y - 2 * s)], "#fffaf0"),
              poly([(x - 1 * s, y - 20 * s), (x - 1 * s, y - 2 * s), (x - 10 * s, y - 2 * s)], "#f3e6cc"),
              E(x, y + 8 * s, 18 * s, 2.4 * s, "#ffffff", 0.45)])


def build_map():
    rng = random.Random(4242)
    S = Svg(MW, MH)
    ger = mpts(BALTIC_COAST + LAND_BORDER + NORTH_COAST + DANISH_BORDER)
    ger_d = smooth(ger) + "Z"
    gclip = S.clip(ger_d)
    # background: faded neighbouring land
    S.add(R(0, 0, MW, MH, S.vlin([(0, "#e3e4c4"), (0.5, "#dde0bb"), (1, "#d6dab4")], 0, MH)))
    S.defs.append('<radialGradient id="blot"><stop offset="0" stop-color="#ffffff" stop-opacity="0.7"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></radialGradient>')
    S.defs.append('<radialGradient id="blotd"><stop offset="0" stop-color="#5f8a4a" stop-opacity="0.5"/><stop offset="1" stop-color="#5f8a4a" stop-opacity="0"/></radialGradient>')
    S.defs.append('<radialGradient id="blotl"><stop offset="0" stop-color="#f2f6c4" stop-opacity="0.75"/><stop offset="1" stop-color="#f2f6c4" stop-opacity="0"/></radialGradient>')
    for _ in range(16):
        S.add('<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="url(#blot)" opacity="0.5"/>' % (n(rng.uniform(0, MW)), n(rng.uniform(300, MH)), n(rng.uniform(80, 190)), n(rng.uniform(50, 120))))
    # seas
    north_sea = mpts([(8.65, 54.88), (8.58, 55.10), (8.45, 55.37), (5.13, 55.37), (5.13, 53.20), (6.20, 53.40), (6.90, 53.30)] + NORTH_COAST)
    baltic = mpts(BALTIC_COAST + [(14.60, 53.93), (15.10, 54.00), (15.58, 54.18), (15.76, 54.22), (15.76, 55.37), (9.78, 55.37), (9.60, 55.00)])
    sea = S.lin([(0, "#a9dcea"), (0.5, "#86c6e0"), (1, "#6bb0d6")], 0, 0, MW * 0.4, 520)
    S.add(P(smooth(north_sea) + "Z", sea), P(smooth(baltic) + "Z", sea))
    for sp, bd in ((north_sea, 0.0), (baltic, 0.0)):
        waves = ""
        tries = 0
        cnt = 0
        while cnt < 46 and tries < 600:
            tries += 1
            x, y = rng.uniform(0, MW), rng.uniform(0, 330)
            if in_poly(x, y, sp):
                waves += "M%s %sq4 -4 8 0q4 4 8 0" % (n(x), n(y))
                cnt += 1
        S.add(S_(waves, "#ffffff", 1.5, 0.55, ' stroke-linecap="round"'))
    # coast glow (sea side) and Danish / island land
    for coast in (BALTIC_COAST, NORTH_COAST):
        d = smooth(mpts(coast))
        S.add(S_(d, "#d4f0f0", 22, 0.35, ' stroke-linejoin="round"'), S_(d, "#e6f8f4", 11, 0.5, ' stroke-linejoin="round"'))
    land_n = "#e0e2c0"
    for isl, col in (([(9.75, 55.37), (9.95, 55.20), (10.45, 55.30), (10.75, 55.37)], land_n),
                     ([(11.0, 54.75), (11.45, 54.62), (12.0, 54.58), (12.25, 54.72), (11.7, 54.95), (11.15, 54.88)], land_n),
                     ([(11.05, 55.37), (11.5, 55.0), (12.2, 54.98), (12.7, 55.37)], land_n)):
        S.add(P(smooth(mpts(isl)) + "Z", col), P(smooth(mpts(isl)), "none", 1, ' stroke="#f4fbf2" stroke-width="3" stroke-opacity="0.7"'))
    for isl in ([(11.0, 54.42), (11.15, 54.52), (11.32, 54.47), (11.30, 54.40), (11.12, 54.38)],
                [(13.12, 54.46), (13.25, 54.58), (13.43, 54.68), (13.62, 54.60), (13.68, 54.48), (13.72, 54.33), (13.55, 54.27), (13.43, 54.36), (13.33, 54.42), (13.22, 54.35), (13.15, 54.38)],
                [(8.28, 54.77), (8.38, 54.90), (8.42, 55.03), (8.36, 55.02), (8.30, 54.88)], [(8.45, 54.70), (8.58, 54.72), (8.55, 54.65)],
                [(8.62, 54.50), (8.74, 54.52), (8.72, 54.45)], [(7.85, 54.17), (7.93, 54.19), (7.90, 54.16)]):
        S.add(P(smooth(mpts(isl)) + "Z", "#c9de9a"), P(smooth(mpts(isl)) + "Z", "none", 1, ' stroke="#f4fbf2" stroke-width="2.4" stroke-opacity="0.8"'))
    for lo, la, wd in ((6.75, 53.58, 0.22), (7.00, 53.64, 0.12), (7.20, 53.72, 0.28), (7.45, 53.74, 0.22), (7.62, 53.76, 0.18), (7.90, 53.78, 0.16)):
        x, y = mproj(lo, la)
        S.add(E(x, y, wd * COS0 * MS, 5, "#c9de9a"))
    # Germany: land with painted layers
    S.add(S_(ger_d, "#f2f8e2", 16, 0.7, ' stroke-linejoin="round"'))
    S.add(P(ger_d, S.lin([(0, "#d9e8a8"), (0.45, "#c6dc92"), (1, "#b2cf86")], 0, 0, MW * 0.2, MH)))
    layers = []
    for lo, la, rx, ry in TERRAIN_LIGHT:
        x, y = mproj(lo, la)
        layers.append('<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="url(#blotl)"/>' % (n(x), n(y), n(rx * COS0 * MS), n(ry * MS)))
    for lo, la, rx, ry in TERRAIN_DARK:
        x, y = mproj(lo, la)
        layers.append('<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="url(#blotd)"/>' % (n(x), n(y), n(rx * COS0 * MS), n(ry * MS)))
    # rivers
    for pts_, w1, w2 in ((RHINE, 6.4, 2.4), (ELBE, 5.4, 2.0), (DANUBE, 5.4, 2.0), (MAIN, 4.0, 1.5), (NECKAR, 3.6, 1.4)):
        d = smooth(mpts(pts_))
        layers.append(S_(d, "#5fa8d6", w1, 0.95, ' stroke-linecap="round" stroke-linejoin="round"'))
        layers.append(S_(d, "#bfe4f4", w2, 0.9, ' stroke-linecap="round" stroke-linejoin="round"'))
    for lo, la, rx, ry in ((9.38, 47.6, 0.30, 0.06), (12.4, 47.87, 0.07, 0.04), (12.7, 53.4, 0.08, 0.05), (13.0, 52.4, 0.06, 0.03)):
        x, y = mproj(lo, la)
        layers.append(E(x, y, rx * COS0 * MS * 1.5, ry * MS * 1.5, "#8cc8e4"))
    # soft hill mounds in the uplands
    mounds, mounds_hi = "", ""
    for lo, la, rx, ry in TERRAIN_DARK:
        x0_, y0_ = mproj(lo, la)
        for _ in range(9):
            a, r = rng.uniform(0, TAU), math.sqrt(rng.random())
            mx, my = x0_ + math.cos(a) * r * rx * COS0 * MS * 0.9, y0_ + math.sin(a) * r * ry * MS * 0.9
            mounds += "M%s %sq9 -12 18 0Z" % (n(mx), n(my))
            mounds_hi += "M%s %sq5 -9 9 -9" % (n(mx + 1), n(my - 1))
    layers.append(P(mounds, "#8fb36a", 0.8))
    layers.append(S_(mounds_hi, "#e8f2b8", 1.6, 0.8, ' stroke-linecap="round"'))
    # forests
    for lo, la, rx, ry, cnt in FOREST_CLUSTERS:
        x, y = mproj(lo, la)
        layers.append(mini_pines(rng, x, y, rx * COS0 * MS * 1.3, ry * MS * 1.3, cnt, "#2c6a45", "#5a9d5b"))
    S.add(G(layers, 'clip-path="%s"' % gclip))
    # borders (dashed, old-map style) on land sides only
    S.add(S_(smooth(mpts([BALTIC_COAST[-1]] + LAND_BORDER + [NORTH_COAST[0]])), "#a8884e", 2.2, 0.75, ' stroke-dasharray="9 5" stroke-linecap="round" stroke-linejoin="round"'))
    S.add(S_(smooth(mpts(NORTH_COAST + DANISH_BORDER + [BALTIC_COAST[0]])), "#8fb06a", 2.4, 0.9, ' stroke-linejoin="round"'))
    S.add(S_(smooth(mpts(BALTIC_COAST)), "#8fb06a", 2.4, 0.9, ' stroke-linejoin="round"'))
    # Alps: two painted ranges along the south
    far, snow = "#b3bfd8", "#ffffff"
    for x, top, hw in [(-30, 1140, 150), (120, 1120, 170), (290, 1150, 150), (440, 1128, 175), (620, 1146, 160), (790, 1118, 175), (950, 1142, 150)]:
        S.add(mountain(rng, x, top, hw, 1262, far, "#8c9cc2", snow, "#d4d8ea", sd=0.36))
    S.add(R(0, 1120, MW, 140, S.vlin([(0, "#e9ecd2", 0), (1, "#e9ecd2", 0.55)], 1120, 1250)))
    for x, top, hw in [(40, 1190, 130), (230, 1178, 150), (400, 1196, 130), (550, 1180, 150), (720, 1194, 135), (880, 1180, 150)]:
        S.add(mountain(rng, x, top, hw, 1262, "#98ad9e", "#6f8c82", "#fbfaf0", "#cfd8d8", sd=0.3))
    S.add(mini_pines(rng, 150, 1228, 140, 14, 18, "#2c6a45", "#5a9d5b"), mini_pines(rng, 640, 1230, 220, 12, 22, "#2c6a45", "#5a9d5b"))
    # ships, clouds, compass
    for sx, sy, ss in ((120, 160, 1.1), (330, 60, 0.9), (610, 210, 0.9), (150, 330, 0.8)):
        S.add(sailboat(sx, sy, ss))
    for cx_, cy_, cs in ((920, 560, 0.55), (900, 900, 0.65), (90, 930, 0.6)):
        cloud(S, rng, cx_, cy_, cs, "#ffffff", "#d3deea", "#ffffff", o=0.8)
    S.add(compass_rose(905, 108, 62))
    # soft vignette + frame
    S.add(R(0, 0, MW, MH, S.rad([(0.62, "#8a6a3a", 0), (1, "#8a6a3a", 0.26)], MW / 2, MH / 2, 820)))
    S.add('<rect x="12" y="12" width="976" height="1226" rx="22" fill="none" stroke="#8a6a3a" stroke-opacity="0.45" stroke-width="3"/>')
    S.add('<rect x="22" y="22" width="956" height="1206" rx="16" fill="none" stroke="#8a6a3a" stroke-opacity="0.25" stroke-width="1.4"/>')
    return S


def write_map():
    os.makedirs(SCENE_DIR, exist_ok=True)
    S = build_map()
    data = S.render()
    with open(os.path.join(SCENE_DIR, "map.svg"), "w", encoding="utf-8", newline="\n") as f:
        f.write(data)
    cities = {}
    for slug in ROUTE:
        lon, lat = CITIES[slug]
        x, y = mproj(lon, lat)
        cities[slug] = {"lon": lon, "lat": lat, "x": round(x / MW * 100, 1), "y": round(y / MH * 100, 1)}
    cities["route"] = list(ROUTE)
    os.makedirs(os.path.dirname(JSON_PATH), exist_ok=True)
    with open(JSON_PATH, "w", encoding="utf-8", newline="\r\n") as f:
        json.dump(cities, f, indent=2, ensure_ascii=False)
        f.write("\n")
    return len(data.encode("utf-8"))

def main(argv):
    only = argv or None
    for k, v in write_all(only).items():
        print("%-12s %7d bytes" % (k, v))
    if not only or "map" in only:
        print("%-12s %7d bytes" % ("map", write_map()))


if __name__ == "__main__":
    import sys
    main(sys.argv[1:])
