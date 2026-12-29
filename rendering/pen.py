"""Small drawing helper over ReportLab: y goes DOWN from the card's top-left corner."""
import math

from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from config import FONTS

BOLD, SEMI, BODY = "Fredoka-Bold", "Fredoka-SemiBold", "Nunito-ExtraBold"
NAVY, WHITE = "#101C3F", "#FFFFFF"


def register_fonts():
    for n in (BOLD, SEMI, BODY):
        if n not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(n, str(FONTS / f"{n}.ttf")))


def width(text, font, size):
    return pdfmetrics.stringWidth(text, font, size)


def _dark(h):
    r, g, b = (int(h[i:i + 2], 16) for i in (1, 3, 5))
    return .3 * r + .59 * g + .11 * b < 110


class Pen:
    """ink=True draws the ink-saving look: white shapes, black outlines, black text."""

    def __init__(self, c, ink=False):
        self.c, self.ink = c, ink
        self.texts, self.art, self.problems, self.fields = [], [], [], {}

    def style(self, fill=None, line=None, lw=1.0, alpha=1.0):
        c = self.c
        if self.ink:
            fill, line, alpha = fill and WHITE, line and "#111111", 1.0
        if fill:
            c.setFillColor(HexColor(fill))
        c.setFillAlpha(alpha)
        c.setStrokeAlpha(alpha)
        if line:
            c.setStrokeColor(HexColor(line))
            c.setLineWidth(lw)
        c.setLineJoin(1)
        c.setLineCap(1)
        return {"fill": int(bool(fill)), "stroke": int(bool(line))}

    def rect(self, x, y, w, h, r=0, **s):
        if self.ink and s.get("fill") and not s.get("line") and _dark(s["fill"]):
            return      # drop shadows are left out to save ink
        k = self.style(**s)
        self.c.roundRect(x, -y - h, w, h, r, **k) if r else self.c.rect(x, -y - h, w, h, **k)

    def circle(self, x, y, r, **s):
        k = self.style(**s)
        self.c.circle(x, -y, r, **k)

    def ellipse(self, x, y, rx, ry, **s):
        k = self.style(**s)
        self.c.ellipse(x - rx, -y - ry, x + rx, -y + ry, **k)

    def poly(self, pts, close=True, **s):
        k = self.style(**s)
        p = self.c.beginPath()
        p.moveTo(pts[0][0], -pts[0][1])
        for x, y in pts[1:]:
            p.lineTo(x, -y)
        if close:
            p.close()
        self.c.drawPath(p, **k)

    def curve(self, start, segs, close=True, **s):
        """segs: (x1,y1,x2,y2,x,y) cubic pieces."""
        k = self.style(**s)
        p = self.c.beginPath()
        p.moveTo(start[0], -start[1])
        for a in segs:
            p.curveTo(a[0], -a[1], a[2], -a[3], a[4], -a[5])
        if close:
            p.close()
        self.c.drawPath(p, **k)

    def line(self, pts, color, lw, dash=None, alpha=1.0, keep=False):
        """Coloured lines sit inside a dark outline, so in ink mode they turn white (unless keep)."""
        if dash:
            self.c.setDash(*dash)
        if self.ink:
            self.c.setStrokeColor(HexColor("#777777" if keep else "#111111" if _dark(color) else WHITE))
            self.c.setLineWidth(lw)
            self.c.setStrokeAlpha(1)
            self.c.setLineJoin(1)
            self.c.setLineCap(1)
            q = self.c.beginPath()
            q.moveTo(pts[0][0], -pts[0][1])
            for x, y in pts[1:]:
                q.lineTo(x, -y)
            self.c.drawPath(q, fill=0, stroke=1)
        else:
            self.poly(pts, close=False, line=color, lw=lw, alpha=alpha)
        if dash:
            self.c.setDash()

    def clip_rect(self, x, y, w, h, r=0):
        p = self.c.beginPath()
        p.roundRect(x, -y - h, w, h, r) if r else p.rect(x, -y - h, w, h)
        self.c.clipPath(p, stroke=0, fill=0)

    def gradient(self, x, y, w, h, a, b):
        if self.ink:
            return
        self.c.saveState()
        self.clip_rect(x, y, w, h)
        self.c.linearGradient(x, -y, x, -y - h, (HexColor(a), HexColor(b)))
        self.c.restoreState()

    def text(self, s, x, y, font, size, color, align="left", box=None, name=None):
        """y is the baseline. box=(x, w): the text must fit inside it."""
        w = width(s, font, size)
        x0 = x - (w / 2 if align == "center" else w if align == "right" else 0)
        self.c.setFillAlpha(1)
        self.c.setFillColor(HexColor(color if not self.ink else "#999999" if color == "#9AA6BC" else "#111111"))
        self.c.setFont(font, size)
        self.c.drawString(x0, -y, s)
        self._note(s, x0, y, w, size, box, name)

    def _note(self, s, x0, y, w, size, box, name):
        self.texts.append({"text": s, "name": name or s, "size": size,
                           "box": [round(v, 2) for v in (x0, y - size * .74, x0 + w, y + size * .2)]})
        if box and (x0 < box[0] - .1 or x0 + w > box[0] + box[1] + .1):
            self.problems.append(f"Text overflow: {s!r}")

    def headline(self, s, cx, y, size, colors, max_w, outline=NAVY, lw=6.5):
        """Chunky headline: each letter its own colour, thick outline, drop shadow."""
        c, track = self.c, .6
        total = lambda z: width(s, BOLD, z) + track * (len(s) - 1)
        if total(size) > max_w:
            size = (max_w - track * (len(s) - 1)) / width(s, BOLD, 1)
        w = total(size)
        x0 = cx - w / 2

        def run(dx, dy, mode, color, stroke):
            self.c.setFillAlpha(1); self.c.setStrokeAlpha(1); self.c.setLineJoin(1); self.c.setLineCap(1)
            self.c.setFillColor(HexColor("#111111" if self.ink else color))
            self.c.setStrokeColor(HexColor("#111111" if self.ink else color))
            self.c.setLineWidth(stroke)
            t = c.beginText(x0 + dx, -y + dy)
            t.setFont(BOLD, size)
            t.setCharSpace(track)
            t.setTextRenderMode(mode)
            t.textOut(s)
            c.drawText(t)
        c.saveState()   # letter spacing and outline mode must not leak into later text
        if self.ink:
            lw *= .62
        else:
            run(0, -2.4, 2, outline, lw)
        run(0, 0, 2, outline, lw)
        c.restoreState()
        x, i = x0, 0
        for ch in s:
            self.style(fill=colors[i % len(colors)])
            t = c.beginText(x, -y)
            t.setFont(BOLD, size)
            t.textOut(ch)
            c.drawText(t)
            x += width(ch, BOLD, size) + track
            i += ch.isalnum()
        self._note(s, x0, y, w, size, (cx - max_w / 2, max_w), "headline")

    def pill(self, s, cx, y, h, fill, color, size, max_w):
        w = width(s, SEMI, size) + h * 1.1
        if w > max_w:
            self.problems.append(f"Text overflow: {s!r}")
        self.rect(cx - w / 2, y + 1.6, w, h, h / 2, fill=NAVY)
        self.rect(cx - w / 2, y, w, h, h / 2, fill=fill, line=NAVY, lw=1.4)
        self.text(s, cx, y + h / 2 + size * .34, SEMI, size, color, "center", (cx - w / 2, w), "instruction")


def star_points(x, y, r, rot=0, inner=.52):
    return [(x + math.sin(math.radians(rot + i * 36)) * (r if i % 2 == 0 else r * inner),
             y - math.cos(math.radians(rot + i * 36)) * (r if i % 2 == 0 else r * inner)) for i in range(10)]


def draw_star(p, x, y, r, rot=0, fill="#FFC21A", line="#A86400", lw=1.2):
    p.poly(star_points(x, y, r, rot), fill=fill, line=line, lw=lw)
    p.poly(star_points(x - r * .08, y - r * .1, r * .5, rot), fill="#FFE98A")


def symbol(p, kind, x, y, r):
    """Original space symbols, radius r."""
    L, lw = NAVY, max(.9, r * .11)
    if kind == "star":
        p.poly(star_points(x, y, r), fill="#FFD43B", line=L, lw=lw)
    elif kind == "moon":
        a = [(x + r * .35 + r * .95 * math.cos(math.radians(t)), y + r * .95 * math.sin(math.radians(t))) for t in range(70, 291, 10)]
        b = [(x + r * .72 + r * .78 * math.cos(math.radians(t)), y + r * .74 * math.sin(math.radians(t))) for t in range(268, 91, -10)]
        p.poly(a + b, fill="#FFE98A", line=L, lw=lw)
    elif kind == "rocket":
        p.poly([(x - r * .3, y + r * .45), (x, y + r), (x + r * .3, y + r * .45)], fill="#FF9F2E", line=L, lw=lw)
        for s in (-1, 1):
            p.poly([(x + s * r * .3, y), (x + s * r * .72, y + r * .62), (x + s * r * .3, y + r * .5)], fill="#FF5A5F", line=L, lw=lw)
        p.curve((x, y - r), [(x + r * .55, y - r * .5, x + r * .5, y + r * .2, x + r * .32, y + r * .55),
                             (x + r * .1, y + r * .55, x - r * .1, y + r * .55, x - r * .32, y + r * .55),
                             (x - r * .5, y + r * .2, x - r * .55, y - r * .5, x, y - r)], fill="#FFFFFF", line=L, lw=lw)
        p.circle(x, y - r * .15, r * .2, fill="#388BFF", line=L, lw=lw * .8)
    elif kind == "planet":
        ring = lambda a, b: [(x + r * math.cos(math.radians(t)) , y - r * .34 * math.sin(math.radians(t)) - r * .3 * math.cos(math.radians(t))) for t in range(a, b, 6)]
        p.line(ring(0, 181), L, r * .3)
        p.line(ring(0, 181), "#FF9BC2", r * .14)
        p.circle(x, y, r * .62, fill="#9B6BFF", line=L, lw=lw)
        p.circle(x - r * .2, y - r * .24, r * .14, fill="#D3BCFF")
        p.line(ring(180, 361), L, r * .3)
        p.line(ring(180, 361), "#FF9BC2", r * .14)
    elif kind == "sun":
        pts = [(x + math.sin(math.radians(i * 22.5)) * r * (1 if i % 2 == 0 else .72),
                y - math.cos(math.radians(i * 22.5)) * r * (1 if i % 2 == 0 else .72)) for i in range(16)]
        p.poly(pts, fill="#FF9F2E", line=L, lw=lw)
        p.circle(x, y, r * .54, fill="#FFD43B", line=L, lw=lw * .8)
    elif kind == "comet":
        for o, col in ((-.42, "#FF5A5F"), (0, "#FFD43B"), (.42, "#3DCF8E")):
            p.line([(x - r * .1 + o * r * .6, y + r * .1 + o * r * .6), (x + r * .75 + o * r * .3, y - r * .75 + o * r * .3)], L, r * .34)
            p.line([(x - r * .1 + o * r * .6, y + r * .1 + o * r * .6), (x + r * .75 + o * r * .3, y - r * .75 + o * r * .3)], col, r * .18)
        p.circle(x - r * .38, y + r * .38, r * .52, fill="#6FD3FF", line=L, lw=lw)
    elif kind == "ufo":
        p.ellipse(x, y - r * .2, r * .48, r * .55, fill="#B8F5FF", line=L, lw=lw)
        p.ellipse(x, y + r * .2, r, r * .38, fill="#3DCF8E", line=L, lw=lw)
        for o in (-.55, 0, .55):
            p.circle(x + o * r, y + r * .24, r * .12, fill="#FFD43B")
    elif kind == "bolt":
        p.poly([(x + r * .25, y - r), (x - r * .6, y + r * .15), (x - r * .05, y + r * .15), (x - r * .25, y + r),
                (x + r * .6, y - r * .2), (x + r * .05, y - r * .2)], fill="#FFE75A", line=L, lw=lw)
    else:
        raise ValueError(f"Unknown symbol {kind}")
