#!/usr/bin/env python3
"""Generate the painterly SVG scenes + travel map for part 2 of the crossword game, "Frankreich Reise" (A2).

Builds on the helpers of generate-crossword-scenes.py (same style, same rules: original vector art, seeded, stdlib only, no text, no scripts,
no filters - layered shapes and gradients only). Re-run any time:

    python frontend/scripts/generate-crossword-france.py            # everything
    python frontend/scripts/generate-crossword-france.py paris map  # only these

Writes:
    frontend/public/crossword/scenes/<slug>.svg      (10 city scenes, viewBox 1600x900: paris lyon marseille nizza strassburg bordeaux toulouse lille nantes cannes)
    frontend/public/crossword/scenes/map-frankreich.svg   (travel map, viewBox 1000x1250)
    frontend/src/features/games/crossword/lib/map-cities-fr.json   (marker positions in percent + the route order)
"""
import importlib.util
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("cw_base", os.path.join(HERE, "generate-crossword-scenes.py"))
base = importlib.util.module_from_spec(_spec)
sys.modules["cw_base"] = base
_spec.loader.exec_module(base)
globals().update({k: v for k, v in vars(base).items() if not k.startswith("__") and k not in ("SCENES", "main", "scene", "write_all")})

JSON_FR = os.path.join(FRONTEND, "src", "features", "games", "crossword", "lib", "map-cities-fr.json")
FR_SCENES = {}


def scene(slug, seed):
    def deco(fn):
        FR_SCENES[slug] = (fn, seed)
        return fn
    return deco


# ----------------------------------------------------------------------------------------------
# shared pieces
# ----------------------------------------------------------------------------------------------
def haussmann(S, rng, x, base_y, w, floors, wall, roof="#5d6b80", haze=None, ht=0.0, lit=0.0):
    """Cream stone apartment block with a grey mansard roof and balcony lines (Paris, Lille, Bordeaux)."""
    if haze:
        wall, roof = mix(wall, haze, ht), mix(roof, haze, ht)
    fh = 34
    h = floors * fh + 14
    out = [R(x, base_y - h, w, h, wall), R(x + w * 0.7, base_y - h, w * 0.3, h, dark(wall, 0.12), 0.5), R(x, base_y - 10, w, 10, dark(wall, 0.2), 0.5)]
    rd = "M%s %sL%s %sL%s %sL%s %sZ" % (n(x - 4), n(base_y - h), n(x + 10), n(base_y - h - 34), n(x + w - 10), n(base_y - h - 34), n(x + w + 4), n(base_y - h))
    out.append(P(rd, roof))
    out.append(tiles(S, rd, x - 4, base_y - h - 34, x + w + 4, base_y - h, 5, dark(roof, 0.35), 0.5, 1.2, "6 2"))
    out.append(R(x - 4, base_y - h - 2, w + 8, 4, light(wall, 0.3)))
    cols = max(2, int(w / 30))
    gap = w / cols
    for f in range(floors):
        yy = base_y - h + 8 + f * fh
        wins = "".join("M%s %sh9v20h-9Z" % (n(x + gap * (c + 0.5) - 4.5), n(yy + 4)) for c in range(cols))
        out.append(P(wins, "#4e4a5c", 0.85))
        out.append(R(x, yy + 24, w, 2.5, dark(wall, 0.25), 0.55))
        if lit:
            out.append(lit_windows(rng, x + gap * 0.5 - 4.5, yy + 4, cols, 1, 9, 20, gap, 0, "#ffd88a", lit))
    for c in range(cols):
        out.append(R(x + gap * (c + 0.5) - 3, base_y - h - 22, 6, 12, dark(roof, 0.2)))
    return G(out)


def eiffel(S, cx, base_y, h, col="#6c5a4d", hi="#9c8470"):
    """Latticed iron tower: tapered profile, two platforms, arch between the legs, zigzag bracing."""
    w0 = h * 0.2
    out = []

    def half(t):
        return 3 + (w0 - 3) * (1 - t) ** 2.3

    ts = [i / 40 for i in range(41)]
    left = [(cx - half(t), base_y - h * t) for t in ts]
    right = [(cx + half(t), base_y - h * t) for t in ts]
    out.append(poly(left + right[::-1], col))
    arch = "M%s %sQ%s %s %s %sZ" % (n(cx - w0 * 0.62), n(base_y), n(cx), n(base_y - h * 0.34), n(cx + w0 * 0.62), n(base_y))
    d = ""
    steps = 22
    for i in range(steps):
        t0, t1 = i / steps * 0.97, (i + 1) / steps * 0.97
        y0, y1 = base_y - h * t0, base_y - h * t1
        d += "M%s %sL%s %sM%s %sL%s %s" % (n(cx - half(t0)), n(y0), n(cx + half(t1)), n(y1), n(cx + half(t0)), n(y0), n(cx - half(t1)), n(y1))
    out.append(S_(d, hi, 1.1, 0.55))
    # lighter right face + rim
    out.append(poly([(cx, base_y - h * t) for t in ts] + right[::-1], dark(col, 0.25), 0.35))
    for t, thick in ((0.3, 10), (0.62, 7)):
        y = base_y - h * t
        out.append(R(cx - half(t) - 6, y - thick / 2, half(t) * 2 + 12, thick, hi))
        out.append(R(cx - half(t) - 6, y + thick / 2 - 2, half(t) * 2 + 12, 2, dark(col, 0.3)))
    # arch (sky colour shows through: a lighter shape painted over the lower legs)
    out.append(P(arch, "#f6d9ae", 0.9))
    out.append(S_(arch, hi, 2.2, 0.9))
    out.append(S_("M%s %sV%s" % (n(cx), n(base_y - h), n(base_y - h - h * 0.07)), col, 2))
    out.append(C(cx, base_y - h - h * 0.075, 2.4, "#fff2c0"))
    return G(out)


def palm(rng, x, y, h, lean=0.0, col="#2f7a4c", hi="#5eae6c"):
    """Palm tree: curved trunk + 9 drooping fronds."""
    tx, ty = x + lean, y - h
    out = [S_("M%s %sQ%s %s %s %s" % (n(x), n(y), n(x + lean * 0.2), n(y - h * 0.55), n(tx), n(ty)), "#7a5a3c", max(3, h * 0.04), 1, ' stroke-linecap="round"')]
    ring = "M%s %sq%s %s %s %s" % (n(x - 1), n(y - h * 0.3), n(3), n(-h * 0.12), n(0), n(-h * 0.2))
    out.append(S_(ring, "#4a3624", 1.6, 0.4))
    for k in range(9):
        a = -math.pi + k * math.pi / 8 + rng.uniform(-0.08, 0.08)
        ln = h * rng.uniform(0.34, 0.46)
        ex, ey = tx + math.cos(a) * ln, ty + math.sin(a) * ln * 0.6 + ln * 0.35
        mx, my = tx + math.cos(a) * ln * 0.5, ty + math.sin(a) * ln * 0.75 - ln * 0.05
        d = "M%s %sQ%s %s %s %s" % (n(tx), n(ty), n(mx), n(my), n(ex), n(ey))
        out.append(S_(d, col, max(3.2, h * 0.04), 1, ' stroke-linecap="round"'))
        out.append(S_(d, hi, max(1.4, h * 0.016), 0.9, ' stroke-linecap="round"'))
    out.append(circles([(tx - 3, ty + 3, 3.2), (tx + 3, ty + 4, 3)], "#6a4a2c"))
    return G(out)


def sailing_boat(x, y, s=1.0, hull="#f4f1ea", sail="#ffffff"):
    return G([poly([(x - 30 * s, y), (x + 30 * s, y), (x + 22 * s, y + 9 * s), (x - 22 * s, y + 9 * s)], hull),
              R(x - 30 * s, y, 60 * s, 2.5 * s, "#2d5d8a", 0.8),
              S_("M%s %sV%s" % (n(x), n(y), n(y - 62 * s)), "#6b5a4a", 1.8 * s),
              poly([(x + 3 * s, y - 60 * s), (x + 3 * s, y - 4 * s), (x + 30 * s, y - 4 * s)], sail),
              poly([(x - 3 * s, y - 52 * s), (x - 3 * s, y - 4 * s), (x - 22 * s, y - 4 * s)], mix(sail, "#bcd0e4", 0.4)),
              E(x, y + 12 * s, 38 * s, 3.5 * s, "#ffffff", 0.35)])


def brick_wall(S, x, y0, w, h, col, joint, step=7):
    d = "M%s %sh%sv%sh%sZ" % (n(x), n(y0), n(w), n(h), n(-w))
    return G([P(d, col), tiles(S, d, x, y0, x + w, y0 + h, step, joint, 0.5, 1.0, "9 3")])


def hills_far(S, rng, y, col, col2, haze=None):
    S.add(ridge(rng, y, [(14, 800), (7, 260)], col, bottom=700))
    S.add(far_trees(rng, -20, W + 20, y + 20, 22, 40, col2, None, step=(16, 28)))


# ----------------------------------------------------------------------------------------------
# PARIS - warm afternoon, Eiffel Tower, the Seine and Haussmann facades
# ----------------------------------------------------------------------------------------------
@scene("paris", 1101)
def scene_paris(S, rng):
    sky(S, [(0, "#4a8fd8"), (0.45, "#8cc4ee"), (0.85, "#f6e3c0"), (1, "#fbd9a8")], 640)
    sun(S, 250, 170, 30, halo="#ffe7b0", o=0.85)
    rays(S, 250, 170, 15, 70, 7, 900, "#fff2c8", 0.07, rng)
    cloud(S, rng, 560, 230, 1.5, "#ffffff", "#c9dcf2")
    cloud(S, rng, 1300, 130, 1.0, "#ffffff", "#c6d9f0")
    cloud(S, rng, 150, 420, 0.8, "#fffefa", "#cfe0f2", o=0.9)
    streaks(S, rng, 420, 560, 5, "#ffffff", 0.3)
    birds(S, rng, [(900, 190, 1.0), (940, 172, 0.8), (980, 200, 0.7)])
    S.add(skyline_blocks(rng, -20, W + 20, 560, 12, 40, "#b9c8dc", 22, 56))
    S.add(ridge(rng, 560, [(4, 600)], "#a9bdd0", bottom=700))
    # Eiffel Tower on the far bank
    S.add(E(1170, 560, 230, 10, "#6b5a4a", 0.18))
    S.add(eiffel(S, 1170, 560, 470))
    # far bank: Haussmann row + trees
    far = []
    x = -30
    while x < W + 30:
        w = rng.uniform(70, 120)
        far.append(haussmann(S, rng, x, 574, w, rng.randint(4, 5), rng.choice(["#e6d9bf", "#eadfc7", "#ddd0b6"]), haze="#cfdcec", ht=0.25, lit=0.0))
        x += w + rng.uniform(0, 4)
    S.add("".join(far))
    S.add(tree_line(rng, 20, W, 586, 40, 70, fade_pal(GREENS["spring"], "#d7e6d0", 0.3), (36, 60), ("r", "r", "p"), shadow=False))
    S.add(R(0, 574, W, 22, "#c9bd9e"))
    S.add(R(0, 592, W, 5, "#9c8f74", 0.6))
    # the Seine with reflections
    S.add(R(0, 596, W, 304, S.vlin([(0, "#8fcbe0"), (0.35, "#5fa9cc"), (1, "#2f6f9e")], 596, 900)))
    ripple = "".join("M%s %sh%s" % (n(rng.uniform(0, W)), n(604 + (rng.random() ** 1.3) * 290), n(rng.uniform(30, 120))) for _ in range(90))
    S.add(S_(ripple, "#e6f6fb", 2.2, 0.4, ' stroke-linecap="round"'))
    # tower reflection (wobbly streaks)
    refl = "".join("M%s %sh%s" % (n(1170 - rng.uniform(10, 60)), n(612 + k * 9), n(rng.uniform(16, 90))) for k in range(26))
    S.add(S_(refl, "#6c5a4d", 3, 0.28, ' stroke-linecap="round"'))
    # stone bridge (Pont Alexandre-III style): arches, lamp posts with golden tops
    by = 720
    S.add(R(-10, by - 30, W + 20, 30, "#d8cdb2"), R(-10, by - 36, W + 20, 8, "#efe5cc"), R(-10, by - 6, W + 20, 6, "#a99c7e", 0.6))
    arches = ""
    for k in range(8):
        ax = -20 + k * 200
        arches += "M%s %sV%sQ%s %s %s %sV%sZ" % (n(ax + 14), n(by + 100), n(by + 20), n(ax + 100), n(by - 60), n(ax + 186), n(by + 20), n(by + 100))
    S.add(R(-10, by, W + 20, 100, "#cfc3a6"))
    S.add(P(arches, "#5a96bc"))
    S.add(S_(arches, "#b3a688", 3, 0.8))
    for k in range(17):
        lx = 40 + k * 96
        S.add(R(lx - 2, by - 66, 4, 34, "#3a3a44"), C(lx, by - 72, 9, S.rad([(0, "#ffe9a8", 0.9), (1, "#ffe9a8", 0)], lx, by - 72, 12), 1), C(lx, by - 72, 4, "#e8c35a"))
    # boat
    bx, bb = 1080, 800
    S.add(poly([(bx - 130, bb), (bx + 130, bb), (bx + 100, bb + 22), (bx - 100, bb + 22)], "#f3efe6"), R(bx - 118, bb - 22, 236, 22, "#ffffff"),
          R(bx - 118, bb - 22, 236, 4, "#d94f4f"), window_grid(bx - 104, bb - 16, 12, 1, 12, 10, 18, 0, "#4f86b8", 0.9),
          R(bx - 40, bb - 44, 80, 22, "#ffffff"), window_grid(bx - 34, bb - 40, 6, 1, 8, 10, 12, 0, "#4f86b8", 0.9), E(bx, bb + 28, 150, 5, "#ffffff", 0.4))
    # near bank: chestnut trees + lawn
    S.add(P("M0 860Q400 836 800 852T1600 846V900H0Z", S.vlin([(0, "#7cbb6a"), (1, "#3e8248")], 840, 900)))
    S.add(tree_round(rng, 1500, 905, 360, GREENS["spring"]), tree_round(rng, 60, 910, 260, GREENS["spring"]))
    S.add(flowers(rng, 0, 1600, 868, 900, 60, ["#fff3b0", "#ffd6e0", "#ffffff"]))
    calm_veil(S, "#f4fbff", 0.2)
    vignette(S, "#2a3a4c", 0.2)


# ----------------------------------------------------------------------------------------------
# LYON - morning, Fourviere hill with the basilica, red roofs along the Saone
# ----------------------------------------------------------------------------------------------
@scene("lyon", 1202)
def scene_lyon(S, rng):
    haze = "#d8c8dc"
    sky(S, [(0, "#6aa4dc"), (0.4, "#b4d0ee"), (0.8, "#f8e4cc"), (1, "#fcd4a8")], 620)
    sun(S, 360, 250, 28, halo="#ffe2b0", o=0.8)
    rays(S, 360, 250, 10, 80, 7, 900, "#fff0c8", 0.08, rng)
    cloud(S, rng, 700, 190, 1.4, "#ffffff", "#d5dff0")
    cloud(S, rng, 1400, 120, 0.9, "#fffefa", "#d0dcee")
    cloud(S, rng, 120, 400, 0.8, "#ffffff", "#d8e2f2", o=0.9)
    hills_far(S, rng, 420, "#a6b8d0", "#8ea6c0")
    S.add(ridge(rng, 470, [(18, 900), (8, 280)], "#8fae9a", bottom=720))
    # Fourviere hill (right) with forest and the basilica
    hill = [(640, 700), (760, 600), (900, 500), (1040, 410), (1180, 340), (1320, 300), (1440, 290), (1560, 296), (1640, 310), (1660, 700)]
    S.add(P(smooth(hill) + "Z", S.lin([(0, "#7aa874"), (0.5, "#5c8e60"), (1, "#3f7050")], 640, 0, 1660, 0)))
    forest = []
    for _ in range(60):
        x = rng.uniform(660, 1640)
        yy = ridge_y(hill, x)
        y = rng.uniform(yy + 14, 690)
        if 1180 < x < 1560 and 250 < y < 420:
            continue
        forest.append((y, tree_far(x, y, 34 + (y - yy) * 0.16, rng.choice(["#4a7e54", "#3f7050", "#58885a"]), "#7aa874")))
    forest.sort(key=lambda t: t[0])
    S.add("".join(f for _, f in forest))
    # basilica Notre-Dame de Fourviere: white body, four corner towers, round-topped apse
    bx, bb = 1370, 300
    st, shd = "#f3ead6", "#cdbfa2"
    S.add(R(bx - 130, bb - 90, 260, 90, st), R(bx + 60, bb - 90, 70, 90, shd, 0.6))
    S.add(R(bx - 140, bb - 6, 280, 8, "#e0d4b8"))
    # terrace wall with buttresses so the basilica sits on the crest
    S.add(poly([(bx - 160, bb + 2), (bx + 170, bb + 2), (bx + 190, bb + 70), (bx - 190, bb + 70)], "#cdbf9c"))
    S.add(S_("".join("M%s %sL%s %s" % (n(bx - 150 + k * 50), n(bb + 2), n(bx - 170 + k * 56), n(bb + 70)) for k in range(7)), "#9a8a6a", 2, 0.5))
    for dx in (-118, 102):
        S.add(R(bx + dx, bb - 168, 28, 168, st), R(bx + dx + 16, bb - 168, 12, 168, shd, 0.6), poly([(bx + dx - 4, bb - 168), (bx + dx + 14, bb - 202), (bx + dx + 32, bb - 168)], "#7e8a98"),
              R(bx + dx + 13, bb - 214, 2, 14, "#7e8a98"))
    S.add(P("M%s %sQ%s %s %s %sZ" % (n(bx - 62), n(bb - 90), n(bx), n(bb - 170), n(bx + 62), n(bb - 90)), "#8a96a6"))
    S.add(R(bx - 62, bb - 96, 124, 10, st))
    S.add(window_grid(bx - 100, bb - 78, 8, 1, 10, 36, 28, 0, "#7a7488", 0.7, arch=True))
    S.add(R(bx - 4, bb - 205, 8, 36, st), C(bx, bb - 214, 5, "#e8c35a"))
    S.add(R(bx - 130, bb - 54, 260, 6, shd, 0.5))
    # old town: red-roofed houses stepping down the hill, ochre and rose walls
    town = []
    for row, (ybase, x0, x1, hh) in enumerate([(560, 640, 1250, (34, 56)), (610, 560, 1500, (40, 66)), (664, 400, 1600, (46, 76))]):
        x = x0
        while x < x1:
            w = rng.uniform(46, 74)
            town.append(house(S, rng, x, ybase, w, rng.uniform(*hh), rng.choice(["#f0d29a", "#e8b890", "#f2dcb4", "#e0a888", "#f6e4c0"]), rng.choice(["#b8503c", "#a64638", "#c25c42"]),
                              "#7a6a5a", rh=w * rng.uniform(0.5, 0.7), haze=haze, ht=0.16 - row * 0.05, lit=0.2, flowers_=False, simple=True))
            x += w + rng.uniform(0, 3)
    S.add("".join(town))
    S.add(tree_line(rng, 600, 1560, 600, 60, 90, fade_pal(GREENS["olive"], haze, 0.15), (70, 120), ("r", "c"), shadow=False))
    # river Saone with the quay
    S.add(R(0, 690, W, 24, "#cdbe9c"), R(0, 708, W, 6, "#9a8a6a", 0.6))
    S.add(R(0, 714, W, 186, S.vlin([(0, "#8cc6c8"), (0.4, "#5aa0b4"), (1, "#2e6c8e")], 714, 900)))
    ripple = "".join("M%s %sh%s" % (n(rng.uniform(0, W)), n(724 + (rng.random() ** 1.3) * 170), n(rng.uniform(30, 120))) for _ in range(80))
    S.add(S_(ripple, "#e6f6f4", 2.2, 0.42, ' stroke-linecap="round"'))
    glow_streak = "".join("M%s %sh%s" % (n(1370 + rng.uniform(-90, 90)), n(730 + k * 11), n(rng.uniform(20, 80))) for k in range(14))
    S.add(S_(glow_streak, "#fff4d4", 3, 0.3, ' stroke-linecap="round"'))
    # footbridge
    S.add(R(120, 760, 760, 8, "#8a7a64"), R(120, 740, 760, 3, "#8a7a64"))
    pylons = "".join("M%s %sV%s" % (n(120 + k * 95), n(740), n(768)) for k in range(9))
    S.add(S_(pylons, "#8a7a64", 3), S_("M120 740Q500 700 880 740", "#8a7a64", 3))
    S.add(sailing_boat(1180, 836, 0.9, "#c8503c", "#fff4e0"))
    S.add(P("M0 868Q400 846 800 862T1600 854V900H0Z", S.vlin([(0, "#7cbb6a"), (1, "#3e8248")], 850, 900)))
    S.add(tree_round(rng, 120, 915, 340, GREENS["olive"]), tree_round(rng, 1500, 915, 300, GREENS["olive"]))
    calm_veil(S, "#fff6ea", 0.22)
    vignette(S, "#3a3248", 0.2)


# ----------------------------------------------------------------------------------------------
# MARSEILLE - bright blue noon, Old Port with masts, Notre-Dame de la Garde on its rock
# ----------------------------------------------------------------------------------------------
@scene("marseille", 1303)
def scene_marseille(S, rng):
    sky(S, [(0, "#2f86dc"), (0.45, "#6cbcee"), (0.85, "#bfe6f6"), (1, "#eaf6f4")], 600)
    sun(S, 200, 150, 30, halo="#fff6d0", o=0.9)
    cloud(S, rng, 640, 170, 1.2, "#ffffff", "#c6dcf2")
    cloud(S, rng, 1300, 100, 0.9, "#ffffff", "#c6dcf2")
    birds(S, rng, [(800, 120, 1.1), (850, 100, 0.9), (900, 130, 0.8), (400, 260, 0.8)], col="#ffffff", o=0.9)
    # far sea + islands
    S.add(R(0, 470, W, 130, S.vlin([(0, "#8ed4ea"), (1, "#4fa6d2")], 470, 600)))
    S.add(P("M0 470Q120 448 280 466T520 462L520 480H0Z", "#c9b48e"), P("M200 470Q300 456 420 468Z", "#d8c6a0"))
    # the rock with the basilica
    rock = [(700, 640), (790, 560), (900, 480), (1020, 410), (1130, 372), (1250, 360), (1360, 376), (1470, 424), (1560, 490), (1640, 640)]
    S.add(P(smooth(rock) + "Z", S.lin([(0, "#e0cfa8"), (0.5, "#cdb98c"), (1, "#a8946c")], 700, 0, 1640, 0)))
    S.add(P("M%s Z" % " L".join("%s %s" % (n(x), n(y)) for x, y in [(1130, 372), (1250, 360), (1360, 376), (1470, 424), (1300, 640), (1020, 640)]), "#9a8760", 0.35))
    sc = ""
    for _ in range(40):
        x = rng.uniform(720, 1600)
        y = rng.uniform(ridge_y(rock, x) + 8, 630)
        sc += "M%s %sq6 -8 14 0" % (n(x), n(y))
    S.add(S_(sc, "#8a7650", 1.6, 0.5, ' stroke-linecap="round"'))
    bush_pts = []
    while len(bush_pts) < 34:
        bx_, by_ = rng.uniform(740, 1600), rng.uniform(400, 620)
        if by_ > ridge_y(rock, bx_) + 10:
            bush_pts.append((bx_, by_, rng.uniform(5, 11)))
    S.add(circles(bush_pts, "#6a9a58", 0.85))
    gx, gb = 1250, 362
    stone = "#f1e6cb"
    S.add(R(gx - 70, gb - 40, 140, 40, "#dccfae"), R(gx - 60, gb - 66, 120, 28, "#c4b48e"))
    S.add(R(gx - 28, gb - 150, 56, 112, stone), R(gx + 8, gb - 150, 20, 112, "#cdbf9c", 0.7))
    S.add(poly([(gx - 34, gb - 150), (gx, gb - 196), (gx + 34, gb - 150)], "#cfc2a0"))
    S.add(window_grid(gx - 18, gb - 128, 3, 1, 8, 24, 14, 0, "#7a6e58", 0.8, arch=True))
    S.add(R(gx - 12, gb - 244, 24, 52, stone), R(gx + 4, gb - 244, 8, 52, "#cdbf9c", 0.7), poly([(gx - 16, gb - 244), (gx, gb - 270), (gx + 16, gb - 244)], "#cfc2a0"))
    S.add(poly([(gx - 5, gb - 266), (gx, gb - 304), (gx + 5, gb - 266)], "#f0c64a"), C(gx, gb - 284, 5, "#f8dd7a"), S_("M%s %sh20" % (n(gx - 10), n(gb - 292)), "#f0c64a", 3))
    S.add(glow_dot(S, gx, gb - 280, 36, "#ffe9a0", 0.5))
    # old town below the rock + harbour quay
    town = []
    x = 380
    while x < 1480:
        w = rng.uniform(44, 70)
        town.append(house(S, rng, x, 640 - rng.uniform(0, 14), w, rng.uniform(46, 80), rng.choice(["#f4e2b8", "#f0c8a0", "#f8ecd0", "#e8c0a0", "#f2d8b8"]), rng.choice(["#d0683a", "#c05a34", "#d8784a"]),
                          "#7a6a58", rh=w * rng.uniform(0.35, 0.5), haze="#e4eef2", ht=0.12, lit=0.2, flowers_=True))
        x += w + rng.uniform(0, 3)
    S.add("".join(town))
    S.add(R(0, 640, W, 26, "#d8c8a4"), R(0, 662, W, 6, "#9a8a64", 0.6))
    # the port
    S.add(R(0, 668, W, 232, S.vlin([(0, "#58b8d8"), (0.4, "#2f8ec0"), (1, "#18609a")], 668, 900)))
    ripple = "".join("M%s %sh%s" % (n(rng.uniform(0, W)), n(680 + (rng.random() ** 1.3) * 210), n(rng.uniform(30, 120))) for _ in range(100))
    S.add(S_(ripple, "#ffffff", 2.2, 0.5, ' stroke-linecap="round"'))
    for bx_, by_, bs, hull in ((900, 700, 0.8, "#f4f1ea"), (1080, 730, 1.0, "#e9d9b8"), (760, 760, 1.1, "#f4f1ea"), (1330, 700, 0.8, "#c8503c"),
                               (1240, 780, 1.2, "#f4f1ea"), (560, 820, 1.4, "#2f5f9a"), (1450, 850, 1.4, "#f4f1ea")):
        S.add(sailing_boat(bx_, by_, bs, hull))
    # masts forest near the quay
    masts = "".join("M%s 700V%s" % (n(1500 + k * 22 + rng.uniform(-4, 4)), n(rng.uniform(560, 640))) for k in range(6))
    S.add(S_(masts, "#8a8a98", 2, 0.8))
    S.add(P("M0 880Q300 858 700 874T1600 866V900H0Z", "#d8c8a4"))
    S.add(tree_round(rng, 90, 915, 250, GREENS["olive"]))
    calm_veil(S, "#f4fbff", 0.2)
    vignette(S, "#1f4468", 0.18)


def glow_dot(S, x, y, r, col, o):
    return C(x, y, r, S.rad([(0, col, o), (1, col, 0)], x, y, r), 1)


# ----------------------------------------------------------------------------------------------
# NIZZA - Promenade des Anglais: palms, pastel buildings, turquoise sea, blue chairs
# ----------------------------------------------------------------------------------------------
@scene("nizza", 1404)
def scene_nizza(S, rng):
    sky(S, [(0, "#3a9ae6"), (0.4, "#78c6f2"), (0.8, "#c8ecf8"), (1, "#f4fbf6")], 520)
    sun(S, 1350, 130, 32, halo="#fff6d0", o=0.95)
    cloud(S, rng, 500, 150, 1.1, "#ffffff", "#cde2f4")
    cloud(S, rng, 1000, 250, 0.7, "#ffffff", "#cde2f4", o=0.9)
    # far coast and hills
    S.add(ridge(rng, 330, [(24, 700), (10, 240)], "#a8b8d8", bottom=520))
    S.add(ridge(rng, 400, [(18, 600), (8, 200)], "#8aa8a4", bottom=520))
    S.add(R(0, 300, W, 120, S.vlin([(0, "#e8f0f8", 0), (1, "#e8f0f8", 0.55)], 300, 420)))
    # pastel Belle-Epoque buildings along the promenade
    town = []
    x = 640
    cols = ["#f6d6a0", "#f2b8a0", "#f8ecc0", "#e8c4b0", "#fadfb4", "#f0c4a0"]
    while x < 1640:
        w = rng.uniform(70, 110)
        town.append(haussmann(S, rng, x, 520, w, rng.randint(4, 6), rng.choice(cols), roof=rng.choice(["#b46a4a", "#8a7a8a", "#6a7c92"]), haze="#dbe8f0", ht=0.12, lit=0.0))
        x += w + rng.uniform(0, 4)
    S.add("".join(town))
    S.add(R(0, 516, W, 8, "#c9b894"))
    # sea
    S.add(R(0, 400, 700, 150, S.vlin([(0, "#4ec2d8"), (0.5, "#2aa6cc"), (1, "#1886b8")], 400, 560)))
    wv = "".join("M%s %sq5 -4 10 0q5 4 10 0" % (n(rng.uniform(0, 680)), n(rng.uniform(410, 540))) for _ in range(40))
    S.add(S_(wv, "#ffffff", 1.6, 0.6, ' stroke-linecap="round"'))
    S.add(sailing_boat(300, 470, 0.7), sailing_boat(520, 440, 0.5, "#f3e6c8"))
    # promenade: wide pavement with the typical pink-beige tiles
    S.add(poly([(0, 540), (W, 520), (W, 900), (0, 900)], S.vlin([(0, "#f0dcc0"), (1, "#d8c098")], 520, 900)))
    S.add(poly([(0, 552), (W, 530), (W, 548), (0, 570)], "#f8ecd4", 0.8))
    # blue chairs (the famous ones)
    chairs = ""
    for k in range(8):
        cx_ = 140 + k * 150
        chairs += "M%s 660h26l8 -26h-6l-6 18h-22ZM%s 660v22M%s 660v22" % (n(cx_), n(cx_ + 2), n(cx_ + 24))
    S.add(P(chairs, "#2a62b8"), S_(chairs, "#1c4a94", 1.2, 0.6))
    # palms
    for px, py, ph, ln in ((120, 880, 420, -20), (460, 840, 350, 14), (1010, 850, 380, -16), (1420, 880, 440, 20), (1560, 700, 300, -8)):
        S.add(E(px + 20, py, 50, 8, "#6a5a3a", 0.25))
        S.add(palm(rng, px, py, ph, ln))
    # lamp posts and the bay railing
    for k in range(6):
        lx = 300 + k * 230
        S.add(R(lx - 2, 600, 4, 70, "#3c4458"), C(lx, 596, 8, "#fff0c0"), P("M%s 600q-12 0 -12 -12h24q0 12 -12 12Z" % n(lx), "#3c4458"))
    S.add(R(0, 584, W, 4, "#ffffff", 0.7))
    S.add(flowers(rng, 0, W, 780, 900, 80, ["#ff8fa8", "#fff3b0", "#ffffff", "#ffb347"]))
    calm_veil(S, "#fffaf0", 0.22)
    vignette(S, "#3a5a78", 0.16)


# ----------------------------------------------------------------------------------------------
# STRASSBURG - Muenster spire above half-timbered houses on the canal (Petite France)
# ----------------------------------------------------------------------------------------------
@scene("strassburg", 1505)
def scene_strassburg(S, rng):
    haze = "#c8c0d8"
    sky(S, [(0, "#5a8ed0"), (0.45, "#a4c4e8"), (0.8, "#f2e2cc"), (1, "#fbdcb4")], 600)
    sun(S, 300, 210, 26, halo="#ffe6b8", o=0.8)
    cloud(S, rng, 600, 170, 1.3, "#ffffff", "#cfdcf0")
    cloud(S, rng, 1400, 130, 0.9, "#ffffff", "#cfdcf0")
    S.add(ridge(rng, 470, [(16, 900), (7, 260)], "#a8b8cc", bottom=700))
    # Muenster: tall asymmetric spire in red-pink sandstone
    mx, mb = 1130, 590
    st, shd, lt = "#c27862", "#9a5a4c", "#dc9a80"
    S.add(R(mx - 120, mb - 200, 240, 200, st), R(mx + 30, mb - 200, 90, 200, shd, 0.5))
    S.add(R(mx - 120, mb - 200, 14, 200, lt, 0.5))
    S.add(R(mx - 30, mb - 330, 60, 140, st), R(mx + 8, mb - 330, 22, 140, shd, 0.5))
    # octagonal spire: stacked tapering tiers + needle (kept inside the picture)
    sp = ""
    for k in range(5):
        y0 = mb - 330 - k * 38
        hw = 30 - k * 5
        sp += "M%s %sL%s %sL%s %sL%s %sZ" % (n(mx - hw), n(y0), n(mx - hw + 5), n(y0 - 38), n(mx + hw - 5), n(y0 - 38), n(mx + hw), n(y0))
    S.add(P(sp, st), S_(sp, shd, 1.2, 0.7))
    S.add(poly([(mx - 5, mb - 330 - 5 * 38), (mx, mb - 330 - 5 * 38 - 60), (mx + 5, mb - 330 - 5 * 38)], st))
    for k in range(3):
        S.add(R(mx - 34, mb - 330 + k * 40, 68, 5, shd, 0.45))
    S.add(window_grid(mx - 20, mb - 316, 3, 2, 8, 26, 16, 44, "#4a3030", 0.8, arch=True))
    S.add(window_grid(mx - 100, mb - 180, 5, 1, 12, 50, 44, 0, "#4a3030", 0.75, arch=True))
    S.add(C(mx - 70, mb - 120, 20, "none").replace('fill="none"', 'fill="#3a2428" fill-opacity="0.6" stroke="%s" stroke-width="3"' % lt))
    # canal houses (half-timbered), mirrored in the water
    lm = [R(-20, 586, W + 40, 14, "#6a5a4a")]
    x = -20
    pals = [("#f4ead0", "#8a4a3a", "#5a3a2a"), ("#e8c8a0", "#7a3a30", "#5a3a2a"), ("#d8e0d0", "#8a4a3a", "#4a3a2a"), ("#f2d4b8", "#6a4a52", "#5a3a2a"), ("#efe0b8", "#a05a3a", "#5a3a2a")]
    while x < W + 20:
        wd = rng.uniform(72, 104)
        wall, roof, tb = rng.choice(pals)
        lm.append(house(S, rng, x, 590, wd, rng.uniform(70, 130), wall, roof, "#6a3a3a", rh=wd * rng.uniform(0.7, 0.95), haze=haze, ht=0.06, lit=0.25, tb=tb))
        x += wd + rng.uniform(0, 4)
    S.add(G(lm, 'id="lm"'))
    S.add(R(0, 598, W, 302, S.vlin([(0, "#6a98a0"), (0.4, "#4a7a8a"), (1, "#2c4c62")], 598, 900)))
    reflect(S, "lm", 598, 900, "#3e6678", 0.42, 28, rng)
    # footbridge with flower boxes
    S.add(R(560, 668, 520, 10, "#6a4a3a"), R(560, 640, 520, 4, "#6a4a3a"))
    S.add(S_("".join("M%s 644V%s" % (n(560 + k * 40), n(670)) for k in range(14)), "#6a4a3a", 3))
    S.add(circles([(580 + k * 44, 640, 5) for k in range(12)], "#e86a5a"), circles([(600 + k * 44, 640, 4) for k in range(11)], "#f4d35e"))
    S.add(P("M0 868Q400 848 800 862T1600 856V900H0Z", S.vlin([(0, "#7cbb6a"), (1, "#3e8248")], 850, 900)))
    S.add(tree_round(rng, 80, 915, 300, GREENS["spring"]), tree_round(rng, 1500, 915, 320, GREENS["spring"]))
    S.add(flowers(rng, 0, W, 868, 900, 70, ["#ff8fa8", "#fff3b0", "#ffffff"]))
    calm_veil(S, "#fff6ea", 0.22)
    vignette(S, "#2a3248", 0.2)


# ----------------------------------------------------------------------------------------------
# BORDEAUX - golden hour, vineyard rows and a chateau
# ----------------------------------------------------------------------------------------------
@scene("bordeaux", 1606)
def scene_bordeaux(S, rng):
    sky(S, [(0, "#4a78c0"), (0.35, "#9ab8e0"), (0.7, "#f6d8a8"), (1, "#fcc890")], 560)
    sun(S, 1180, 400, 36, core="#fff6d0", halo="#ffcf80", o=0.95)
    glow(S, 1180, 400, 500, "#ffb860", 0.4)
    cloud(S, rng, 500, 170, 1.3, "#ffe8d0", "#b8a0b8", "#fffaf0", bounce="#ffc890")
    cloud(S, rng, 1250, 120, 1.0, "#ffe0c0", "#b49cb4", "#fffaf0", bounce="#ffc890")
    cloud(S, rng, 150, 330, 0.8, "#ffe8d0", "#b8a0b8", bounce="#ffc890", o=0.9)
    S.add(ridge(rng, 430, [(18, 900), (8, 300)], "#9a8fb0", bottom=700))
    S.add(ridge(rng, 470, [(20, 800), (9, 260)], "#7c9a7c", bottom=700))
    # the chateau (centre-right): symmetrical stone, two round towers with grey conical roofs
    cx_, cb = 1050, 480
    st, shd = "#f0e0c0", "#c8b490"
    S.add(R(cx_ - 150, cb - 80, 300, 80, st), R(cx_ + 50, cb - 80, 100, 80, shd, 0.55))
    S.add(poly([(cx_ - 160, cb - 80), (cx_ - 100, cb - 124), (cx_ + 100, cb - 124), (cx_ + 160, cb - 80)], "#6a6c80"))
    S.add(window_grid(cx_ - 128, cb - 66, 8, 1, 10, 30, 34, 0, "#5a4a52", 0.75, arch=True))
    for dx in (-150, 150):
        S.add(R(cx_ + dx - 24, cb - 130, 48, 130, st), R(cx_ + dx + 4, cb - 130, 20, 130, shd, 0.55))
        S.add(poly([(cx_ + dx - 30, cb - 130), (cx_ + dx, cb - 196), (cx_ + dx + 30, cb - 130)], "#5a5c70"))
        S.add(window_grid(cx_ + dx - 8, cb - 108, 1, 2, 10, 24, 0, 40, "#5a4a52", 0.75, arch=True))
    S.add(R(cx_ - 30, cb - 150, 60, 70, st), poly([(cx_ - 36, cb - 150), (cx_, cb - 200), (cx_ + 36, cb - 150)], "#6a6c80"), window_grid(cx_ - 8, cb - 130, 1, 1, 14, 34, 0, 0, "#5a4a52", 0.8, arch=True))
    S.add(tree_line(rng, 800, 1320, cb + 6, 40, 70, fade_pal(GREENS["olive"], "#e8d4b0", 0.2), (30, 54), ("r", "p"), shadow=False))
    S.add(E(cx_, cb + 6, 250, 12, "#5a4a30", 0.2))
    # rolling vineyard rows converging to the horizon
    S.add(R(0, 476, W, 424, S.vlin([(0, "#b8c46a"), (0.4, "#8aa850"), (1, "#4e7a3a")], 476, 900)))
    rows = ""
    vx, vy = 1050, 476
    for k in range(-14, 15):
        x1 = vx + k * 150
        rows += "M%s %sL%s 900" % (n(vx + k * 8), n(vy), n(x1))
    S.add(S_(rows, "#356a3a", 18, 0.55, ' stroke-linecap="butt"'), S_(rows, "#78a84c", 6, 0.7))
    S.add(S_("".join("M%s %sL%s 900" % (n(vx + k * 8 + 40), n(vy), n(vx + k * 150 + 75)) for k in range(-14, 15)), "#c8a05a", 2, 0.35))
    haze_band = R(0, 476, W, 160, S.vlin([(0, "#fbdcae", 0.7), (1, "#fbdcae", 0.0)], 476, 636))
    S.add(haze_band)
    # oaks and a stone wall / barrels in the foreground
    S.add(tree_round(rng, 190, 700, 380, GREENS["olive"]), tree_round(rng, 560, 640, 220, fade_pal(GREENS["olive"], "#f0d8b0", 0.15)))
    S.add(tree_round(rng, 1500, 760, 420, GREENS["olive"]))
    for bx_, by_ in ((1280, 848), (1346, 862), (1316, 810)):
        S.add(E(bx_, by_, 34, 28, "#9a6a3a"))
        S.add(S_("M%s %sh%s" % (n(bx_ - 33), n(by_ - 8), n(66)), "#4a3220", 3), S_("M%s %sh%s" % (n(bx_ - 33), n(by_ + 8), n(66)), "#4a3220", 3), E(bx_ - 10, by_ - 10, 8, 14, "#c08a52", 0.5))
    S.add(flowers(rng, 0, W, 810, 900, 70, ["#ffffff", "#ffe08a", "#f6a6b8"]))
    calm_veil(S, "#fff1d8", 0.22)
    vignette(S, "#4a2a30", 0.22)


# ----------------------------------------------------------------------------------------------
# TOULOUSE - the pink city: brick arches, the Capitole front, Garonne bridge
# ----------------------------------------------------------------------------------------------
@scene("toulouse", 1707)
def scene_toulouse(S, rng):
    sky(S, [(0, "#4670b8"), (0.4, "#9ab0dc"), (0.75, "#f6c8b4"), (1, "#fcc8a0")], 560)
    sun(S, 260, 330, 30, core="#fff2d0", halo="#ffbc90", o=0.9)
    glow(S, 260, 330, 420, "#ff9a70", 0.35)
    cloud(S, rng, 700, 160, 1.3, "#ffd8c8", "#a890b0", "#fff0e0", bounce="#ffb890")
    cloud(S, rng, 1350, 110, 1.0, "#ffd0c0", "#a088aa", "#fff0e0", bounce="#ffb890")
    S.add(skyline_blocks(rng, -20, W + 20, 540, 10, 30, "#c8a0b0", 24, 58))
    brick, joint = "#d4755a", "#8e4034"
    lm = []
    # Basilique/Capitole style front: long facade with arched windows, central tower
    lm.append(brick_wall(S, 360, 330, 960, 240, brick, joint))
    lm.append(R(360, 330, 960, 10, "#f2dcc4"))
    lm.append(R(360, 358, 960, 4, "#f2dcc4", 0.8))
    lm.append(window_grid(392, 380, 14, 2, 24, 56, 62, 88, "#f8e2c0", 0.95, arch=True))
    lm.append(window_grid(392, 380, 14, 2, 24, 56, 62, 88, "#6a2c30", 0.0))
    lm.append(R(360, 540, 960, 30, "#f2dcc4"))
    arch = "".join("M%s 570V%sQ%s %s %s %sV570Z" % (n(380 + k * 120), n(530), n(380 + k * 120 + 40), n(470), n(380 + k * 120 + 80), n(530)) for k in range(8))
    lm.append(P(arch, "#4a2a34"))
    lm.append(R(780, 250, 120, 100, "#f2dcc4"))
    lm.append(poly([(770, 250), (840, 196), (910, 250)], "#7a8090"))
    lm.append(window_grid(808, 272, 3, 1, 12, 40, 28, 0, "#6a2c30", 0.85, arch=True))
    lm.append(S_("M840 196V168", "#e8c35a", 2.4)), lm.append(C(840, 166, 5, "#e8c35a"))
    lm.append(R(360, 570, 960, 12, "#8e4034", 0.6))
    S.add(G(lm, 'id="lm"'))
    # lit windows at dusk
    S.add(lit_windows(rng, 392, 380, 14, 2, 24, 56, 62, 88, "#ffd88a", 0.4))
    S.add(R(0, 582, W, 26, "#c8a890"), R(0, 604, W, 6, "#8a6a58", 0.6))
    # the Garonne under a brick bridge
    S.add(R(0, 610, W, 290, S.vlin([(0, "#e8b4a0"), (0.35, "#9a78a8"), (1, "#3a4880")], 610, 900)))
    reflect(S, "lm", 610, 900, "#4a4a84", 0.45, 30, rng)
    by = 712
    S.add(R(-10, by - 28, W + 20, 28, "#c46a52"), R(-10, by - 34, W + 20, 8, "#e8b090"))
    arches = "".join("M%s %sV%sQ%s %s %s %sV%sZ" % (n(k * 330 - 30), n(by + 110), n(by + 30), n(k * 330 + 115), n(by - 70), n(k * 330 + 260), n(by + 30), n(by + 110)) for k in range(6))
    S.add(R(-10, by, W + 20, 110, "#b4604c"))
    S.add(P(arches, "#6a6ca8", 0.9))
    S.add(S_(arches, "#e8a888", 4, 0.9))
    S.add(tiles(S, "M-10 %sH%sV%sH-10Z" % (n(by), n(W + 10), n(by + 110)), -10, by, W + 10, by + 110, 8, "#7a3a30", 0.35, 1.0, "9 3"))
    lamps = "".join("M%s %sv18" % (n(40 + k * 150), n(by - 60)) for k in range(11))
    S.add(S_(lamps, "#3a3040", 3))
    for k in range(11):
        S.add(glow_dot(S, 40 + k * 150, by - 64, 16, "#ffd890", 0.8), C(40 + k * 150, by - 64, 3.4, "#fff0c0"))
    ripple = "".join("M%s %sh%s" % (n(rng.uniform(0, W)), n(840 + (rng.random() ** 1.3) * 60), n(rng.uniform(30, 110))) for _ in range(40))
    S.add(S_(ripple, "#f6c4b0", 2.2, 0.28, ' stroke-linecap="round"'))
    S.add(P("M0 870Q300 850 700 866T1600 858V900H0Z", S.vlin([(0, "#3a4a70"), (1, "#222c52")], 850, 900)))
    S.add(tree_round(rng, 1500, 915, 360, ("#26384a", "#324a58", "#4a6a6a", "#7a9a86")), tree_round(rng, 80, 915, 260, ("#26384a", "#324a58", "#4a6a6a", "#7a9a86")))
    calm_veil(S, "#ffe8e0", 0.16)
    vignette(S, "#2a1c3a", 0.28)


# ----------------------------------------------------------------------------------------------
# LILLE - soft grey-blue morning, the belfry and Flemish stepped gables on the Grand'Place
# ----------------------------------------------------------------------------------------------
def flemish(S, rng, x, base_y, w, h, wall, trim, steps=4, haze=None, ht=0.0, lit=0.2):
    if haze:
        wall, trim = mix(wall, haze, ht), mix(trim, haze, ht)
    out = [R(x, base_y - h, w, h, wall), R(x + w * 0.72, base_y - h, w * 0.28, h, dark(wall, 0.12), 0.5)]
    sw = w / (steps * 2)  # each step is half a stair wide on both sides, so the two flights meet in the middle
    sh = w * 0.11
    left_pts = []
    for k in range(steps):
        left_pts += [(x + k * sw, base_y - h - k * sh), (x + k * sw, base_y - h - (k + 1) * sh), (x + (k + 1) * sw, base_y - h - (k + 1) * sh)]
    right_pts = []
    for k in range(steps):
        right_pts += [(x + w - k * sw, base_y - h - (k + 1) * sh), (x + w - k * sw, base_y - h - k * sh)]
    gable = [(x, base_y - h)] + left_pts + right_pts[::-1] + [(x + w, base_y - h)]
    out.append(poly(gable, wall))
    out.append(S_("M%s" % "L".join("%s %s" % (n(a), n(b)) for a, b in gable), trim, 2.2, 0.9, ' stroke-linejoin="round"'))
    out.append(C(x + w / 2, base_y - h - steps * sh * 0.45, w * 0.07, "#4e4a5c", 0.85))
    cols = max(2, int(w / 28))
    gap = w / cols
    rows = max(2, int(h / 42))
    for r in range(rows):
        yy = base_y - h + 10 + r * 42
        out.append(P("".join("M%s %sh10v22h-10Z" % (n(x + gap * (c + 0.5) - 5), n(yy)) for c in range(cols)), "#4e4a5c", 0.88))
        out.append(P("".join("M%s %sh14v3h-14Z" % (n(x + gap * (c + 0.5) - 7), n(yy + 22)) for c in range(cols)), trim))
        if lit:
            out.append(lit_windows(rng, x + gap * 0.5 - 5, yy, cols, 1, 10, 22, gap, 0, "#ffd88a", lit))
    out.append(R(x, base_y - 6, w, 6, dark(wall, 0.25), 0.5))
    return G(out)


@scene("lille", 1808)
def scene_lille(S, rng):
    haze = "#c8d0e0"
    sky(S, [(0, "#7a98c4"), (0.4, "#aec0dc"), (0.8, "#dce6f0"), (1, "#f2ece0")], 600)
    sun(S, 320, 200, 24, core="#ffffff", halo="#fff4d8", o=0.6)
    cloud(S, rng, 520, 170, 1.4, "#f2f6fa", "#b4c4da")
    cloud(S, rng, 1150, 110, 1.1, "#f2f6fa", "#b4c4da")
    cloud(S, rng, 1480, 260, 0.9, "#eef2f8", "#b0c0d8", o=0.9)
    cloud(S, rng, 140, 330, 0.8, "#f2f6fa", "#b4c4da", o=0.9)
    birds(S, rng, [(900, 250, 1.0), (940, 232, 0.8), (980, 258, 0.7)])
    S.add(skyline_blocks(rng, -20, W + 20, 560, 10, 36, "#b4c0d4", 24, 56))
    # belfry (Beffroi) - brick tower with a lantern spire
    bx, bb = 1220, 590
    br, jt = "#b8604a", "#7a3a30"
    S.add(brick_wall(S, bx - 70, bb - 360, 140, 360, br, jt))
    S.add(R(bx - 70, bb - 360, 24, 360, "#d08a6a", 0.4), R(bx + 30, bb - 360, 40, 360, "#7a3a30", 0.28))
    S.add(R(bx - 80, bb - 372, 160, 14, "#e6d6bc"), R(bx - 80, bb - 372, 160, 4, "#f6ead6"))
    S.add(window_grid(bx - 30, bb - 330, 1, 1, 22, 60, 0, 0, "#3a2a34", 0.85, arch=True), window_grid(bx - 30, bb - 230, 1, 1, 22, 60, 0, 0, "#3a2a34", 0.85, arch=True))
    S.add(C(bx, bb - 150, 20, "#f6ead6"), S_("M%s %sV%sM%s %sH%s" % (n(bx), n(bb - 150), n(bb - 164), n(bx), n(bb - 150), n(bx + 10)), "#3a2a34", 2.4))
    S.add(R(bx - 56, bb - 440, 112, 70, br), R(bx - 56, bb - 440, 20, 70, "#d08a6a", 0.4))
    S.add(window_grid(bx - 40, bb - 428, 3, 1, 14, 44, 30, 0, "#3a2a34", 0.85, arch=True))
    S.add(poly([(bx - 64, bb - 440), (bx, bb - 510), (bx + 64, bb - 440)], "#5e6e7c"))
    S.add(R(bx - 14, bb - 548, 28, 46, br), poly([(bx - 20, bb - 548), (bx, bb - 586), (bx + 20, bb - 548)], "#5e6e7c"))
    S.add(S_("M%s %sV%s" % (n(bx), n(bb - 586), n(bb - 620)), "#e8c35a", 2.4), C(bx, bb - 624, 5, "#e8c35a"))
    # flemish houses (left and right of the belfry)
    gab = []
    x = 20
    pals = [("#d9b58a", "#f4e8d0"), ("#c46a52", "#f2e0c8"), ("#e6c8a0", "#fff4e0"), ("#a85c48", "#f0dcc0"), ("#d8a47a", "#f6ead0")]
    while x < 1060:
        w = rng.uniform(80, 110)
        wall, trim = rng.choice(pals)
        gab.append(flemish(S, rng, x, 600, w, rng.uniform(150, 230), wall, trim, steps=rng.choice([3, 4, 5]), haze=haze, ht=0.1))
        x += w + rng.uniform(2, 6)
    S.add("".join(gab))
    x = 1330
    gab = []
    while x < 1640:
        w = rng.uniform(80, 110)
        wall, trim = rng.choice(pals)
        gab.append(flemish(S, rng, x, 600, w, rng.uniform(140, 210), wall, trim, steps=rng.choice([3, 4]), haze=haze, ht=0.1))
        x += w + rng.uniform(2, 6)
    S.add("".join(gab))
    # cobbled square
    S.add(poly([(0, 600), (W, 600), (W, 900), (0, 900)], S.vlin([(0, "#cfc8bc"), (1, "#a8a094")], 600, 900)))
    S.add(cobbles(rng, S, 0, W, 604, 900, 800, 560, "#8a8478", 0.3, rows=16))
    # market stalls with striped awnings + a fountain-less open square with bistro tables
    for sx, c1 in ((180, "#d94f4f"), (330, "#3a6ab8"), (1420, "#e8a030"), (1540, "#3a8a5a")):
        S.add(market_stall(S, rng, sx, 780, 110, c1, "#ffffff"))
    for tx_, ty_ in ((620, 800), (760, 840), (900, 800)):
        S.add(E(tx_, ty_ + 16, 30, 5, "#6a6a70", 0.2), R(tx_ - 2, ty_ - 14, 4, 30, "#4a4a56"), E(tx_, ty_ - 16, 24, 6, "#f4ecdc"))
        for dx in (-34, 34):
            S.add(R(tx_ + dx - 8, ty_ - 6, 16, 4, "#8a5a3a"), R(tx_ + dx - 7, ty_ - 6, 2, 22, "#4a3a30"), R(tx_ + dx + 5, ty_ - 6, 2, 22, "#4a3a30"))
    S.add(tree_round(rng, 770, 640, 150, fade_pal(GREENS["spring"], "#d0dcd4", 0.3)))
    calm_veil(S, "#f4f6fa", 0.2)
    vignette(S, "#2a3448", 0.16)


# ----------------------------------------------------------------------------------------------
# NANTES - evening, the white-stone Chateau des ducs with its moat, the Loire
# ----------------------------------------------------------------------------------------------
@scene("nantes", 1909)
def scene_nantes(S, rng):
    haze = "#b0a0c0"
    sky(S, [(0, "#2a3e7c"), (0.3, "#5a62a0"), (0.6, "#c88aa4"), (0.85, "#f6b890"), (1, "#fcd49c")], 600)
    glow(S, 420, 590, 380, "#ffb070", 0.5)
    sun(S, 420, 600, 28, core="#fff0c8", halo="#ffb070", o=0.9)
    stars = "".join("M%s %sh2v2h-2Z" % (n(rng.uniform(0, W)), n(rng.uniform(0, 200))) for _ in range(40))
    S.add(P(stars, "#fff6e0", 0.6))
    cloud(S, rng, 760, 220, 1.4, "#e8a8b0", "#6a5a98", "#f8cab4", bounce="#ffb08a", o=0.9)
    cloud(S, rng, 1300, 150, 1.0, "#d89cb0", "#5c5090", "#f6c0b4", bounce="#ffa88a", o=0.9)
    cloud(S, rng, 150, 330, 0.9, "#e0a4ac", "#7a609c", "#f8c8b4", bounce="#ffb890", o=0.9)
    S.add(ridge(rng, 500, [(16, 900), (7, 260)], "#7a6a9c", bottom=700))
    S.add(far_trees(rng, -20, 700, 540, 24, 40, "#5c5088", None, step=(16, 28)))
    # castle: pale tuffeau walls, big round towers with machicolations, red-slate roofs
    st, shd, lt = "#ecdcc4", "#bfaa92", "#fff0d8"
    lm = [R(480, 470, 900, 130, st), R(480, 470, 900, 130, S.vlin([(0, lt, 0.4), (1, shd, 0.5)], 470, 600))]
    lm.append(R(480, 462, 900, 10, "#d4c2a6"))
    lm.append(P("".join("M%s 462h18v-10h-18Z" % n(480 + k * 36) for k in range(25)), "#d4c2a6"))
    for tx_, tw, th in ((510, 76, 200), (1330, 76, 200), (900, 60, 150)):
        lm.append(R(tx_ - tw / 2, 600 - th, tw, th, st))
        lm.append(R(tx_ + tw * 0.1, 600 - th, tw * 0.4, th, shd, 0.55))
        lm.append(R(tx_ - tw / 2 - 5, 600 - th - 12, tw + 10, 16, "#d4c2a6"))
        lm.append(P("".join("M%s %sh6v7h-6Z" % (n(tx_ - tw / 2 - 5 + k * 12), n(600 - th - 2)) for k in range(int((tw + 10) / 12))), "#8a7a64", 0.6))
        lm.append(poly([(tx_ - tw / 2 - 10, 600 - th - 12), (tx_, 600 - th - 78), (tx_ + tw / 2 + 10, 600 - th - 12)], "#9a5a58"))
        lm.append(window_grid(tx_ - 8, 600 - th + 30, 1, 2, 12, 28, 0, 56, "#4a3a4a", 0.8, arch=True))
    lm.append(R(840, 520, 120, 80, "#9a8a76", 0.0))
    lm.append(P("M860 600V548Q900 508 940 548V600Z", "#3a2c44"))
    lm.append(window_grid(560, 500, 12, 1, 14, 36, 62, 0, "#4a3a4a", 0.8, arch=True))
    lm.append(lit_windows(rng, 560, 500, 12, 1, 14, 36, 62, 0, "#ffcf7a", 0.5))
    S.add(G(lm, 'id="lm"'))
    S.add(R(0, 600, W, 300, S.vlin([(0, "#f09a86"), (0.25, "#8a62a0"), (1, "#1e3066")], 600, 900)))
    reflect(S, "lm", 600, 900, "#3a4a86", 0.5, 34, rng)
    # town: slate roofs in dusk haze to the left
    houses = []
    x = -20
    while x < 460:
        w = rng.uniform(46, 70)
        houses.append(house(S, rng, x, 604, w, rng.uniform(50, 100), rng.choice(["#e8d8c0", "#dcc8b0", "#d0c0b0"]), rng.choice(["#566478", "#4c5a70"]), "#6a5a6a",
                            rh=w * rng.uniform(0.5, 0.7), haze=haze, ht=0.2, lit=0.5, flowers_=False, simple=True))
        x += w + rng.uniform(0, 4)
    S.add("".join(houses))
    # quay lamps + lit reflections
    for k in range(9):
        lx = 90 + k * 180
        S.add(R(lx - 2, 596, 4, 44, "#2a2438"), glow_dot(S, lx, 592, 22, "#ffd890", 0.8), C(lx, 592, 3.4, "#fff0c0"))
        S.add(S_("M%s %sV%s" % (n(lx), n(650), n(650 + rng.uniform(40, 90))), "#ffcf80", 3, 0.35, ' stroke-linecap="round" stroke-dasharray="12 7"'))
    ripple = "".join("M%s %sh%s" % (n(rng.uniform(0, W)), n(640 + (rng.random() ** 1.3) * 240), n(rng.uniform(30, 110))) for _ in range(60))
    S.add(S_(ripple, "#f6c4a8", 2.2, 0.28, ' stroke-linecap="round"'))
    S.add(P("M0 866Q400 848 800 862T1600 854V900H0Z", S.vlin([(0, "#2a3a62"), (1, "#18224a")], 840, 900)))
    S.add(tree_round(rng, 1500, 915, 340, ("#14203a", "#1c2c4c", "#2a4060", "#4a6a7a")), tree_round(rng, 70, 912, 220, ("#18264a", "#243658", "#34506e", "#587888")))
    calm_veil(S, "#d8b8d8", 0.1)
    vignette(S, "#101830", 0.34)


# ----------------------------------------------------------------------------------------------
# CANNES - festival palace with the red carpet, palms, yachts in the bay at sunset
# ----------------------------------------------------------------------------------------------
@scene("cannes", 2010)
def scene_cannes(S, rng):
    sky(S, [(0, "#3a6cc0"), (0.35, "#8aa8e0"), (0.65, "#f4c8b8"), (0.9, "#fcc890"), (1, "#fdd8a0")], 560)
    sun(S, 1300, 470, 36, core="#fff4d0", halo="#ffbc78", o=0.95)
    glow(S, 1300, 470, 520, "#ffa860", 0.4)
    cloud(S, rng, 520, 170, 1.3, "#ffd8c0", "#a890b8", "#fff0e0", bounce="#ffb890")
    cloud(S, rng, 1180, 120, 1.0, "#ffd0b8", "#a088b4", "#fff0e0", bounce="#ffb890")
    cloud(S, rng, 120, 320, 0.8, "#ffd8c0", "#a890b8", bounce="#ffb890", o=0.9)
    S.add(ridge(rng, 400, [(22, 700), (9, 240)], "#9a88b0", bottom=520))
    S.add(ridge(rng, 440, [(16, 600), (7, 200)], "#7c8aa8", bottom=520))
    # bay with yachts
    S.add(R(0, 440, W, 130, S.vlin([(0, "#f4b890"), (0.5, "#8a98c8"), (1, "#3a60a0")], 440, 570)))
    S.add(S_("".join("M%s %sh%s" % (n(1300 + rng.uniform(-110, 110)), n(448 + k * 8), n(rng.uniform(30, 120))) for k in range(14)), "#ffe4b0", 3, 0.5, ' stroke-linecap="round"'))
    for yx, yy_, ys in ((1215, 528, 0.8), (1385, 504, 0.55), (190, 524, 0.5)):
        S.add(sailing_boat(yx, yy_, ys, "#ffffff", "#fff6ec"))
    # the palace: modern broad block with a long colonnade and the red carpet stairs
    px, pb = 260, 600
    st = "#f4ead8"
    S.add(R(px, pb - 150, 880, 150, st), R(px + 560, pb - 150, 320, 150, "#d4c6ae", 0.55))
    S.add(R(px - 20, pb - 170, 920, 24, "#e2d4ba"), R(px - 20, pb - 170, 920, 5, "#fffaf0"))
    cols = "".join("M%s %sh14v100h-14Z" % (n(px + 30 + k * 56), n(pb - 120)) for k in range(15))
    S.add(P(cols, "#fffaf0"), P(cols, "#d4c6ae", 0.0))
    S.add(R(px + 20, pb - 130, 840, 100, "#3c3a5a", 0.0))
    S.add(R(px + 24, pb - 118, 832, 88, "#4a4668", 0.0))
    S.add(P("M%s %sh%sv88h%sZ" % (n(px + 24), n(pb - 118), n(832), n(-832)), "#58547a", 0.5))
    S.add(lit_windows(rng, px + 44, pb - 104, 14, 2, 22, 28, 56, 40, "#ffd88a", 0.55))
    S.add(poly([(px + 400, pb - 150), (px + 480, pb - 230), (px + 560, pb - 150)], "#e2d4ba"), R(px + 420, pb - 196, 120, 30, "#fffaf0", 0.6))
    S.add(R(px - 20, pb - 6, 920, 8, "#d4c6ae"))
    # red carpet stairs (perspective trapezoid) with steps
    S.add(poly([(px + 360, pb), (px + 520, pb), (px + 700, 900), (px + 180, 900)], S.vlin([(0, "#c22a38"), (1, "#8a1426")], pb, 900)))
    S.add(S_("".join("M%s %sH%s" % (n(px + 360 - (t * 180)), n(pb + t * (900 - pb)), n(px + 520 + t * 180)) for t in (0.1, 0.22, 0.36, 0.52, 0.7, 0.9)), "#e86a74", 2.4, 0.7))
    for sgn in (-1, 1):
        for k in range(7):
            t = k / 6
            ex = (px + 440) + sgn * (80 + t * 260 + 10)
            ey = pb + t * (900 - pb) * 0.95
            S.add(R(ex - 2, ey - 26 - t * 20, 4, 26 + t * 20, "#d8b848"), C(ex, ey - 28 - t * 20, 4 + t * 2, "#e8c85a"))
    S.add(S_("M%s %sL%s %sM%s %sL%s %s" % (n(px + 346), n(pb), n(px + 156), n(900), n(px + 534), n(pb), n(px + 724), n(900)), "#e8c85a", 3, 0.7))
    # palms along the Croisette
    for pxx, pyy, phh, ln in ((110, 890, 480, 18), (1130, 860, 400, -16), (1330, 880, 460, 12), (1520, 870, 380, -18), (60, 700, 300, 8)):
        S.add(E(pxx + 20, pyy, 52, 8, "#5a4a3a", 0.3))
        S.add(palm(rng, pxx, pyy, phh, ln, "#2a6a46", "#58a468"))
    S.add(R(0, 604, 250, 20, "#e8d8bc", 0.0))
    S.add(flowers(rng, 0, 200, 820, 900, 40, ["#ff8fa8", "#fff3b0", "#ffffff"]))
    calm_veil(S, "#fff0e0", 0.2)
    vignette(S, "#4a2a40", 0.22)


# ----------------------------------------------------------------------------------------------
# FRANCE MAP - stylised painted hexagon (equirectangular, cos(lat) corrected)
# ----------------------------------------------------------------------------------------------
MW, MH = 1000, 1250
LON0, LAT1 = -4.9, 52.9
COS0 = math.cos(math.radians(46.5))
MS = 94.0
MOX = (MW - 13.4 * COS0 * MS) / 2
MOY = 0.0

# City pins: Marseille, Cannes and Nizza are close together, so their pins are spread a little (stylised map) to stay tappable on a phone.
FR_CITIES = {
    "paris": (2.352, 48.857), "lyon": (4.835, 45.764), "marseille": (4.55, 43.40), "nizza": (7.40, 43.95), "strassburg": (7.752, 48.573),
    "bordeaux": (-0.579, 44.838), "toulouse": (1.444, 43.604), "lille": (3.058, 50.629), "nantes": (-1.553, 47.218), "cannes": (6.00, 43.80),
}
FR_ROUTE = ["paris", "lyon", "marseille", "nizza", "strassburg", "bordeaux", "toulouse", "lille", "nantes", "cannes"]

# (lon, lat) clockwise from Dunkirk: Belgian / German / Swiss / Italian border, Mediterranean coast, Spanish border, Atlantic and Channel coast.
FRANCE = [(2.55, 51.05), (3.10, 50.78), (3.60, 50.40), (4.20, 50.25), (4.80, 50.00), (4.85, 49.80), (5.40, 49.50), (5.80, 49.55), (6.15, 49.50), (6.37, 49.47),
          (7.00, 49.20), (7.60, 49.05), (8.20, 48.97), (8.00, 48.70), (7.80, 48.20), (7.60, 47.75), (7.55, 47.58), (7.00, 47.45), (6.60, 47.00), (6.40, 46.45),
          (6.10, 46.25), (6.80, 46.00), (6.85, 45.85), (7.10, 45.50), (6.75, 45.15), (7.00, 44.80), (6.75, 44.25), (7.20, 44.15), (7.50, 43.78),
          (7.27, 43.69), (6.90, 43.55), (6.60, 43.28), (6.20, 43.10), (5.93, 43.12), (5.40, 43.20), (5.00, 43.40), (4.60, 43.40), (4.20, 43.50), (3.50, 43.30),
          (3.10, 43.10), (3.05, 42.50), (2.40, 42.38), (1.70, 42.50), (0.70, 42.80), (-0.20, 42.78), (-0.75, 42.95), (-1.40, 43.05), (-1.78, 43.40),
          (-1.40, 44.00), (-1.20, 44.70), (-1.15, 45.55), (-1.15, 46.15), (-1.55, 46.40), (-2.15, 46.85), (-2.00, 47.10), (-2.55, 47.30), (-3.00, 47.55),
          (-3.50, 47.75), (-4.20, 47.80), (-4.35, 48.00), (-4.75, 48.35), (-4.50, 48.65), (-3.60, 48.80), (-3.00, 48.80), (-2.70, 48.55), (-2.00, 48.65),
          (-1.55, 48.70), (-1.60, 49.10), (-1.30, 49.40), (-1.90, 49.70), (-1.25, 49.70), (-0.90, 49.35), (-0.20, 49.30), (0.20, 49.50), (0.10, 49.70),
          (1.20, 50.05), (1.60, 50.20), (1.60, 50.80), (2.05, 51.00)]
CORSICA = [(8.60, 42.45), (9.35, 42.98), (9.50, 42.50), (9.40, 41.70), (9.15, 41.40), (8.80, 41.60), (8.55, 41.95)]
LOIRE = [(4.20, 44.85), (4.05, 45.50), (3.90, 46.10), (3.20, 46.60), (2.80, 47.00), (2.40, 47.50), (1.80, 47.80), (1.30, 47.50), (0.70, 47.40), (0.00, 47.35),
         (-0.60, 47.40), (-1.50, 47.20), (-2.20, 47.28)]
SEINE = [(4.70, 47.50), (3.60, 48.10), (3.00, 48.40), (2.50, 48.80), (2.35, 48.85), (1.90, 49.00), (1.40, 49.20), (1.10, 49.40), (0.60, 49.45), (0.20, 49.45)]
GARONNE = [(0.80, 42.85), (1.00, 43.30), (1.45, 43.60), (1.20, 44.00), (0.60, 44.20), (0.20, 44.60), (-0.40, 44.85), (-0.60, 45.05), (-0.90, 45.40), (-1.10, 45.55)]
RHONE = [(6.20, 46.20), (5.80, 45.80), (5.20, 45.75), (4.85, 45.75), (4.80, 45.20), (4.75, 44.70), (4.75, 44.20), (4.65, 43.90), (4.60, 43.60), (4.65, 43.40)]
RHINE_FR = [(7.55, 47.58), (7.60, 47.75), (7.80, 48.20), (8.00, 48.70), (8.20, 48.97)]
FR_FOREST = [(6.9, 48.1, 0.35, 0.4, 24), (-1.0, 44.2, 0.8, 0.7, 40), (1.6, 49.4, 0.4, 0.3, 14), (3.6, 47.4, 0.5, 0.3, 16), (5.8, 46.6, 0.4, 0.3, 14), (2.9, 44.7, 0.5, 0.3, 18)]
FR_DARK = [(6.8, 45.2, 0.8, 0.5), (2.9, 45.2, 0.9, 0.5), (0.5, 42.9, 1.4, 0.3), (6.9, 48.2, 0.5, 0.5), (4.8, 47.0, 0.6, 0.35), (6.0, 46.3, 0.5, 0.4)]
FR_LIGHT = [(1.5, 48.2, 1.6, 0.5), (-0.5, 46.5, 1.0, 0.5), (4.0, 49.4, 1.0, 0.3), (2.0, 44.0, 0.8, 0.3), (5.0, 44.0, 0.9, 0.3)]
UK = [(-5.5, 50.15), (-3.7, 50.25), (-2.0, 50.60), (-0.3, 50.78), (1.40, 51.12), (1.55, 53.6), (-5.5, 53.6)]
SEA_WEST = FRANCE[43:] + [(2.20, 51.30), (3.50, 51.45), (3.60, 53.6), (-8.0, 53.6), (-8.0, 43.55), (-5.0, 43.5), (-3.0, 43.4), (-1.78, 43.40)]
SEA_MED = [(7.50, 43.78), (7.27, 43.69), (6.90, 43.55), (6.60, 43.28), (6.20, 43.10), (5.93, 43.12), (5.40, 43.20), (5.00, 43.40), (4.60, 43.40), (4.20, 43.50),
           (3.50, 43.30), (3.10, 43.10), (3.05, 42.50), (3.25, 42.35), (3.20, 41.85), (2.30, 41.35), (1.00, 41.00), (1.00, 38.5), (10.2, 38.5), (10.2, 44.2),
           (9.5, 44.35), (8.60, 44.40), (8.00, 43.88)]


def fproj(lon, lat):
    return MOX + (lon - LON0) * COS0 * MS, MOY + (LAT1 - lat) * MS


def fpts(seq):
    return [fproj(lo, la) for lo, la in seq]


def build_fr_map():
    rng = random.Random(5252)
    S = Svg(MW, MH)
    fr = fpts(FRANCE)
    fr_d = smooth(fr) + "Z"
    gclip = S.clip(fr_d)
    S.add(R(0, 0, MW, MH, S.vlin([(0, "#e6e2c6"), (0.5, "#dfdcbc"), (1, "#d8d4b2")], 0, MH)))
    S.defs.append('<radialGradient id="blot"><stop offset="0" stop-color="#ffffff" stop-opacity="0.7"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></radialGradient>')
    S.defs.append('<radialGradient id="blotd"><stop offset="0" stop-color="#5f8a4a" stop-opacity="0.5"/><stop offset="1" stop-color="#5f8a4a" stop-opacity="0"/></radialGradient>')
    S.defs.append('<radialGradient id="blotl"><stop offset="0" stop-color="#f2f6c4" stop-opacity="0.75"/><stop offset="1" stop-color="#f2f6c4" stop-opacity="0"/></radialGradient>')
    for _ in range(14):
        S.add('<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="url(#blot)" opacity="0.5"/>' % (n(rng.uniform(0, MW)), n(rng.uniform(0, MH)), n(rng.uniform(80, 190)), n(rng.uniform(50, 120))))
    # seas, England, Corsica
    sea = S.lin([(0, "#a9dcea"), (0.5, "#86c6e0"), (1, "#6bb0d6")], 0, 0, MW * 0.5, MH)
    west, med = fpts(SEA_WEST), fpts(SEA_MED)
    S.add(P(smooth(west) + "Z", sea), P(smooth(med) + "Z", sea))
    for sp in (west, med):
        waves, cnt, tries = "", 0, 0
        while cnt < 60 and tries < 900:
            tries += 1
            x, y = rng.uniform(0, MW), rng.uniform(0, MH)
            if in_poly(x, y, sp):
                waves += "M%s %sq4 -4 8 0q4 4 8 0" % (n(x), n(y))
                cnt += 1
        S.add(S_(waves, "#ffffff", 1.5, 0.55, ' stroke-linecap="round"'))
    uk = fpts(UK)
    S.add(P(smooth(uk) + "Z", "#dfe3be"), P(smooth(uk) + "Z", "none", 1, ' stroke="#f4fbf2" stroke-width="3" stroke-opacity="0.7"'))
    cors = fpts(CORSICA)
    S.add(S_(smooth(cors + [cors[0]]), "#f2f8e2", 12, 0.7, ' stroke-linejoin="round"'))
    S.add(P(smooth(cors + [cors[0]]) + "Z", S.lin([(0, "#d9e8a8"), (1, "#b2cf86")], 0, 0, 80, 120)))
    # France: land with painted layers
    S.add(S_(fr_d, "#f2f8e2", 16, 0.7, ' stroke-linejoin="round"'))
    S.add(P(fr_d, S.lin([(0, "#d9e8a8"), (0.45, "#c6dc92"), (1, "#b2cf86")], 0, 0, MW * 0.2, MH)))
    layers = []
    for lo, la, rx, ry in FR_LIGHT:
        x, y = fproj(lo, la)
        layers.append('<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="url(#blotl)"/>' % (n(x), n(y), n(rx * COS0 * MS), n(ry * MS)))
    for lo, la, rx, ry in FR_DARK:
        x, y = fproj(lo, la)
        layers.append('<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="url(#blotd)"/>' % (n(x), n(y), n(rx * COS0 * MS), n(ry * MS)))
    for pts_, w1, w2 in ((LOIRE, 6.0, 2.2), (SEINE, 5.0, 1.9), (GARONNE, 5.0, 1.9), (RHONE, 5.4, 2.0), (RHINE_FR, 4.4, 1.6)):
        d = smooth(fpts(pts_))
        layers.append(S_(d, "#5fa8d6", w1, 0.95, ' stroke-linecap="round" stroke-linejoin="round"'))
        layers.append(S_(d, "#bfe4f4", w2, 0.9, ' stroke-linecap="round" stroke-linejoin="round"'))
    mounds, mounds_hi = "", ""
    for lo, la, rx, ry in FR_DARK:
        x0_, y0_ = fproj(lo, la)
        for _ in range(9):
            a, r = rng.uniform(0, TAU), math.sqrt(rng.random())
            mx, my = x0_ + math.cos(a) * r * rx * COS0 * MS * 0.9, y0_ + math.sin(a) * r * ry * MS * 0.9
            mounds += "M%s %sq9 -12 18 0Z" % (n(mx), n(my))
            mounds_hi += "M%s %sq5 -9 9 -9" % (n(mx + 1), n(my - 1))
    layers.append(P(mounds, "#8fb36a", 0.8))
    layers.append(S_(mounds_hi, "#e8f2b8", 1.6, 0.8, ' stroke-linecap="round"'))
    for lo, la, rx, ry, cnt in FR_FOREST:
        x, y = fproj(lo, la)
        layers.append(mini_pines(rng, x, y, rx * COS0 * MS * 1.3, ry * MS * 1.3, cnt, "#2c6a45", "#5a9d5b"))
    # lavender / vineyard hints in the south
    for lo, la in ((5.4, 43.9), (5.9, 44.2), (-0.3, 44.9), (0.0, 45.0), (4.9, 46.2)):
        x, y = fproj(lo, la)
        layers.append(S_("".join("M%s %sl%s %s" % (n(x + k * 7), n(y), n(-5), n(18)) for k in range(7)), "#a77ac8" if la < 44.5 and lo > 4 else "#6a8a3a", 2.6, 0.7, ' stroke-linecap="round"'))
    S.add(G(layers, 'clip-path="%s"' % gclip))
    # borders (dashed, old-map style) on the land sides, coast glow on the sea sides
    S.add(S_(smooth(fpts(FRANCE[:28])), "#a8884e", 2.2, 0.75, ' stroke-dasharray="9 5" stroke-linecap="round" stroke-linejoin="round"'))
    S.add(S_(smooth(fpts(FRANCE[39:44])), "#a8884e", 2.2, 0.75, ' stroke-dasharray="9 5" stroke-linecap="round" stroke-linejoin="round"'))
    S.add(S_(smooth(fpts(FRANCE[28:40])), "#8fb06a", 2.4, 0.9, ' stroke-linejoin="round"'))
    S.add(S_(smooth(fpts(FRANCE[43:] + [FRANCE[0]])), "#8fb06a", 2.4, 0.9, ' stroke-linejoin="round"'))
    # Pyrenees (south-west) and Alps (south-east): painted ranges
    far, snow = "#b3bfd8", "#ffffff"
    for lo, la, hw, top_off in ((-0.5, 42.62, 42, 62), (0.5, 42.62, 46, 70), (1.5, 42.55, 42, 62), (2.4, 42.45, 38, 54)):
        x, y = fproj(lo, la)
        S.add(mountain(rng, x, y - top_off, hw, y + 14, far, "#8c9cc2", snow, "#d4d8ea", sd=0.4))
    for lo, la, hw, top_off in ((6.75, 45.8, 42, 70), (7.1, 45.3, 46, 76), (6.85, 44.65, 40, 62), (6.45, 45.1, 38, 56)):
        x, y = fproj(lo, la)
        S.add(mountain(rng, x, y - top_off, hw, y + 12, far, "#8c9cc2", snow, "#d4d8ea", sd=0.38))
    # ships, clouds, compass
    for sx, sy, ss in ((110, 640, 1.1), (140, 330, 0.9), (330, 90, 0.9), (880, 1180, 1.0), (500, 1195, 0.9)):
        S.add(sailboat(sx, sy, ss))
    for cx_, cy_, cs in ((920, 120, 0.55), (860, 330, 0.5), (110, 1010, 0.6)):
        cloud(S, rng, cx_, cy_, cs, "#ffffff", "#d3deea", "#ffffff", o=0.8)
    S.add(compass_rose(110, 1130, 62))
    S.add(R(0, 0, MW, MH, S.rad([(0.62, "#8a6a3a", 0), (1, "#8a6a3a", 0.26)], MW / 2, MH / 2, 820)))
    S.add('<rect x="12" y="12" width="976" height="1226" rx="22" fill="none" stroke="#8a6a3a" stroke-opacity="0.45" stroke-width="3"/>')
    S.add('<rect x="22" y="22" width="956" height="1206" rx="16" fill="none" stroke="#8a6a3a" stroke-opacity="0.25" stroke-width="1.4"/>')
    return S


def write_fr_map():
    os.makedirs(SCENE_DIR, exist_ok=True)
    data = build_fr_map().render()
    with open(os.path.join(SCENE_DIR, "map-frankreich.svg"), "w", encoding="utf-8", newline="\n") as f:
        f.write(data)
    cities = {}
    for slug in FR_ROUTE:
        lon, lat = FR_CITIES[slug]
        x, y = fproj(lon, lat)
        cities[slug] = {"lon": lon, "lat": lat, "x": round(x / MW * 100, 1), "y": round(y / MH * 100, 1)}
    cities["route"] = list(FR_ROUTE)
    os.makedirs(os.path.dirname(JSON_FR), exist_ok=True)
    with open(JSON_FR, "w", encoding="utf-8", newline="\r\n") as f:
        json.dump(cities, f, indent=2, ensure_ascii=False)
        f.write("\n")
    return len(data.encode("utf-8"))


def main(argv):
    only = [a for a in argv if a != "map"] or None
    do_scenes = not argv or only
    if do_scenes:
        for slug, (fn, seed) in FR_SCENES.items():
            if only and slug not in only:
                continue
            S = Svg()
            fn(S, random.Random(seed))
            print("%-12s %7d bytes" % (slug, save_scene(slug, S)))
    if not argv or "map" in argv:
        print("%-12s %7d bytes" % ("map", write_fr_map()))


if __name__ == "__main__":
    main(sys.argv[1:])
