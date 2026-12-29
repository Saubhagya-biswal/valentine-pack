"""The full product: four PDFs with exactly 23 pages each."""
import math

import pymupdf
from reportlab.pdfgen.canvas import Canvas

from config import OUTPUT, STANDIN
from rendering.card_renderer import H, RAINBOW, W, build_puzzle, draw_card, load_all_cards
from rendering.icons import icon
from rendering.pdf_renderer import PAGES, add_name_boxes, card_layout, cut_guide
from rendering.pen import BODY, BOLD, NAVY, SEMI, WHITE, Pen, register_fonts, width
from utils.images import prepare

FINAL = OUTPUT / "final"
EDITIONS = [("US_Letter", False), ("US_Letter", True), ("A4", False), ("A4", True)]
LETTERS = ["#FFE02E", "#FFFFFF", "#7DF9FF", "#FFB35C", "#9DFFB8", "#FFA3C4"]
COPYRIGHT = "\u00a9 2026 DigivantaVibes. For personal use and one classroom. Not for resale."
SHOP_NOTE = "Need help? Send a message through the shop where you bought this pack."


def file_name(size, ink):
    return f"Mission_Valentine_{size}_{'Ink_Saver' if ink else 'Color'}.pdf"


def picture(manifest, cid):
    return manifest.generated_file(cid) or STANDIN / f"card_{cid}.png"


class Page:
    """One full page. Same drawing helper as the cards: y goes down from the top."""

    def __init__(self, c, size, ink, cards, manifest):
        self.c, (self.w, self.h), self.ink = c, PAGES[size], ink
        self.cards, self.manifest, self.size = {x["id"]: x for x in cards}, manifest, size
        self.p = Pen(c, ink)
        c.saveState()
        c.translate(0, self.h)

    def close(self):
        self.c.restoreState()
        self.c.showPage()

    def frame(self, top="#6A2FF5", low="#FF4FA3", ray="#8A5BFF", header=None):
        """Safe-area panel with rainbow edge; coloured all over or only in the header."""
        p, m = self.p, 24
        w, h = self.w - 2 * m, self.h - 2 * m
        end = m + (header or h)
        if self.ink:
            p.rect(m, m, w, h, 14, line=NAVY, lw=1.4)
            p.rect(m + 5, m + 5, w - 10, h - 10, 10, line=NAVY, lw=.7)
            return
        p.c.saveState()
        p.clip_rect(m, m, w, h, 14)
        p.rect(m, m, w, h, fill=WHITE)
        p.gradient(m, m, w, end - m, top, low)
        p.c.saveState()
        p.clip_rect(m, m, w, end - m)
        cx, cy = self.w / 2, m + (150 if header is None else header * .5)
        for i in range(0, 32, 2):
            a, b = math.radians(i * 11.25), math.radians(i * 11.25 + 11.25)
            p.poly([(cx, cy), (cx + 1200 * math.cos(a), cy + 1200 * math.sin(a)), (cx + 1200 * math.cos(b), cy + 1200 * math.sin(b))], fill=ray, alpha=.55)
        p.c.restoreState()
        if header:
            p.line([(m, end), (m + w, end)], NAVY, 2)
        n = 56
        for i in range(n):
            col = RAINBOW[i % 6]
            p.rect(m + i * w / n, m, w / n + .3, 8, fill=col)
            p.rect(m + i * w / n, m + h - 8, w / n + .3, 8, fill=RAINBOW[(i + 3) % 6])
        for i in range(72):
            p.rect(m, m + i * h / 72, 8, h / 72 + .3, fill=RAINBOW[i % 6])
            p.rect(m + w - 8, m + i * h / 72, 8, h / 72 + .3, fill=RAINBOW[(i + 2) % 6])
        p.c.restoreState()
        p.rect(m + 8, m + 8, w - 16, h - 16, 9, line=WHITE, lw=2.4)

    def art(self, cid, x, y, w, h):
        card = self.cards[cid]
        src = picture(self.manifest, cid)
        f, _, iw, ih, _ = prepare(src, "cutout", w, h, ink=self.ink, dpi=300,
                                  boost={"color": 1.15, "contrast": 1.06}, clear=card["art"].get("clear", {}).get(src.stem, ()))
        self.c.drawImage(str(f), x + (w - iw) / 2, -(y + h), iw, ih, mask="auto")

    def mini_card(self, cid, x, y, w, turn=0):
        self.c.saveState()
        self.c.translate(x, -y)
        self.c.rotate(turn)
        card = self.cards[cid]
        self.p.rect(-2, -2, w + 4, w * H / W + 4, 2, fill=WHITE, line=NAVY, lw=1)
        draw_card(self.c, card, build_puzzle(card), picture(self.manifest, cid), 0, 0, w, ink=self.ink)
        self.c.restoreState()

    def centre(self, text, y, font, size, color=NAVY, max_w=None):
        size = min(size, (max_w or self.w - 90) / width(text, font, 1))
        self.p.text(text, self.w / 2, y, font, size, color, "center")


def cover(g):
    p, mid = g.p, g.w / 2
    g.frame()
    p.pill("PRINT AT HOME  -  NO CANDY NEEDED", mid, 48, 24, "#FFC800", NAVY, 13, 340)
    p.headline("MISSION", mid, 134, 74, LETTERS, g.w - 100, lw=13)
    p.headline("VALENTINE", mid, 206, 74, LETTERS[2:] + LETTERS[:2], g.w - 84, lw=13)
    p.pill("36 Printable Puzzle Cards for Classroom Friends", mid, 228, 32, "#FFFFFF", NAVY, 18, g.w - 70)
    p.headline("Solve It. Share It. Celebrate Friendship.", mid, 289, 20, ["#FFFFFF"], g.w - 110, lw=5)
    s = g.h - 792
    y = 306 + s * .4
    for cid, x, turn, dy in (("24", 56, 7, 12), ("33", g.w - 176, -7, 12), ("06", mid - 66, 0, 0)):
        g.mini_card(cid, x, y + dy, 132 if cid == "06" else 120, turn)
    base = g.h - 116
    for cid, x, w, h in (("36", 38, 128, 158), ("18", g.w - 160, 124, 150), ("12", mid - 176, 150, 128), ("08", mid + 34, 142, 128), ("13", mid - 60, 118, 176)):
        g.art(cid, x, base - h, w, h)
    labels = ["6 puzzle types", "Ages 6-10", "Answer keys", "4 bonus awards"]
    total = sum(width(t, SEMI, 13.5) + 26 for t in labels) + 8 * (len(labels) - 1)
    x = mid - total / 2
    for t, col in zip(labels, ("#FFC800", "#5FF0B5", "#7DF9FF", "#FFA3C4")):
        w = width(t, SEMI, 13.5) + 26
        p.rect(x, g.h - 91, w, 30, 15, fill=NAVY)
        p.rect(x, g.h - 94, w, 30, 15, fill=col, line=NAVY, lw=1.6)
        p.text(t, x + w / 2, g.h - 74, SEMI, 13.5, NAVY, "center", (x, w))
        x += w + 8


def _printer(p, x, y):
    p.rect(x - 17, y - 30, 34, 20, 2, fill=WHITE, line=NAVY, lw=1.6)
    p.rect(x - 30, y - 12, 60, 28, 6, fill="#5AA9FF", line=NAVY, lw=1.8)
    p.rect(x - 19, y + 5, 38, 24, 2, fill=WHITE, line=NAVY, lw=1.6)
    for i in range(3):
        p.poly([(x - 12, y + 11 + i * 5), (x + 12, y + 11 + i * 5)], close=False, line=NAVY, lw=1)
    p.circle(x + 22, y - 4, 2.6, fill="#FFD000", line=NAVY, lw=1)


def _scissors(p, x, y):
    for s in (-1, 1):
        p.poly([(x - 8, y + s * 3), (x + 28, y - s * 15), (x + 30, y - s * 9)], fill="#C9D6EA", line=NAVY, lw=1.5)
        p.circle(x - 18, y + s * 11, 9, fill="#FF5A5F", line=NAVY, lw=1.8)
        p.circle(x - 18, y + s * 11, 4, fill=WHITE, line=NAVY, lw=1.3)
    p.circle(x + 1, y, 2.2, fill=NAVY, line=NAVY, lw=1)
    p.line([(x - 34, y + 27), (x + 34, y + 27)], NAVY, 1.4, dash=(5, 4))


def instructions(g):
    p, mid = g.p, g.w / 2
    g.frame("#0FB5F0", "#1463F3", "#3FD0FF", header=84)
    p.headline("How to Print and Play", mid, 80, 34, LETTERS, g.w - 100, lw=8)
    steps = [("1. Print", ["Choose the page size you use at home.", "Print at 100% or Actual size, on thick paper."], lambda x, y: _printer(p, x, y)),
             ("2. Cut", ["Cut along the dashed lines.", "Grown-ups can help small hands."], lambda x, y: _scissors(p, x, y)),
             ("3. Write", ["Write the names by hand, or type them", "in the PDF before you print."], lambda x, y: icon(p, "pencil", x, y, 27)),
             ("4. Share", ["Give each friend a card.", "Solve it together with a pencil!"], lambda x, y: icon(p, "gift", x, y + 4, 27))]
    y, step = 126, (g.h - 126 - 250) / 4
    for i, (title, lines, pic) in enumerate(steps):
        box = step - 12
        p.rect(48, y, g.w - 96, box, 14, fill=["#FFF0C2", "#D9F7E8", "#E3EDFF", "#FFE3EF"][i], line=NAVY, lw=1.6)
        p.circle(100, y + box / 2, 39, fill=WHITE, line=RAINBOW[i], lw=3)
        pic(100, y + box / 2)
        p.text(title, 160, y + box / 2 - 13, BOLD, 21, NAVY)
        for j, t in enumerate(lines):
            p.text(t, 160, y + box / 2 + 7 + j * 17, BODY, 13, NAVY, box=(160, g.w - 215))
        y += step
    top = g.h - 238
    p.rect(48, top, g.w - 96, 168, 14, fill=WHITE, line=NAVY, lw=1.6)
    p.text("Handy tips", 66, top + 28, BOLD, 18, NAVY)
    tips = ["Print one page first to check the size and colours.",
            "Only 24 children in the class? Print only the pages you need.",
            "Typing names: open the PDF in Adobe Reader, Chrome or Edge.",
            "Type your child's name in one \"From\" box and it fills every card.",
            "Low on ink? Use the Ink Saver file. The pictures are fun to colour in.",
            "Answers are on pages 13 to 21. Keep them away from the players!"]
    if g.size == "US_Letter":
        tips = [t.replace("colour", "color") for t in tips]
    for i, t in enumerate(tips):
        p.circle(72, top + 45 + i * 20, 3.4, fill=RAINBOW[i], line=NAVY if g.ink else None, lw=.8)
        p.text(t, 84, top + 49 + i * 20, BODY, 12.2, NAVY, box=(84, g.w - 145))


def checklist(g):
    p, mid = g.p, g.w / 2
    g.frame("#00B87A", "#008F66", "#1FD497", header=84)
    p.headline("My Classroom Checklist", mid, 80, 34, LETTERS, g.w - 100, lw=8)
    p.text("Write each friend's name. Tick the box when the card is ready.", mid, 130, SEMI, 14, NAVY, "center")
    top, rows = 146, 18
    rh = (g.h - top - 62) / rows
    cw = (g.w - 96 - 14) / 2
    for i in range(36):
        col, row = divmod(i, rows)
        x, y = 48 + col * (cw + 14), top + row * rh
        p.rect(x, y + 1.5, cw, rh - 3, 6, fill=["#FFE3E5", "#FFEBD1", "#FFF7CC", "#DDF8EA", "#DFEBFF", "#ECE3FF"][i % 6], line=NAVY, lw=.8)
        p.rect(x + 7, y + rh / 2 - 7, 14, 14, 3, fill=WHITE, line=NAVY, lw=1.3)
        p.text(f"{i + 1:02d}", x + 28, y + rh / 2 + 4.6, BOLD, 13, NAVY)
        p.line([(x + 50, y + rh / 2 + 7), (x + cw - 10, y + rh / 2 + 7)], NAVY, 1, dash=(1, 3))


AWARDS = [("Amazing Friend", "Award", "is a kind and caring friend!", "36", "#FF4FA3", "#FF8A00"),
          ("Super Problem", "Solver", "never gives up on a puzzle!", "11", "#1463F3", "#00B9E8"),
          ("Kindness", "Superstar", "makes our classroom happy!", "10", "#7B3FF2", "#E0218A"),
          ("Classroom Puzzle", "Champion", "cracked every mission!", "18", "#00A86B", "#7ED321")]


def awards(g):
    m, gap = 21.6, 14
    w, h = (g.w - 2 * m - gap) / 2, (g.h - 2 * m - gap) / 2
    w = min(w, 280)
    h = min(h, w * 1.32)
    x0, y0 = (g.w - 2 * w - gap) / 2, (g.h - 2 * h - gap) / 2
    p = g.p
    for i, (a, b, why, cid, c1, c2) in enumerate(AWARDS):
        x, y = x0 + (i % 2) * (w + gap), y0 + (i // 2) * (h + gap)
        cx = x + w / 2
        p.rect(x, y, w, h, fill=WHITE)
        p.gradient(x, y, w, 128, c1, c2)
        n = 18
        for j in range(n if not g.ink else 0):
            p.rect(x + j * w / n, y, w / n + .3, 7, fill=RAINBOW[j % 6])
            p.rect(x + j * w / n, y + h - 7, w / n + .3, 7, fill=RAINBOW[(j + 3) % 6])
        for j in range(24 if not g.ink else 0):
            p.rect(x, y + j * h / 24, 7, h / 24 + .3, fill=RAINBOW[j % 6])
            p.rect(x + w - 7, y + j * h / 24, 7, h / 24 + .3, fill=RAINBOW[(j + 2) % 6])
        p.rect(x + 8, y + 8, w - 16, h - 16, 9, line=NAVY if g.ink else WHITE, lw=1 if g.ink else 2.4)
        p.headline(a, cx, y + 58, 31, LETTERS, w - 44, lw=7)
        p.headline(b, cx, y + 98, 34, LETTERS[1:] + LETTERS[:1], w - 60, lw=7)
        g.art(cid, x + 60, y + 134, w - 120, h - 262)
        p.line([(x + 34, y + h - 92), (x + w - 34, y + h - 92)], NAVY, 1.3, dash=(1, 3))
        p.text(why, cx, y + h - 71, SEMI, 13.5, NAVY, "center", (x + 14, w - 28))
        p.text("From:", x + 22, y + h - 28, SEMI, 12, NAVY)
        p.line([(x + 58, y + h - 27), (x + w * .6, y + h - 27)], NAVY, 1, dash=(1, 3))
        p.text("Date:", x + w * .63, y + h - 28, SEMI, 12, NAVY)
        p.line([(x + w * .63 + 33, y + h - 27), (x + w - 18, y + h - 27)], NAVY, 1, dash=(1, 3))
        cut_guide(g.c, x, -y, w, h)


def thanks(g):
    p, mid = g.p, g.w / 2
    g.frame("#FF3D6E", "#FF8A00", "#FF6A7E", header=84)
    p.headline("Thank You!", mid, 82, 42, LETTERS, g.w - 100, lw=9)
    g.centre("We hope your class has a day full of puzzles, laughs and kindness.", 134, SEMI, 15)
    for cid, x, w in (("15", 62, 104), ("20", mid - 86, 172), ("34", g.w - 170, 104)):
        g.art(cid, x, 150, w, 128)
    uk = g.size == "A4"
    blocks = [("You may", "#D9F7E8", ["Print as many copies as you need for your own family.",
                                       "Print copies for one classroom, if you are its teacher or helper.",
                                       "Give the printed cards to your friends and pupils."]),
              ("Please do not", "#FFE3E5", ["Share, email or upload the PDF files. Other families can buy their own.",
                                            "Sell the files or the printed cards.",
                                            "Use the pictures in other products."]),
              ("Printing help", "#E3EDFF", ["Cards too small? Set the scale to 100% or Actual size.",
                                             "Edges missing? Choose the file that matches your paper: US Letter or A4.",
                                             "Colors look pale? Choose Best quality in the printer settings.".replace("Colors", "Colours" if uk else "Colors"),
                                             "Names will not type? Open the file in Adobe Reader on a computer."])]
    y = 292
    space = (g.h - 292 - 118 - sum(34 + 18 * len(b[2]) + 10 for b in blocks)) / 3
    for title, col, lines in blocks:
        bh = 34 + 18 * len(lines) + 8
        p.rect(48, y, g.w - 96, bh, 13, fill=col, line=NAVY, lw=1.5)
        p.text(title, 64, y + 24, BOLD, 17, NAVY)
        for i, t in enumerate(lines):
            p.circle(70, y + 39 + i * 18, 3, fill=RAINBOW[i], line=NAVY if g.ink else None, lw=.7)
            p.text(t, 80, y + 43 + i * 18, BODY, 11.8, NAVY, box=(80, g.w - 140))
        y += bh + 10 + space
    g.centre(SHOP_NOTE, g.h - 100, SEMI, 13)
    g.centre(COPYRIGHT, g.h - 83, SEMI, 11)
    g.centre("The puzzles, layout and answers were made by code and checked. The pictures were made with the help of AI tools.", g.h - 67, BODY, 10)
    g.centre("Fonts: Fredoka and Nunito, SIL Open Font License.", g.h - 53, BODY, 10)


def answer_page(g, four):
    p = g.p
    p.headline("Answer Key", g.w / 2, 47, 26, ["#7B3FF2", "#1463F3", "#00A35C", "#FF7A00", "#FF2D3F"], 300, lw=0.1 if not g.ink else 5)
    cw, _, _ = card_layout(PAGES[g.size])
    cw *= .925
    ch = cw * H / W
    x0, y0 = (g.w - 2 * cw - 14) / 2, 58
    for i, card in enumerate(four):
        x, y = x0 + (i % 2) * (cw + 14), y0 + (i // 2) * (ch + 10)
        draw_card(g.c, card, build_puzzle(card), picture(g.manifest, card["id"]), x, -y, cw, solution=True, ink=g.ink)


def build_one(size, ink, manifest, log=print):
    register_fonts()
    FINAL.mkdir(parents=True, exist_ok=True)
    cards = load_all_cards(size)
    out = FINAL / file_name(size, ink)
    c = Canvas(str(out), pagesize=PAGES[size], pageCompression=1)
    c.setTitle("Mission Valentine - 36 Printable Puzzle Cards" + (" (Ink Saver)" if ink else ""))
    c.setAuthor("DigivantaVibes")
    c.setSubject("Printable classroom friendship cards")

    def page(fn, *a):
        g = Page(c, size, ink, cards, manifest)
        fn(g, *a)
        g.close()
        if g.p.problems:
            raise RuntimeError(f"{out.name}: {g.p.problems}")
    page(cover)
    page(instructions)
    page(checklist)
    boxes = []
    cw, ch, spots = card_layout(PAGES[size])
    for n in range(0, 36, 4):
        for card, (x, y) in zip(cards[n:n + 4], spots):
            pen = draw_card(c, card, build_puzzle(card), picture(manifest, card["id"]), x, y, cw, ink=ink)
            cut_guide(c, x, y, cw, ch)
            for label, (bx, by, bw, bh) in pen.fields.items():
                left, top, k = x + bx * cw / W, PAGES[size][1] - y + by * cw / W, cw / W
                boxes.append((3 + n // 4, "From" if label == "From" else f"To_{int(card['id'])}", (left, top, left + bw * k, top + bh * k)))
        c.showPage()
    for n in range(0, 36, 4):
        page(answer_page, cards[n:n + 4])
    page(awards)
    page(thanks)
    c.save()
    shrink(out)
    add_name_boxes(out, boxes)
    log(f"  made {out.name}  {out.stat().st_size / 1e6:.1f} MB")
    return out


def shrink(path):
    """Store pictures as good-quality JPEG so the file stays easy to upload and download."""
    tmp = path.with_suffix(".tmp.pdf")
    with pymupdf.open(path) as d:
        d.rewrite_images(dpi_threshold=330, dpi_target=300, quality=90)
        d.save(tmp, garbage=4, deflate=True)
    tmp.replace(path)


def build_product(cards, manifest, log=print):
    from validation.validators import validate_product
    import json
    for size, ink in EDITIONS:
        build_one(size, ink, manifest, log)
    rep = validate_product(manifest)
    (FINAL.parent / "reports").mkdir(parents=True, exist_ok=True)
    (FINAL.parent / "reports" / "final_validation_report.json").write_text(json.dumps(rep, indent=2), encoding="utf-8")
    log("ALL CHECKS PASSED (computer checks only - print one page on a real printer too)" if rep["passed"] else f"CHECKS FAILED: {rep['errors']}")
    return rep["passed"]
