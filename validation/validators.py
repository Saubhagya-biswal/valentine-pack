"""Automatic checks. Every check really measures the puzzle, page or picture."""
import numpy as np
import pymupdf
from PIL import Image
from reportlab.pdfgen.canvas import Canvas

from config import DEMO, OUTPUT
from generators.decoder_generator import decode
from generators.maze_generator import STEPS, reachable, solve_maze
from generators.word_search_generator import blocked_for, find_all
from rendering.card_renderer import H, PANEL, SCENE, W, build_puzzle, difference_panel, draw_card
from rendering.pdf_renderer import MARGIN, PAGES, card_layout
from rendering.pen import BOLD, BODY, SEMI, Pen, register_fonts

MIN_DPI, PNG_WIDTH = 300, 2400


def _render(draw, w, h, zoom=3):
    f = OUTPUT / ".cache" / "_check.pdf"
    f.parent.mkdir(parents=True, exist_ok=True)
    register_fonts()
    c = Canvas(str(f), pagesize=(w, h))
    draw(c)
    c.save()
    with pymupdf.open(f) as d:
        px = d[0].get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
        return np.frombuffer(px.samples, np.uint8).reshape(px.height, px.width, 3).astype(int)


def _changes_match(a, b, spots, zoom, min_pixels, margin=3):
    """All pixel changes must sit inside the stored spots, and each spot must change."""
    diff = np.abs(a - b).max(2) > 24
    yy, xx = np.nonzero(diff)
    inside = np.zeros(len(xx), bool)
    errors = []
    for i, s in enumerate(spots, 1):
        hit = (xx / zoom - s["x"]) ** 2 + (yy / zoom - s["y"]) ** 2 <= (s["r"] + margin) ** 2
        if hit.sum() < min_pixels:
            errors.append(f"Spot {i} is not visible enough")
        inside |= hit
    if (~inside).sum():
        errors.append(f"{(~inside).sum()} changed pixels outside the stored spots")
    return errors


def check_puzzle(card, art_path, ink=False):
    z, t, e = build_puzzle(card), card["type"], []
    if z != build_puzzle(card):
        e.append("Puzzle changes between runs")
    if t == "maze":
        n = z["cols"] * z["rows"]
        path = solve_maze(z)
        if len(reachable(z)) != n:
            e.append("Some maze cells cannot be reached")
        if sum(len(v) for v in z["open"].values()) // 2 != n - 1:
            e.append("Maze has more than one route")
        if not path or path[0] != z["start"] or path[-1] != z["end"] or path != z["solution"]:
            e.append("Maze solution is wrong")
        for a, b in zip(path, path[1:]):
            if not any((a[0] + STEPS[d][0], a[1] + STEPS[d][1]) == b for d in z["open"][a]):
                e.append("Solution goes through a wall")
        if len(path) < 12:
            e.append("Maze is too easy")
    elif t == "decoder":
        if decode(z) != card["puzzle"]["answer"]:
            e.append("Code does not decode to the answer")
        if len({s for s, _ in z["key"]}) != len(z["key"]) or len({c for _, c in z["key"]}) != len(z["key"]):
            e.append("A symbol has two meanings")
    elif t == "wordsearch":
        for w in z["words"]:
            hits = find_all(z["grid"], w)
            if len(hits) != 1 or hits[0] != z["solution"][w]:
                e.append(f"{w} must appear exactly once")
            (ax, ay), (bx, by) = z["solution"][w][:2]
            if (bx - ax, by - ay) not in ((1, 0), (0, 1)):
                e.append(f"{w} is not left-to-right or top-to-bottom")
        e += [f"Unwanted word {b}" for b in blocked_for(z["words"]) if find_all(z["grid"], b)]
    elif t == "difference":
        def panel(side):
            def d(c):
                p = Pen(c, ink)
                c.translate(0, PANEL[1])
                difference_panel(p, card, z, art_path, side)
            return _render(d, *PANEL)
        e += _changes_match(panel("a"), panel("b"), z["solution"], 3, 60)
    elif t == "riddle":
        text = " ".join(z["riddle"]).upper()
        if z["answer"] in text:
            e.append("The riddle gives away its answer")
        if not z["answer"].isalpha() or not all(len(q) > 10 for q in z["riddle"]):
            e.append("Riddle text is incomplete")
    elif t == "hidden":
        empty = {**z, "objects": []}
        def face(puz):
            # crop to the scene so the tick circles do not count
            a = _render(lambda c: draw_card(c, card, puz, art_path, 0, H, W, ink=ink), W, H)
            x, y, w, h = (int(v * 3) for v in SCENE)
            return a[y:y + h, x:x + w]
        e += _changes_match(face(z), face(empty), z["objects"], 3, 250 if not ink else 90, margin=5)
    return e


def _hit(a, b, gap=0):
    return a[0] < b[2] - gap and b[0] < a[2] - gap and a[1] < b[3] - gap and b[1] < a[3] - gap


def check_layout(card, art_path):
    keep = {}
    _render(lambda c: keep.update(p=draw_card(c, card, build_puzzle(card), art_path, 0, H, W)), W, H, 1)
    p, e = keep["p"], []
    e += p.problems
    for t in p.texts:
        b = t["box"]
        if b[0] < 9 or b[1] < 9 or b[2] > W - 9 or b[3] > H - 9:
            e.append(f"Text too near the edge: {t['text']!r}")
        if t["size"] < 9:
            e.append(f"Text too small: {t['text']!r}")
    for i, a in enumerate(p.texts):
        for b in p.texts[i + 1:]:
            if _hit(a["box"], b["box"], .5):
                e.append(f"Texts overlap: {a['text']!r} and {b['text']!r}")
    for a in p.art:
        if a["dpi"] < MIN_DPI:
            e.append(f"Picture is only {a['dpi']} dots per inch")
        if a["mode"] != "cutout":
            continue
        alpha = np.asarray(Image.open(a["file"]).getchannel("A"))
        x0, y0, x1, y1 = a["box"]
        sx, sy = alpha.shape[1] / (x1 - x0), alpha.shape[0] / (y1 - y0)
        for t in p.texts:
            b = t["box"]
            if _hit(a["box"], b):
                part = alpha[max(0, int((b[1] - y0) * sy)):int((b[3] - y0) * sy) + 1, max(0, int((b[0] - x0) * sx)):int((b[2] - x0) * sx) + 1]
                if (part > 40).mean() > .01:
                    e.append(f"Picture touches text {t['text']!r}")
    names = [t["name"] for t in p.texts]
    e += [f"Missing {n}" for n in ("headline", "instruction", "to", "from", "card number", "greeting") if n not in names]
    return e


def check_image(path, mode):
    if not path.is_file():
        return [f"Missing file {path.name}"]
    try:
        with Image.open(path) as im:
            im.verify()
        im = Image.open(path)
        a = np.asarray(im.convert("RGBA"))
    except Exception as ex:
        return [f"Corrupt picture {path.name}: {ex}"]
    e = []
    if min(im.size) < 700:
        e.append(f"Picture too small: {im.size}")
    if a[..., :3].std() < 8:
        e.append("Picture is empty")
    if mode == "scene" and a[..., 3].min() < 255:
        e.append("Scene picture has see-through parts")
    return e


def check_png(card):
    f = DEMO / card["file"]
    if not f.is_file():
        return [f"Missing file {f.name}"]
    im = Image.open(f)
    want = (PNG_WIDTH, round(PNG_WIDTH * H / W))
    return [] if im.mode == "RGB" and abs(im.width - want[0]) < 3 and abs(im.height - want[1]) < 3 else [f"Unexpected PNG {im.size} {im.mode}"]


def check_pdf(name, size, pages):
    f, e = DEMO / name, []
    if not f.is_file():
        return [f"Missing file {name}"]
    with pymupdf.open(f) as d:
        if len(d) != pages:
            e.append(f"{len(d)} pages, expected {pages}")
        for pg in d:
            if abs(pg.rect.width - size[0]) > .5 or abs(pg.rect.height - size[1]) > .5:
                e.append(f"Wrong page size on page {pg.number + 1}")
            for font in pg.get_fonts():
                if font[1] == "n/a" and "Helvetica" not in font[3]:
                    e.append(f"Font not embedded: {font[3]}")
            fonts = {s["font"] for b in pg.get_text("dict")["blocks"] for l in b.get("lines", []) for s in l["spans"]}
            if any("Helvetica" in x for x in fonts):
                e.append("Text uses a font that is not embedded")
    if f.stat().st_size > 20_000_000:
        e.append("File is over 20 MB")
    return e


def check_fields(name, count):
    """Every card needs one To and one From box; all From boxes share one name."""
    f = DEMO / name
    if not f.is_file():
        return []
    with pymupdf.open(f) as d:
        names = [w.field_name for pg in d for w in pg.widgets()]
    return [] if sorted(names) == sorted(["From"] * count + [f"To_{i}" for i in range(1, count + 1)]) else [f"Wrong typing boxes: {names}"]


def check_margins():
    e = []
    for name, (pw, ph) in PAGES.items():
        cw, ch, spots = card_layout((pw, ph))
        for x, y in spots:
            if x < MARGIN - .1 or x + cw > pw - MARGIN + .1 or y > ph - MARGIN + .1 or y - ch < MARGIN - .1:
                e.append(f"{name}: card outside the printer-safe area")
    return e


def validate_product(manifest):
    """Checks for the full product: 36 cards, both colour styles, four PDFs."""
    from rendering.card_renderer import load_all_cards
    from rendering.product_renderer import EDITIONS, FINAL, file_name, picture
    errors, seen = [], {}
    cards = load_all_cards()
    if [c["id"] for c in cards] != [f"{i:02d}" for i in range(1, 37)]:
        errors.append("Card numbers are not 01 to 36")
    for c in cards:
        a = picture(manifest, c["id"])
        for what, errs in (("puzzle", check_puzzle(c, a)), ("layout", check_layout(c, a)), ("picture", check_image(a, c["art"]["mode"]))):
            errors += [f"card {c['id']} {what}: {x}" for x in errs]
        if c["type"] in ("difference", "hidden"):
            errors += [f"card {c['id']} ink saver: {x}" for x in check_puzzle(c, a, ink=True)]
        key = (c["type"], str(build_puzzle(c)))
        if key in seen:
            errors.append(f"cards {seen[key]} and {c['id']} have the same puzzle")
        seen[key] = c["id"]
        if manifest.generated_file(c["id"]) is None:
            errors.append(f"card {c['id']} has no finished picture")
    for alt in load_all_cards("A4"):
        if alt.get("a4"):
            errors += [f"card {alt['id']} A4 text: {x}" for x in check_layout(alt, picture(manifest, alt["id"]))]
    files = {}
    for size, ink in EDITIONS:
        f = FINAL / file_name(size, ink)
        errs = check_pdf(f, PAGES[size], 23) + check_fields(f, 36)
        errors += [f"{f.name}: {x}" for x in errs]
        files[f.name] = {"pages": 23, "size_mb": round(f.stat().st_size / 1e6, 1)} if f.is_file() else "missing"
    return {"passed": not errors, "errors": errors, "files": files,
            "not_checked_automatically": ["Printing on a real printer", "How attractive the pictures are"]}


def validate_demo(cards, arts, manifest):
    report = {"cards": {}, "files": {}}
    ids = [c["id"] for c in cards]
    for c in cards:
        a = arts[c["id"]]
        report["cards"][c["id"]] = {"puzzle": check_puzzle(c, a), "layout": check_layout(c, a),
                                    "picture": check_image(a, c["art"]["mode"]), "png": check_png(c)}
    n = -(-len(cards) // 4)
    report["files"] = {
        "Mission_Valentine_Demo_US_Letter.pdf": check_pdf("Mission_Valentine_Demo_US_Letter.pdf", PAGES["US_Letter"], n) + check_fields("Mission_Valentine_Demo_US_Letter.pdf", len(cards)),
        "Mission_Valentine_Demo_A4.pdf": check_pdf("Mission_Valentine_Demo_A4.pdf", PAGES["A4"], n) + check_fields("Mission_Valentine_Demo_A4.pdf", len(cards)),
        "Mission_Valentine_5_Card_Preview.pdf": check_pdf("Mission_Valentine_5_Card_Preview.pdf", PAGES["US_Letter"], len(cards)),
        "Mission_Valentine_Demo_Answers.pdf": check_pdf("Mission_Valentine_Demo_Answers.pdf", PAGES["US_Letter"], 1),
        "Mission_Valentine_Contact_Sheet.png": [] if (DEMO / "Mission_Valentine_Contact_Sheet.png").is_file() else ["Missing"]}
    heads = [" ".join(c["headline"]) for c in cards]
    report["collection"] = (["Duplicate card number"] if len(set(ids)) != len(ids) else []) + \
                           (["Duplicate headline"] if len(set(heads)) != len(heads) else [])
    report["margins"] = check_margins()
    errors = [x for c in report["cards"].values() for v in c.values() for x in v] + \
             [x for v in report["files"].values() for x in v] + report["collection"] + report["margins"]
    standins = [i for i in ids if (manifest.get(i) or {}).get("source") != "gemini"]
    return {"passed": not errors, "error_count": len(errors),
            "cards_using_stand_in_art": standins,
            "not_checked_automatically": ["Printing on a real printer", "How attractive the pictures are",
                                          "Whether a Gemini scene already contains star shapes (look by eye)"],
            **report}
