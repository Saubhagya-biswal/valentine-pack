"""Original little pictures drawn by code. Used for codes, decorations, targets and maze goals."""
import math

from rendering.pen import NAVY, WHITE, draw_star, star_points, symbol as space_symbol

SPACE = {"star", "moon", "rocket", "planet", "sun", "comet", "ufo", "bolt"}


def icon(p, kind, x, y, r, rot=0):
    """Draw one picture with radius r, centred on x, y."""
    p.c.saveState()
    p.c.translate(x, -y)
    if rot:
        p.c.rotate(-rot)
    (space_symbol if kind in SPACE else _more)(p, kind, 0, 0, r)
    p.c.restoreState()


def _more(p, kind, x, y, r):
    s = dict(line=NAVY, lw=max(.9, r * .11))
    if kind == "flower":
        for i in range(6):
            a = math.radians(i * 60)
            p.circle(r * .58 * math.cos(a), r * .58 * math.sin(a), r * .38, fill="#FF5FA2", **s)
        p.circle(0, 0, r * .36, fill="#FFD000", **s)
    elif kind == "leaf":
        p.curve((-r * .8, r * .8), [(-r, -r * .3, 0, -r, r * .85, -r * .85), (r, 0, r * .3, r, -r * .8, r * .8)], fill="#19C37D", **s)
        p.poly([(-r * .8, r * .8), (r * .4, -r * .4)], close=False, **s)
    elif kind == "cloud":
        p.curve((-r * .7, r * .5), [(-r * 1.2, r * .5, -r * 1.1, -r * .3, -r * .55, -r * .2), (-r * .5, -r * .95, r * .4, -r * .9, r * .42, -r * .3),
                                   (r * 1.1, -r * .5, r * 1.2, r * .5, r * .7, r * .5), (0, r * .5, 0, r * .5, -r * .7, r * .5)], fill="#BFE6FF", **s)
    elif kind == "drop":
        p.curve((0, -r), [(r * .2, -r * .4, r * .75, 0, r * .7, r * .4), (r * .6, r * 1.1, -r * .6, r * 1.1, -r * .7, r * .4), (-r * .75, 0, -r * .2, -r * .4, 0, -r)], fill="#2E9BFF", **s)
        p.circle(-r * .25, r * .4, r * .15, fill=WHITE)
    elif kind == "mushroom":
        p.rect(-r * .32, 0, r * .64, r * .85, r * .2, fill="#FFF1D0", **s)
        p.curve((-r * .95, r * .15), [(-r * .9, -r * 1.2, r * .9, -r * 1.2, r * .95, r * .15)], fill="#FF3B3B", **s)
        for dx, dy, q in ((-.4, -.3, .16), (.12, -.55, .18), (.52, -.15, .13)):
            p.circle(dx * r, dy * r, q * r, fill=WHITE)
    elif kind == "paw":
        p.ellipse(0, r * .35, r * .56, r * .48, fill="#A8652D", **s)
        for dx, dy in ((-.68, -.12), (-.26, -.58), (.26, -.58), (.68, -.12)):
            p.ellipse(dx * r, dy * r, r * .22, r * .28, fill="#A8652D", **s)
    elif kind == "hexagon":
        pts = lambda q: [(q * math.cos(math.radians(30 + i * 60)), q * math.sin(math.radians(30 + i * 60))) for i in range(6)]
        p.poly(pts(r * .95), fill="#FFB000", **s)
        p.poly(pts(r * .5), fill="#FFE27A", **s)
    elif kind == "pencil":
        d = lambda u, v: (u * .707 + v * .707, -u * .707 + v * .707)
        p.poly([d(-r, -r * .3), d(r * .45, -r * .3), d(r * .45, r * .3), d(-r, r * .3)], fill="#FFB000", **s)
        p.poly([d(r * .45, -r * .3), d(r * 1.1, 0), d(r * .45, r * .3)], fill="#FFE3B8", **s)
        p.poly([d(-r, -r * .3), d(-r * .68, -r * .3), d(-r * .68, r * .3), d(-r, r * .3)], fill="#FF5FA2", **s)
    elif kind == "bulb":
        p.rect(-r * .3, r * .4, r * .6, r * .55, r * .12, fill="#B9C6DC", **s)
        p.circle(0, -r * .2, r * .72, fill="#FFE02E", **s)
        p.poly([(-r * .2, r * .3), (-r * .2, -r * .1), (0, r * .1), (r * .2, -r * .1), (r * .2, r * .3)], close=False, **s)
    elif kind == "key":
        p.rect(-r * .1, -r * .16, r * 1.05, r * .32, 0, fill="#FFC800", **s)
        p.rect(r * .45, 0, r * .2, r * .5, 0, fill="#FFC800", **s)
        p.rect(r * .76, 0, r * .2, r * .4, 0, fill="#FFC800", **s)
        p.circle(-r * .45, 0, r * .5, fill="#FFC800", **s)
        p.circle(-r * .45, 0, r * .19, fill=WHITE, **s)
    elif kind == "crown":
        p.poly([(-r * .9, -r * .45), (-r * .45, 0), (0, -r * .8), (r * .45, 0), (r * .9, -r * .45), (r * .7, r * .65), (-r * .7, r * .65)], fill="#FFC800", **s)
        for dx, c in ((-.38, "#FF3B5C"), (0, "#1473FF"), (.38, "#00B96B")):
            p.circle(dx * r, r * .34, r * .13, fill=c)
    elif kind == "gem":
        p.poly([(-r * .55, -r * .6), (r * .55, -r * .6), (r * .95, -r * .1), (0, r * .9), (-r * .95, -r * .1)], fill="#22D3C5", **s)
        p.poly([(-r * .95, -r * .1), (r * .95, -r * .1)], close=False, **s)
        p.poly([(-r * .35, -r * .1), (0, r * .9), (r * .35, -r * .1)], close=False, **s)
    elif kind == "gift":
        p.rect(-r * .75, -r * .15, r * 1.5, r, r * .08, fill="#7B3FF2", **s)
        p.rect(-r * .9, -r * .45, r * 1.8, r * .42, r * .08, fill="#9B6BFF", **s)
        p.rect(-r * .16, -r * .45, r * .32, r * 1.3, 0, fill="#FFD000", **s)
        p.ellipse(-r * .34, -r * .68, r * .32, r * .2, fill="#FFD000", **s)
        p.ellipse(r * .34, -r * .68, r * .32, r * .2, fill="#FFD000", **s)
    elif kind == "kite":
        p.poly([(0, -r), (r * .65, -r * .2), (0, r * .65), (-r * .65, -r * .2)], fill="#FF7A00", **s)
        p.poly([(0, -r), (0, r * .65)], close=False, **s)
        p.poly([(-r * .65, -r * .2), (r * .65, -r * .2)], close=False, **s)
        p.poly([(0, r * .65), (r * .25, r * .85), (-r * .1, r * 1.05)], close=False, **s)
    elif kind == "shell":
        p.curve((-r * .28, r * .8), [(-r * 1.3, r * .1, -r * .9, -r * .9, 0, -r * .9), (r * .9, -r * .9, r * 1.3, r * .1, r * .28, r * .8)], fill="#FF9BC2", **s)
        for dx in (-.55, 0, .55):
            p.poly([(dx * r * .25, r * .7), (dx * r, -r * (.55 if dx else .7))], close=False, **s)
        p.rect(-r * .38, r * .62, r * .76, r * .3, r * .08, fill="#FF6FA5", **s)
    elif kind == "banana":
        p.curve((-r * .95, -r * .5), [(-r * .7, r * .9, r * .5, r * 1.0, r * .95, r * .05), (r * 1.0, -r * .1, r * .85, -r * .2, r * .72, -r * .1),
                                      (r * .2, r * .35, -r * .45, r * .1, -r * .68, -r * .6), (-r * .75, -r * .75, -r * .95, -r * .7, -r * .95, -r * .5)], fill="#FFDD00", **s)
        p.curve((-r * .72, -r * .1), [(-r * .4, r * .6, r * .3, r * .65, r * .7, r * .2)], close=False, line="#B98600", lw=max(.7, r * .09))
        p.circle(-r * .82, -r * .62, r * .12, fill="#6B4A00", line=NAVY, lw=.6)
    elif kind == "acorn":
        p.curve((-r * .55, -r * .1), [(-r * .6, r * .5, -r * .2, r * .8, 0, r), (r * .2, r * .8, r * .6, r * .5, r * .55, -r * .1)], fill="#E08A2E", **s)
        p.curve((-r * .8, -r * .05), [(-r * .8, -r * .8, r * .8, -r * .8, r * .8, -r * .05), (r * .4, r * .12, -r * .4, r * .12, -r * .8, -r * .05)], fill="#8A4B14", **s)
        p.poly([(0, -r * .62), (r * .14, -r)], close=False, line=NAVY, lw=max(1.2, r * .2))
    elif kind == "cookie":
        p.circle(0, 0, r * .92, fill="#F0B25A", **s)
        for dx, dy in ((-.38, -.32), (.3, -.45), (.45, .2), (-.1, .1), (-.45, .4), (.12, .58)):
            p.circle(dx * r, dy * r, r * .16, fill="#5A2D0C", line=NAVY, lw=.5)
    elif kind == "wand":
        p.poly([(-r * .95, r * .75), (-r * .75, r * .95), (r * .4, -r * .2), (r * .2, -r * .4)], fill="#1B1B3A" if not p.ink else WHITE, **s)
        p.poly([(-r * .95, r * .75), (-r * .75, r * .95), (-r * .5, r * .7), (-r * .7, r * .5)], fill=WHITE, **s)
        p.poly(star_points(r * .42, -r * .42, r * .6, 10), fill="#FFD000", **s)
    else:
        raise ValueError(f"Unknown picture {kind}")


def target(p, kind, x, y, r, rot=0):
    """Hidden-object target, a bit bolder than a decoration."""
    if kind == "star":
        draw_star(p, x, y, r, rot)
    else:
        icon(p, kind, x, y, r * 1.18, rot)


def goal(p, kind, x, y, s):
    """Where the maze ends."""
    k = dict(line=NAVY, lw=1.4)
    if kind == "egg":
        p.ellipse(x, y + s * .62, s * 1.12, s * .4, fill="#B9742C", line="#6E3D0E", lw=1.3)
        p.curve((x, y - s), [(x + s * .62, y - s, x + s * .86, y + s * .7, x, y + s * .72), (x - s * .86, y + s * .7, x - s * .62, y - s, x, y - s)], fill="#FFF6D6", **k)
        for dx, dy, r, c in ((-.22, -.35, .15, "#FF2D3F"), (.22, -.1, .17, "#1473FF"), (-.26, .18, .16, "#00B96B"), (.12, .42, .13, "#7B3FF2"), (.1, -.62, .1, "#FF8A00")):
            p.circle(x + dx * s, y + dy * s, r * s, fill=c)
        for i in range(-4, 5):
            p.line([(x + i * s * .24 - s * .16, y + s * .5), (x + i * s * .24 + s * .14, y + s * .92)], "#6E3D0E" if i % 2 else "#EDB25C", 1.7)
    elif kind in ("planet", "moon"):
        icon(p, kind, x, y, s * 1.12)
    elif kind == "igloo":
        p.curve((x - s * 1.1, y + s * .7), [(x - s * 1.1, y - s * 1.1, x + s * 1.1, y - s * 1.1, x + s * 1.1, y + s * .7)], fill="#D8F2FF", **k)
        for dy in (.2, -.25):
            w = 1.02 if dy > 0 else .8
            p.poly([(x - s * w, y + s * dy), (x + s * w, y + s * dy)], close=False, line=NAVY, lw=.9)
        for dx, a, b in ((-.6, .2, .7), (.6, .2, .7), (-.35, -.25, .2), (.35, -.25, .2), (0, -.62, -.25)):
            p.poly([(x + dx * s, y + a * s), (x + dx * s, y + b * s)], close=False, line=NAVY, lw=.9)
        p.curve((x - s * .4, y + s * .72), [(x - s * .4, y - s * .1, x + s * .4, y - s * .1, x + s * .4, y + s * .72)], fill="#0B4A8F", **k)
    elif kind == "charger":
        p.rect(x - s * .7, y - s * .95, s * 1.4, s * 1.75, 4, fill="#22D3C5", **k)
        p.rect(x - s * .46, y - s * .72, s * .92, s * .85, 3, fill=WHITE, **k)
        icon(p, "bolt", x, y - s * .3, s * .38)
        p.rect(x - s * .95, y + s * .75, s * 1.9, s * .24, 2, fill="#FF7A00", **k)
        p.circle(x - s * .28, y + s * .42, s * .12, fill="#FF2D3F", **k)
        p.circle(x + s * .28, y + s * .42, s * .12, fill="#FFD000", **k)
    elif kind == "chest":
        p.curve((x - s * 1.05, y - s * .05), [(x - s * 1.05, y - s * 1.15, x + s * 1.05, y - s * 1.15, x + s * 1.05, y - s * .05)], fill="#B9651B", **k)
        p.rect(x - s * 1.05, y - s * .05, s * 2.1, s * .95, 2, fill="#D98232", **k)
        for dx in (-.72, .5):
            p.rect(x + dx * s, y - s * .05, s * .22, s * .95, 0, fill="#FFC800", line=NAVY, lw=1)
        p.rect(x - s * .22, y - s * .22, s * .44, s * .5, 2, fill="#FFC800", **k)
        p.circle(x, y + s * .02, s * .09, fill="#6B3A00", line=NAVY, lw=.6)
    else:
        raise ValueError(kind)
