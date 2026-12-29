"""Pages, PDFs, PNG previews and the contact sheet."""
import pymupdf
from PIL import Image
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, letter
from reportlab.pdfgen.canvas import Canvas

from config import DEMO
from rendering.card_renderer import H, W, build_puzzle, draw_card
from rendering.pen import BODY, BOLD, NAVY, SEMI, register_fonts

PAGES = {"US_Letter": letter, "A4": (A4[0], A4[1])}
MARGIN = 21.6    # 0.3 inch: inside what home printers can reach
GAP = 14.0


def card_layout(page):
    """Largest card that fits 2 x 2 inside safe margins. Returns (width, height, positions)."""
    pw, ph = page
    cw = min((pw - 2 * MARGIN - GAP) / 2, (ph - 2 * MARGIN - GAP) / 2 * W / H)
    ch = cw * H / W
    x0, y0 = (pw - 2 * cw - GAP) / 2, ph - (ph - 2 * ch - GAP) / 2
    return cw, ch, [(x0 + i * (cw + GAP), y0 - j * (ch + GAP)) for j in (0, 1) for i in (0, 1)]


def new_pdf(name, page, title):
    register_fonts()
    c = Canvas(str(DEMO / name), pagesize=page, pageCompression=1)
    c.setTitle(title)
    c.setAuthor("Mission Valentine")
    c.setSubject("Printable friendship puzzle cards")
    return c


def cut_guide(c, x, y, w, h):
    c.saveState()
    c.setStrokeColor(HexColor("#9AA6BC"))
    c.setLineWidth(.6)
    c.setDash(3, 3)
    c.rect(x - 2, y - h - 2, w + 4, h + 4, stroke=1, fill=0)
    c.restoreState()


def printable(cards, arts, size):
    page = PAGES[size]
    cw, ch, spots = card_layout(page)
    name = f"Mission_Valentine_Demo_{size}.pdf"
    c = new_pdf(name, page, "Mission Valentine - Demo cards")
    boxes = []
    for i, card in enumerate(cards):
        if i and i % 4 == 0:
            c.showPage()
        x, y = spots[i % 4]
        pen = draw_card(c, card, build_puzzle(card), arts[card["id"]], x, y, cw)
        cut_guide(c, x, y, cw, ch)
        k = cw / W
        for label, (bx, by, bw, bh) in pen.fields.items():
            left, top = x + bx * k, page[1] - y + by * k
            boxes.append((i // 4, "From" if label == "From" else f"To_{i + 1}", (left, top, left + bw * k, top + bh * k)))
    c.save()
    add_name_boxes(DEMO / name, boxes)
    return name


def add_name_boxes(path, boxes):
    """Typable names. 'From' is one shared field: type it once and every card gets it."""
    with pymupdf.open(path) as d:
        shared = []
        for page_no, name, rect in boxes:
            w = pymupdf.Widget()
            w.field_type = pymupdf.PDF_WIDGET_TYPE_TEXT
            w.field_name = name if name != "From" else f"From_{len(shared) + 1}"
            w.field_label = "Your child's name (fills every card)" if name == "From" else "Friend's name"
            w.rect = pymupdf.Rect(rect)
            w.text_font, w.text_fontsize = "HeBo", 12
            w.text_color = (32 / 255, 51 / 255, 84 / 255)
            w.text_maxlen = 24
            d[page_no].add_widget(w)
            if name == "From":
                shared.append(w.xref)
        if shared:
            root = d.pdf_catalog()
            kind, val = d.xref_get_key(root, "AcroForm")
            form = int(val.split()[0]) if kind == "xref" else None
            parent = d.get_new_xref()
            da = d.xref_get_key(shared[0], "DA")[1]
            kids = " ".join(f"{x} 0 R" for x in shared)
            d.update_object(parent, f"<</FT/Tx/T(From)/TU(Your child's name, fills every card)/MaxLen 24/DA({da})/Kids[{kids}]>>")
            for x in shared:
                for key in ("T", "FT", "TU", "MaxLen"):
                    d.xref_set_key(x, key, "null")
                d.xref_set_key(x, "Parent", f"{parent} 0 R")
            others = [f"{x} 0 R" for x in [w.xref for pg in d for w in pg.widgets()] if x not in shared]
            fields = "[" + " ".join(others + [f"{parent} 0 R"]) + "]"
            if form:
                d.xref_set_key(form, "Fields", fields)
            else:
                d.xref_set_key(root, "AcroForm/Fields", fields)
        tmp = path.with_suffix(".tmp.pdf")
        d.save(tmp, garbage=1, deflate=True)
    tmp.replace(path)


def preview(cards, arts, note):
    page = letter
    name = "Mission_Valentine_5_Card_Preview.pdf"
    c = new_pdf(name, page, "Mission Valentine - 5 card design review")
    cw = 492.0
    for i, card in enumerate(cards, 1):
        draw_card(c, card, build_puzzle(card), arts[card["id"]], (page[0] - cw) / 2, page[1] - 62, cw)
        c.setFillColor(HexColor(NAVY))
        c.setFont(BOLD, 20)
        c.drawCentredString(page[0] / 2, page[1] - 38, f"Sample {i} of {len(cards)}: {card['name']}")
        c.setFont(BODY, 10)
        c.drawCentredString(page[0] / 2, 36, f"Shown larger than print size. {note[card['id']]}")
        c.showPage()
    c.save()
    return name


def answers(cards, arts):
    page = letter
    name = "Mission_Valentine_Demo_Answers.pdf"
    c = new_pdf(name, page, "Mission Valentine - Demo answer key")
    c.setFillColor(HexColor("#FFF3BD"))
    c.rect(0, 0, *page, stroke=0, fill=1)
    c.setFillColor(HexColor(NAVY))
    c.setFont(BOLD, 28)
    c.drawCentredString(page[0] / 2, page[1] - 50, "Answer Key")
    c.setFont(SEMI, 12)
    c.drawCentredString(page[0] / 2, page[1] - 69, "For grown-ups only. No peeking!")
    cw, gap = 178.0, 12.0
    ch = cw * H / W
    for i, card in enumerate(cards):
        row, col = divmod(i, 3)
        in_row = min(3, len(cards) - row * 3)
        x0 = (page[0] - in_row * cw - (in_row - 1) * gap) / 2
        y = page[1] - 88 - row * (ch + 40)
        draw_card(c, card, build_puzzle(card), arts[card["id"]], x0 + col * (cw + gap), y, cw, solution=True)
        c.setFillColor(HexColor(NAVY))
        c.setFont(SEMI, 11)
        c.drawCentredString(x0 + col * (cw + gap) + cw / 2, y - ch - 15, f"Card {card['id']}: {answer_text(card)}")
    c.save()
    return name


def answer_text(card):
    z = card["puzzle"]
    return {"maze": lambda: "follow the pink path", "decoder": lambda: z["answer"],
            "wordsearch": lambda: ", ".join(z["words"]), "difference": lambda: f"{z['count']} differences",
            "hidden": lambda: f"{z['count']} stars"}[card["type"]]()


def card_png(card, art, px_width=2400):
    """Single card as PNG (2400 px wide = about 620 dots per inch at print size)."""
    register_fonts()
    c = Canvas(str(DEMO / "_card.pdf"), pagesize=(W, H))
    pen = draw_card(c, card, build_puzzle(card), art, 0, H, W)
    c.save()
    with pymupdf.open(DEMO / "_card.pdf") as d:
        z = px_width / W
        d[0].get_pixmap(matrix=pymupdf.Matrix(z, z), alpha=False).save(DEMO / card["file"])
    (DEMO / "_card.pdf").unlink()
    return pen


def compare_sheet(cards, pairs):
    """Top row: Claude's drawings. Bottom row: Gemini's pictures. pairs = {id: (claude, gemini or None)}."""
    from PIL import ImageDraw, ImageFont
    from config import FONTS
    cw, gap, left, top = 760, 40, 60, 190
    ch = round(cw * H / W)
    sheet = Image.new("RGB", (left * 2 + len(cards) * cw + (len(cards) - 1) * gap, top + 2 * (ch + 130)), "#FFFFFF")
    d = ImageDraw.Draw(sheet)
    font = lambda n, s: ImageFont.truetype(str(FONTS / f"{n}.ttf"), s)
    d.text((sheet.width // 2, 60), "Which pictures do you like?", font=font(BOLD, 84), fill=NAVY, anchor="mm")
    for row, (label, color) in enumerate((("Drawn by Claude", "#5E22F0"), ("Made by Gemini", "#F5391F"))):
        y = top + row * (ch + 130)
        d.text((left, y - 34), label, font=font(BOLD, 62), fill=color, anchor="lm")
        for i, card in enumerate(cards):
            x, src = left + i * (cw + gap), pairs[card["id"]][row]
            if src is None:
                d.rectangle((x, y + 10, x + cw, y + 10 + ch), outline="#9AA6BC", width=4)
                d.text((x + cw // 2, y + ch // 2), "not made yet", font=font(SEMI, 50), fill="#5A6680", anchor="mm")
                continue
            tmp = {**card, "file": f"_compare_{row}_{card['id']}.png"}
            card_png(tmp, src, cw)
            sheet.paste(Image.open(DEMO / tmp["file"]).convert("RGB").resize((cw, ch)), (x, y + 10))
            (DEMO / tmp["file"]).unlink()
    name = "Claude_vs_Gemini.png"
    sheet.save(DEMO / name)
    return name


def contact_sheet(cards, note):
    from PIL import ImageDraw, ImageFont
    from config import FONTS
    sheet = Image.new("RGB", (3300, 2780), "#FFF3BD")
    d = ImageDraw.Draw(sheet)
    font = lambda n, s: ImageFont.truetype(str(FONTS / f"{n}.ttf"), s)
    d.text((1650, 95), "MISSION VALENTINE", font=font(BOLD, 120), fill=NAVY, anchor="mm")
    d.text((1650, 190), "Five sample cards for review", font=font(SEMI, 56), fill="#7C4DFF", anchor="mm")
    cw, gap = 880, 70
    ch = round(cw * H / W)
    for i, card in enumerate(cards):
        row, col = divmod(i, 3)
        in_row = min(3, len(cards) - row * 3)
        x = (3300 - in_row * cw - (in_row - 1) * gap) // 2 + col * (cw + gap)
        im = Image.open(DEMO / card["file"]).convert("RGB").resize((cw, ch), Image.LANCZOS)
        sheet.paste(im, (x, 255 + row * (ch + 50)))
    kinds = sorted(set(note.values()))
    d.text((1650, 2738), "  ".join(kinds), font=font(BODY, 34), fill=NAVY, anchor="mm")
    sheet.save(DEMO / "Mission_Valentine_Contact_Sheet.png")
