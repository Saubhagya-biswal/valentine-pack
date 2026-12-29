"""Draws one finished card (or its answer version) on a ReportLab canvas."""
import json
import math
import random
import warnings
from functools import lru_cache

from reportlab.lib.colors import HexColor

from config import DATA
from generators.decoder_generator import generate_decoder
from generators.maze_generator import STEPS, generate_maze
from generators.scene_generator import build_differences, build_hidden_objects
from generators.word_search_generator import generate_word_search
from rendering.icons import goal, icon, target
from rendering.pen import BOLD, NAVY, SEMI, WHITE, Pen, register_fonts, star_points, width
from utils.images import prepare

with warnings.catch_warnings():      # pdfrw is old and prints harmless notes on new Python
    warnings.simplefilter("ignore")
    from pdfrw import PdfReader
    from pdfrw.buildxobj import pagexobj
    from pdfrw.toreportlab import makerl

W, H = 280.0, 371.0      # card design units (1 unit = 1 point at full size)
EDGE = 7.0               # rainbow frame width
SCENE = (12.0, 86.0, 256.0, 178.0)   # hidden-object scene box
PANEL = (124.0, 184.0)               # spot-the-difference panel
THEMES = json.loads((DATA / "themes.json").read_text(encoding="utf-8"))
RAINBOW = THEMES["brand"]["rainbow"]
ANSWER = "#E5007E"


def load_all_cards(size="US_Letter"):
    """All 36 cards. The A4 edition uses British spelling where a card has 'a4' text."""
    d = json.loads((DATA / "cards.json").read_text(encoding="utf-8"))
    for c in d["cards"]:
        c["greeting"] = d["greeting"]
        if size == "A4":
            c.update(c.get("a4", {}))
    return d["cards"]


def load_cards():
    """The five demo cards."""
    names = json.loads((DATA / "sample_cards.json").read_text(encoding="utf-8"))
    return [{**c, "file": names[c["id"]]} for c in load_all_cards() if c["id"] in names]


def build_puzzle(card):
    z, t = card["puzzle"], card["type"]
    if t == "maze":
        n, last = z["cols"], z["rows"] - 1
        start, end = ((n - 2, 0), (0, last)) if z["flip"] else ((1, 0), (n - 1, last))
        return generate_maze(n, z["rows"], z["seed"], start, end)
    if t == "decoder":
        return generate_decoder(z["answer"], z["symbols"], z["decoys"], z["seed"])
    if t == "wordsearch":
        return generate_word_search(z["words"], z["size"], z["seed"])
    if t == "difference":
        return build_differences(z["props"], z["count"])
    if t == "hidden":
        return build_hidden_objects(z["objects"], z["count"], SCENE[2], SCENE[3])
    if t == "riddle":
        return {"answer": z["answer"], "riddle": z["riddle"]}
    raise ValueError(f"Unknown card type: {t}")


# ---------- shared parts ----------

def wave(top, amp=5.0, n=7):
    """Points of the scalloped edge under the coloured header, left to right."""
    pts = []
    for i in range(n * 12 + 1):
        t = i / 12
        pts.append((W * i / (n * 12), top + amp * abs(math.sin(math.pi * t))))
    return pts


def background(p, th, cx, cy, seed, header, confetti=True):
    """White card (saves ink) with a bright sun-ray header and a little confetti."""
    p.rect(0, 0, W, H, fill=WHITE)
    if p.ink:
        return
    edge = wave(header)
    p.c.saveState()
    path = p.c.beginPath()
    path.moveTo(0, 0)
    for x, y in edge:
        path.lineTo(x, -y)
    path.lineTo(W, 0)
    path.close()
    p.c.clipPath(path, stroke=0, fill=0)
    p.c.linearGradient(0, 0, 0, -header - 6, (HexColor(th["bg"][0]), HexColor(th["bg"][1])))
    for i in range(0, 24, 2):
        a, b = math.radians(i * 15), math.radians(i * 15 + 15)
        p.poly([(cx, cy), (cx + 600 * math.cos(a), cy + 600 * math.sin(a)), (cx + 600 * math.cos(b), cy + 600 * math.sin(b))],
               fill=th["ray"], alpha=.75)
    p.c.restoreState()
    p.line(edge, NAVY, 1.5)
    if confetti:
        rng = random.Random(seed)
        for i in range(46):
            x, y, r = rng.uniform(10, W - 10), rng.uniform(10, H - 10), rng.uniform(1.6, 3)
            col = RAINBOW[i % 6]
            if i % 3 == 0:
                p.circle(x, y, r, fill=col, line=WHITE, lw=.7)
            else:
                a = rng.uniform(0, math.pi)
                dx, dy = r * 1.7 * math.cos(a), r * 1.7 * math.sin(a)
                p.line([(x - dx, y - dy), (x + dx, y + dy)], WHITE, 3.6)
                p.line([(x - dx, y - dy), (x + dx, y + dy)], col, 2.3)


def frame(p):
    """Rainbow stripes round the edge, straight outside for easy cutting."""
    if p.ink:
        p.rect(3.2, 3.2, W - 6.4, H - 6.4, 9, line=NAVY, lw=1.1)
        p.rect(EDGE, EDGE, W - 2 * EDGE, H - 2 * EDGE, 9, line=NAVY, lw=.7)
        return
    n_x, n_y = 18, 24
    sx, sy = W / n_x, H / n_y
    k = 0
    for i in range(n_x):
        p.rect(i * sx, 0, sx + .2, EDGE, fill=RAINBOW[k % 6]); k += 1
    for i in range(n_y):
        p.rect(W - EDGE, i * sy, EDGE, sy + .2, fill=RAINBOW[k % 6]); k += 1
    for i in range(n_x):
        p.rect(W - (i + 1) * sx, H - EDGE, sx + .2, EDGE, fill=RAINBOW[k % 6]); k += 1
    for i in range(n_y):
        p.rect(0, H - (i + 1) * sy, EDGE, sy + .2, fill=RAINBOW[k % 6]); k += 1
    p.rect(EDGE, EDGE, W - 2 * EDGE, H - 2 * EDGE, 9, line=WHITE, lw=2.4)


def greeting(p, card, cx, y):
    p.text(card["greeting"], cx, y, SEMI, 9, NAVY if card["theme"] in ("jungle", "lime") else WHITE, "center", (14, W - 28), "greeting")


def footer(p, card, w=W - 26.0, x=13.0):
    """To and From lines. The spaces are remembered so a PDF can make them typable."""
    y, h = 320.0, 39.0
    p.rect(x, y + 1.6, w, h, 9, fill=NAVY)
    p.rect(x, y, w, h, 9, fill=WHITE, line=NAVY, lw=1.4)
    for label, base in (("To", y + 15.2), ("From", y + 32.8)):
        p.text(label + ":", x + 8, base, SEMI, 12.5, NAVY, name=label.lower())
        p.line([(x + 45, base + 1.4), (x + w - 32, base + 1.4)], NAVY, 1.1, dash=(1, 3))
        p.fields[label] = (x + 45, base - 13.2, w - 77, 14.6)
    p.circle(x + w - 16, y + h / 2, 10, fill="#FFD43B", line=NAVY, lw=1.2)
    p.text(card["id"], x + w - 16, y + h / 2 + 3.6, BOLD, 10, NAVY, "center", name="card number")


@lru_cache(maxsize=None)
def _vector(path, stamp):
    return pagexobj(PdfReader(path).pages[0])


def ring(p, x, y, r):
    """Answer circle."""
    pts = [(x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a))) for a in range(0, 361, 10)]
    p.line(pts, ANSWER, 3, keep=True)


def art(p, card, path, x, y, w, h, seat="bottom"):
    """Place the picture inside the box, keeping its shape."""
    vec = path.with_suffix(".pdf")      # our own drawings also exist as vector: sharp at any size
    clear = card["art"].get("clear", {}).get(path.stem, ())
    boost = None if vec.is_file() else THEMES["brand"]["picture_boost"]
    f, dpi, iw, ih, used = prepare(path, card["art"]["mode"], w, h, boost=boost, clear=clear, ink=p.ink, dpi=400)
    ax, ay = x + (w - iw) / 2, y + (h - ih if seat == "bottom" else (h - ih) / 2)
    p.style()
    if vec.is_file() and not p.ink:
        x_obj = _vector(str(vec), vec.stat().st_mtime_ns)
        vw, vh = float(x_obj.BBox[2]), float(x_obj.BBox[3])
        k = iw / ((used[2] - used[0]) * vw)
        p.c.saveState()
        p.clip_rect(ax, ay, iw, ih)
        p.c.translate(ax - used[0] * vw * k, -ay - ih - (1 - used[3]) * vh * k)
        p.c.scale(k, k)
        p.c.doForm(makerl(p.c, x_obj))
        p.c.restoreState()
    else:
        p.c.drawImage(str(f), ax, -ay - ih, iw, ih, mask="auto")
    p.art.append({"file": str(f), "box": [ax, ay, ax + iw, ay + ih], "dpi": round(dpi), "mode": card["art"]["mode"]})
    return ax, ay, iw, ih


# ---------- card 1: maze ----------

def leaf(p, x, y, size, rot, color):
    a = math.radians(rot)
    t = lambda u, v: (x + size * (u * math.cos(a) - v * math.sin(a)), y + size * (u * math.sin(a) + v * math.cos(a)))
    p.curve(t(0, 0), [(*t(.25, -.42), *t(.75, -.4), *t(1, 0)), (*t(.75, .4), *t(.25, .42), *t(0, 0))], fill=color, line="#0B7A55", lw=1.2)
    p.line([t(.08, 0), t(.82, 0)], "#0B7A55", 1)


def draw_maze(p, card, th, z, path, solution):
    cfg = card["puzzle"]
    flip = cfg["flip"]
    mx = lambda x: W - x if flip else x
    background(p, th, mx(62), 66, int(card["id"]) * 3, 116)
    if card["id"] == "01":
        for x, y, s, r, c in ((280, 8, 44, 118, "#17B978"), (284, 4, 40, 158, "#3DCF8E"), (0, 100, 34, -22, "#17B978"), (0, 114, 28, 14, "#3DCF8E")):
            leaf(p, x, y, s, r, c)
    greeting(p, card, mx(186), 24)
    p.headline(card["headline"][0], mx(186), 50, 27, th["letters"], 150)
    p.headline(card["headline"][1], mx(186), 80, 31, th["letters"], 156)
    p.pill(card["instruction"], mx(189), 93, 19, th["pill"], th["pill_text"], 11 if len(card["instruction"]) < 27 else 10.2, 168)
    s = 27.0
    x0, y0 = (W - z["cols"] * s) / 2, 134.0
    mw, mh = z["cols"] * s, z["rows"] * s
    at = lambda c: (x0 + (c[0] + .5) * s, y0 + (c[1] + .5) * s)
    p.rect(x0 - 6, y0 - 3, mw + 12, mh + 10, 13, fill=cfg["edge"])
    p.rect(x0 - 6, y0 - 6, mw + 12, mh + 10, 13, fill=cfg["hedge"], line=cfg["edge"], lw=1.6)
    rng = random.Random(5)
    start, end = at(z["start"]), at(z["end"])
    ways = [[(start[0], y0 - 13), start], [end, (end[0], y0 + mh + 16)]]
    for cell, dirs in z["open"].items():
        for d in dirs:
            if d in "SE":
                ways.append([at(cell), at((cell[0] + STEPS[d][0], cell[1] + STEPS[d][1]))])
    for lw, col in ((20.4 if not p.ink else 19, cfg["edge"]), (17.0, WHITE)):
        for a, b in ways:
            p.line([a, b], col, lw)
    if not p.ink:
        for gx in range(1, z["cols"]):
            for gy in range(1, z["rows"]):
                if rng.random() < .55:
                    p.circle(x0 + gx * s, y0 + gy * s, 2.7, fill=RAINBOW[rng.randrange(6)], line=WHITE, lw=.8)
    aw = cfg.get("art_width", 104)
    art(p, card, path, 11 if not flip else W - 11 - aw, 21, aw, 106)
    p.poly([(start[0] - 5, y0 - 3), (start[0] + 5, y0 - 3), (start[0], y0 + 5)], fill="#FF5A5F", line=NAVY, lw=1)
    goal(p, cfg["goal"], end[0] + (1 if flip else -1), y0 + mh + 34, 17)
    footer(p, card, w=204, x=W - 217 if flip else 13)
    if solution:
        p.line([(start[0], y0 + 8)] + [at(c) for c in z["solution"]] + [(end[0], y0 + mh + 8)], ANSWER, 4, keep=True)
    return {"passage_pt": 17}


# ---------- card 2: decoder ----------

def draw_decoder(p, card, th, z, path, solution):
    space = card["theme"] == "space"
    background(p, th, 140, 60, int(card["id"]) * 5, 92, confetti=not space)
    if space:
        rng = random.Random(4)
        for i in range(0 if p.ink else 34):
            x, y, r = rng.uniform(12, W - 12), rng.uniform(12, 86), rng.uniform(.8, 2.8)
            if i % 3:
                p.circle(x, y, r * .55, fill=["#FFFFFF", "#FFE98A", "#8FF5FF"][i % 3])
            else:
                p.poly([(x + (r * 1.7 if j % 2 == 0 else r * .45) * math.cos(j * math.pi / 4), y + (r * 1.7 if j % 2 == 0 else r * .45) * math.sin(j * math.pi / 4)) for j in range(8)], fill="#FFE98A")
        for x, y, k, q in ((30, 116, "sun", 9), (40, 170, "sun", 8), (250, 176, "comet", 8), (236, 112, "comet", 8)):
            icon(p, k, x, y, q)
        p.circle(272, 134, 22, fill="#FF6FA5", line=NAVY, lw=1.5)
        p.circle(264, 127, 5, fill="#FFA9CB"); p.circle(268, 143, 3.4, fill="#D94A85")
        p.circle(8, 148, 21, fill="#2ED3A0", line=NAVY, lw=1.5)
        p.circle(14, 141, 4.6, fill="#8CF5D2"); p.circle(16, 156, 3, fill="#12A67B")
    greeting(p, card, W / 2, 22)
    p.headline(card["headline"][0], W / 2, 47, 27, th["letters"], 236, lw=7)
    p.headline(card["headline"][1], W / 2, 77, 30, th["letters"], 236, lw=7)
    art(p, card, path, 48, 86, 184, 102, "middle")
    p.pill(card["instruction"], W / 2, 190, 20, th["pill"], th["pill_text"], 12.5, 240)
    # key: one bright tile per symbol
    p.rect(13, 216, 254, 44, 10, fill=WHITE, line=NAVY, lw=1.5)
    n = len(z["key"])
    tw = 250 / n
    for i, (sym, letter) in enumerate(z["key"]):
        x = 15 + tw * i
        p.rect(x + 1.2, 218.6, tw - 2.4, 38.8, 7, fill=["#FF9CA3", "#FFC078", "#FFE566", "#7FE8B8", "#8FC0FF", "#C0A2FF"][i % 6])
        icon(p, sym, x + tw / 2, 230.5, 9)
        p.text(letter, x + tw / 2, 254.6, BOLD, 13, NAVY, "center", name=f"key {letter}")
    # code and answer boxes
    m = len(z["code"])
    cw = min(40, 250 / m)
    bw = min(30, cw - 4)
    x0 = (W - m * cw) / 2
    for i, sym in enumerate(z["code"]):
        if sym is None:
            continue
        cx = x0 + cw * (i + .5)
        p.circle(cx, 274.5, 11.6, fill=WHITE, line=RAINBOW[i % 6], lw=2)
        icon(p, sym, cx, 274.5, 8.6)
        p.rect(cx - bw / 2, 288.5, bw, 26, 6, fill=WHITE, line=RAINBOW[i % 6], lw=2.6)
        if solution:
            p.text(z["answer"][i], cx, 308.5, BOLD, 19, ANSWER, "center", name="answer")
    footer(p, card)
    return {"answer_box_pt": 26}


# ---------- card 3: spot the difference ----------

def draw_prop(p, k, v):
    x, y, r = k["x"], k["y"], k["r"]
    if v is None:
        return
    if k["kind"] == "icon":
        icon(p, v, x, y, r)
    elif k["kind"] == "balloon":
        p.line([(x, y + r * .75), (x - 3, y + r * 1.15), (x + 2, y + r * 1.5)], NAVY, 1.1)
        p.ellipse(x, y - r * .1, r * .74, r * .86, fill=v, line=NAVY, lw=1.4)
        p.ellipse(x - r * .28, y - r * .45, r * .13, r * .22, fill=WHITE, alpha=.8)
        p.poly([(x - 2.6, y + r * .92), (x + 2.6, y + r * .92), (x, y + r * .7)], fill=v, line=NAVY, lw=1)
    elif k["kind"] == "cup":
        if v == "straw":
            p.line([(x + 1, y - 4), (x + 4, y - 16), (x + 9.5, y - 18)], NAVY, 4.4)
            p.line([(x + 1, y - 4), (x + 4, y - 16), (x + 9.5, y - 18)], "#FF5A5F", 2.4)
        p.poly([(x - 9, y - 7), (x + 9, y - 7), (x + 6.6, y + 15), (x - 6.6, y + 15)], fill="#6FD3FF", line=NAVY, lw=1.4)
        p.rect(x - 10.5, y - 10, 21, 4.6, 2.2, fill=WHITE, line=NAVY, lw=1.3)
        p.circle(x, y + 4.5, 4, fill="#FFD43B", line=NAVY, lw=1)
    elif k["kind"] == "mushroom":
        p.rect(x - 4, y, 8, 10.5, 3, fill="#FFF6E0", line=NAVY, lw=1.3)
        p.curve((x - 11.5, y + 2), [(x - 11, y - 14, x + 11, y - 14, x + 11.5, y + 2)], fill=v, line=NAVY, lw=1.4)
        for dx, dy, q in ((-5, -3.4, 2), (1.5, -6.2, 2.2), (6.2, -1.8, 1.6)):
            p.circle(x + dx, y + dy, q, fill=WHITE)
    elif k["kind"] == "bunting":
        w = PANEL[0]
        p.line([(3, 7), (w * .5, 13), (w - 3, 7)], NAVY, 1.2)
        for i in range(7):
            fx = 10 + i * (w - 20) / 6
            fy = 7 + 6 * (1 - abs(fx - w / 2) / (w / 2))
            p.poly([(fx - 7, fy), (fx + 7, fy), (fx, fy + 13)], fill=RAINBOW[i % 6], line=NAVY, lw=1.1)
    else:
        raise ValueError(k["kind"])


def scenery(p, kind, w, h):
    """Simple background behind the character."""
    top, low = {"party": ("#7FD4FF", "#E2F6FF"), "grass": ("#7FD4FF", "#E9FAFF"), "night": ("#3A17B8", "#8F6BFF"), "beach": ("#6FD0FF", "#DDF7FF")}[kind]
    p.gradient(0, 0, w, h, top, low)
    if not p.ink and kind != "night":
        for i in range(0, 16, 2):
            a, b = math.radians(i * 22.5), math.radians(i * 22.5 + 22.5)
            p.poly([(62, 105), (62 + 200 * math.cos(a), 105 + 200 * math.sin(a)), (62 + 200 * math.cos(b), 105 + 200 * math.sin(b))], fill=WHITE, alpha=.35)
    g = h - 38
    if kind == "party":
        p.rect(-2, g, w + 4, 42, fill="#FFE066")
        for i in range(0 if p.ink else 12):
            for j in range(3):
                if (i + j) % 2:
                    p.rect(i * 10.4, g + j * 13, 10.4, 13, fill="#FFB62E")
        p.line([(0, g), (w, g)], NAVY, 1.3)
    elif kind == "grass":
        p.curve((-4, g + 8), [(30, g - 12, 80, g - 6, w + 4, g + 4), (w + 4, h + 4, w + 4, h + 4, w + 4, h + 4), (0, h + 4, 0, h + 4, -4, h + 4)], fill="#4FD66B", line=NAVY, lw=1.3)
    elif kind == "night":
        for x, y in ((40, 14), (76, 24), (10, 58), (114, 70), (112, 120), (8, 132), (60, 8)):
            p.circle(x, y, 1.1, fill=WHITE)
        p.curve((-4, g + 8), [(30, g - 10, 90, g - 10, w + 4, g + 8), (w + 4, h + 4, w + 4, h + 4, w + 4, h + 4), (0, h + 4, 0, h + 4, -4, h + 4)], fill="#FFB347", line=NAVY, lw=1.3)
        for x, y, q in ((48, g + 14, 5), (76, g + 22, 4), (60, g + 30, 3)):
            p.ellipse(x, y, q, q * .55, fill="#E8892B")
    else:
        p.rect(-2, g - 22, w + 4, 30, fill="#1E9BE8", line=NAVY, lw=1.1)
        p.curve((-4, g), [(30, g - 9, 90, g + 6, w + 4, g - 4), (w + 4, h + 4, w + 4, h + 4, w + 4, h + 4), (0, h + 4, 0, h + 4, -4, h + 4)], fill="#FFD98A", line=NAVY, lw=1.3)


def difference_panel(p, card, z, path, side):
    """One picture, drawn with its top-left corner at (0, 0)."""
    w, h = PANEL
    p.c.saveState()
    p.clip_rect(0, 0, w, h, 11)
    scenery(p, card["puzzle"]["scene"], w, h)
    for k in z["props"]:
        if k["kind"] == "bunting":
            draw_prop(p, k, k[side])
    art(p, card, path, 9, 36, w - 18, 137)
    for k in z["props"]:
        if k["kind"] != "bunting":
            draw_prop(p, k, k[side])
    p.c.restoreState()
    p.rect(0, 0, w, h, 11, line=NAVY, lw=2)


def draw_difference(p, card, th, z, path, solution):
    background(p, th, 140, 60, int(card["id"]), 103)
    greeting(p, card, W / 2, 22)
    p.headline(card["headline"][0], W / 2, 48, 28, th["letters"], 236)
    p.headline(card["headline"][1], W / 2, 80, 32, th["letters"], 242)
    p.pill(card["instruction"], W / 2, 93, 21, th["pill"], th["pill_text"], 13, 244)
    boxes = ((13, 124), (143, 124))
    for (x, y), side in zip(boxes, "ab"):
        p.rect(x - 2.5, y - 2.5, PANEL[0] + 5, PANEL[1] + 7, 13, fill=WHITE)
        n = len(p.art)
        p.c.saveState()
        p.c.translate(x, -y)
        difference_panel(p, card, z, path, side)
        if solution:
            for s in z["solution"]:
                ring(p, s["x"], s["y"], s["r"] + 3)
        p.c.restoreState()
        for a in p.art[n:]:
            b = a["box"]
            a["box"] = [b[0] + x, b[1] + y, b[2] + x, b[3] + y]
    footer(p, card)
    return {}


# ---------- card 4: word search ----------

def weed(p, x, y, h, color, flip=1):
    p.curve((x - 4, y), [(x - 14 * flip, y - h * .35, x + 10 * flip, y - h * .6, x - 2 * flip, y - h),
                         (x + 18 * flip, y - h * .6, x - 2 * flip, y - h * .3, x + 6, y)], fill=color, line=NAVY, lw=1.1)


def draw_wordsearch(p, card, th, z, path, solution):
    cfg, two = card["puzzle"], len(card["headline"]) == 2
    background(p, th, 140, 40, int(card["id"]), 82 if two else 60, confetti=not cfg.get("sea"))
    if cfg.get("sea"):
        for x, y, r in ((24, 84, 6), (36, 102, 3.4), (254, 82, 7), (262, 102, 4), (240, 94, 2.8), (22, 128, 4.4), (256, 128, 5.4)):
            p.circle(x, y, r, fill="#7FD8FF", line="#0A5BE0", lw=1.2)
        p.curve((0, 312), [(70, 294, 120, 314, 180, 302), (220, 295, 250, 298, 280, 304), (280, 340, 280, 360, 280, 371),
                           (180, 371, 90, 371, 0, 371)], fill="#FFC64D", line="#C97F12", lw=1.4)
        weed(p, 254, 315, 34, "#3DCF8E"); weed(p, 240, 315, 25, "#17B978", -1); weed(p, 200, 315, 28, "#FF6FA5")
        weed(p, 214, 315, 19, "#FF9F2E", -1)
    else:
        a, b, c = cfg["icons"]
        top = 100 if two else 82
        for k, x, y, q, t in ((a, 27, top, 9, -14), (b, 252, top + 2, 9, 12), (b, 25, 134, 8, 10), (c, 254, 134, 8, -10),
                              (a, 196, 296, 10, -10), (b, 222, 296, 10, 6), (c, 248, 296, 10, 12)):
            icon(p, k, x, y, q, t)
    greeting(p, card, W / 2, 23)
    if two:
        p.headline(card["headline"][0], W / 2, 46, 25, th["letters"], 240, lw=6)
        p.headline(card["headline"][1], W / 2, 72, 27, th["letters"], 246, lw=6)
        art(p, card, path, 44, 80, 192, 65, "middle")
    else:
        p.headline(card["headline"][0], W / 2, 52, 32, th["letters"], 246, lw=7)
        art(p, card, path, 44, 66, 192, 78, "middle")
    p.pill(card["instruction"], W / 2, 147, 20, th["pill"], th["pill_text"], 12.5, 240)
    # letter tiles
    s, gx, gy = 23.0, 15.0, 173.0
    n = len(z["grid"])
    tiles = ["#FF9CA3", "#FFC078", "#FFE566", "#7FE8B8", "#8FC0FF", "#C0A2FF"]
    p.rect(gx - 4, gy - 4, n * s + 8, n * s + 10, 11, fill=NAVY)
    p.rect(gx - 4, gy - 4, n * s + 8, n * s + 7.4, 11, fill=WHITE, line=NAVY, lw=1.5)
    found = {}
    if solution:
        for w, cells in z["solution"].items():
            for c in cells:
                found[tuple(c)] = w
    for y in range(n):
        for x in range(n):
            cx, cy = gx + s * (x + .5), gy + s * (y + .5)
            hit = (x, y) in found
            p.rect(gx + s * x + 1, gy + s * y + 1, s - 2, s - 2, 6, fill="#FFFFFF" if solution and not hit else tiles[(x + y) % 6],
                   line="#111111" if p.ink else None, lw=.5)
            p.text(z["grid"][y][x], cx, cy + 6, BOLD, 17, "#9AA6BC" if solution and not hit else NAVY, "center", name="grid letter")
    if solution:
        for w, cells in z["solution"].items():
            (ax, ay), (bx, by) = cells[0], cells[-1]
            q = 9.5
            p.rect(gx + s * (ax + .5) - q, gy + s * (ay + .5) - q, s * (bx - ax) + 2 * q, s * (by - ay) + 2 * q, q, line=ANSWER, lw=2.6)
    # word list as fish-tank signs
    for i, w in enumerate(z["words"]):
        y = 175 + i * 35
        p.rect(182, y + 2, 80, 28, 13, fill=NAVY)
        p.rect(182, y, 80, 28, 13, fill=["#FFCC00", "#FF6FA5", "#1FE08F"][i % 3], line=NAVY, lw=1.6)
        p.text(w, 222, y + 20.6, BOLD, 18, NAVY, "center", (184, 76), f"word {w}")
    footer(p, card)
    return {"letter_pt": 17}


# ---------- card 5: hidden objects ----------

def draw_hidden(p, card, th, z, path, solution):
    background(p, th, 140, 60, int(card["id"]), 104)
    greeting(p, card, W / 2, 22)
    p.headline(card["headline"][0], W / 2, 47, 26, th["letters"], 236)
    p.headline(card["headline"][1], W / 2, 78, 32, th["letters"], 246)
    x, y, w, h = SCENE
    p.rect(x - 2.5, y - 2.5, w + 5, h + 7, 13, fill=NAVY)
    p.c.saveState()
    p.clip_rect(x, y, w, h, 11)
    art(p, card, path, x, y, w, h)
    for o in z["objects"]:
        target(p, card["puzzle"]["target"], x + o["x"], y + o["y"], o["r"], o["rot"])
    p.c.restoreState()
    p.rect(x, y, w, h, 11, line=WHITE, lw=2.6)
    if solution:
        for o in z["objects"]:
            ring(p, x + o["x"], y + o["y"], o["r"] + 5.5)
    p.pill(card["instruction"], W / 2, 269, 21, th["pill"], th["pill_text"], 13, 244)
    p.rect(13, 294, 254, 22, 11, fill=WHITE, line=NAVY, lw=1.3)
    p.text("Look for 5 of these:", 22, 308.6, SEMI, 11, NAVY, name="tick label")
    target(p, card["puzzle"]["target"], 143, 305, 7)
    for i in range(len(z["objects"])):
        p.circle(182 + i * 18.5, 305, 7.4, fill=WHITE, line=RAINBOW[i], lw=2.4)
    footer(p, card)
    return {}


# ---------- riddles ----------

def draw_riddle(p, card, th, z, path, solution):
    two = len(card["headline"]) == 2
    top = 90 if two else 62
    background(p, th, 140, 60, int(card["id"]), top + 34)
    greeting(p, card, W / 2, 22)
    if two:
        p.headline(card["headline"][0], W / 2, 47, 27, th["letters"], 236)
        p.headline(card["headline"][1], W / 2, 77, 30, th["letters"], 246)
    else:
        p.headline(card["headline"][0], W / 2, 52, 31, th["letters"], 246)
    art(p, card, path, 60, top + 4, 160, 196 - top, "bottom")
    # speech bubble
    p.poly([(128, 212), (152, 212), (140, 199)], fill=WHITE, line=NAVY, lw=1.6)
    p.rect(13, 209.6, 254, 60, 14, fill=NAVY)
    p.rect(13, 208, 254, 60, 14, fill="#FFF3B8", line=NAVY, lw=1.6)
    p.poly([(129.4, 209.4), (150.6, 209.4), (140, 200.6)], fill="#FFF3B8")
    size = min(13.0, 236 / max(width(t, SEMI, 1) for t in z["riddle"]))
    for i, t in enumerate(z["riddle"]):
        p.text(t, W / 2, 226.5 + i * 17, SEMI, size, NAVY, "center", (18, 244), "riddle")
    p.pill(card["instruction"], W / 2, 255, 20, th["pill"], th["pill_text"], 12.5, 200)
    n = len(z["answer"])
    bw = min(30, 246 / n - 3)
    x0 = W / 2 - (n * (bw + 3) - 3) / 2
    for i, ch in enumerate(z["answer"]):
        x = x0 + i * (bw + 3)
        p.rect(x, 285, bw, 28, 6, fill=WHITE, line=RAINBOW[i % 6], lw=2.6)
        if solution:
            p.text(ch, x + bw / 2, 306, BOLD, 19, ANSWER, "center", name="answer")
    footer(p, card)
    return {}


DRAW = {"maze": draw_maze, "decoder": draw_decoder, "difference": draw_difference,
        "wordsearch": draw_wordsearch, "hidden": draw_hidden, "riddle": draw_riddle}


def draw_card(c, card, puzzle, art_path, x, y_top, card_w, solution=False, ink=False):
    """Draw the card with its top-left corner at (x, y_top) in page points, card_w wide."""
    register_fonts()
    p = Pen(c, ink)
    c.saveState()
    c.translate(x, y_top)
    c.scale(card_w / W, card_w / W)
    p.clip_rect(0, 0, W, H)
    c.saveState()
    if ink:
        p.clip_rect(EDGE, EDGE, W - 2 * EDGE, H - 2 * EDGE, 9)
    info = DRAW[card["type"]](p, card, THEMES[card["theme"]], puzzle, art_path, solution)
    c.restoreState()
    frame(p)
    c.restoreState()
    p.info = info
    return p
