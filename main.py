"""Mission Valentine - command line. Start with:  uv run python main.py --demo"""
import argparse
import json
import sys
from datetime import datetime, timezone

from config import DEMO, OUTPUT, REPORTS, STANDIN, env_files, load_settings
from generators.gemini_client import GeminiClient, PermanentAPIError, TransientAPIError
from generators.illustration_generator import card_hash, generate_art, resolve_art
from rendering import pdf_renderer as pdf
from rendering.card_renderer import load_all_cards, load_cards
from utils.cost_tracker import CostTracker
from utils.manifest import Manifest
from validation.validators import validate_demo

APPROVAL = OUTPUT / "approval.json"


def save_json(name, data):
    DEMO.mkdir(parents=True, exist_ok=True)
    (DEMO / name).write_text(json.dumps(data, indent=2), encoding="utf-8")


def show_cost(settings, cards, manifest, regenerate=False):
    need = len(cards) if regenerate else sum(manifest.generated_file(c["id"]) is None for c in cards)
    rep = CostTracker(settings).report(need)
    save_json("estimated_cost_report.json", rep)
    print(f"Pictures still needed: {need}   Model: {settings.image_model} ({settings.image_size})")
    print(f"Estimated cost: {rep['estimated_cost_usd']} USD   Limits: {settings.max_images} pictures, {settings.max_cost:.2f} USD")
    print(f"Already used:   {rep['already_used']['images']} pictures, about {rep['already_used']['estimated_usd']} USD")
    return need


def render(cards, manifest, chosen=None):
    """Draw PNG files for the chosen cards, then rebuild every PDF."""
    DEMO.mkdir(parents=True, exist_ok=True)
    arts = {c["id"]: resolve_art(c, manifest) for c in cards}
    note = {c["id"]: "Artwork: Gemini." if manifest.get(c["id"])["source"] == "gemini" else
            "Artwork: vector stand-in drawing, not final Gemini art." for c in cards}
    for c in cards:
        if chosen is None or c["id"] == chosen or not (DEMO / c["file"]).is_file():
            pdf.card_png(c, arts[c["id"]])
            print(f"  drew {c['file']}")
    for size in pdf.PAGES:
        print("  made", pdf.printable(cards, arts, size))
    print("  made", pdf.preview(cards, arts, note))
    print("  made", pdf.answers(cards, arts))
    pdf.contact_sheet(cards, note)
    print("  made Mission_Valentine_Contact_Sheet.png")
    return arts


def validate(cards, manifest, arts=None):
    arts = arts or {c["id"]: resolve_art(c, manifest) for c in cards}
    rep = validate_demo(cards, arts, manifest)
    save_json("validation_report.json", rep)
    if rep["passed"]:
        print("CHECKS PASSED (computer checks only - please also print one page on a real printer)")
    else:
        print(f"CHECKS FAILED: {rep['error_count']} problem(s). See validation_report.json")
        for cid, c in rep["cards"].items():
            for kind, errs in c.items():
                for e in errs:
                    print(f"  card {cid} {kind}: {e}")
        for f, errs in rep["files"].items():
            for e in errs:
                print(f"  {f}: {e}")
        for e in rep["collection"] + rep["margins"]:
            print("  ", e)
    if rep["cards_using_stand_in_art"]:
        print("Stand-in drawings used for cards:", ", ".join(rep["cards_using_stand_in_art"]))
    return rep["passed"]


def make_pictures(settings, cards, manifest, regenerate=False):
    if not settings.has_key:
        print("No GEMINI_API_KEY found, so no Gemini pictures. Stand-in drawings are used and labelled.")
        return []
    client = GeminiClient(settings)
    failed = generate_art(cards, settings, manifest, CostTracker(settings), client, regenerate)
    if failed:
        print("Not made:", ", ".join(failed), "- stand-in or older picture is used. Try again with --resume")
    return failed


def compare(cards, manifest):
    pairs = {c["id"]: (STANDIN / f"card_{c['id']}.png", manifest.generated_file(c["id"])) for c in cards}
    if not any(g for _, g in pairs.values()):
        print("No Gemini pictures yet. Run --demo with your key first.")
        return 1
    print("  made", pdf.compare_sheet(cards, pairs), "in", DEMO)
    return 0


def locked(what):
    if not APPROVAL.is_file():
        print(f"{what} is locked. First look at the five cards. If you like them, run:\n"
              '  uv run python main.py --approve-demo "your name"')
        return 2
    print(f"The demo is approved, but {what.lower()} is a later phase and is not built yet.")
    return 3


def ai_review(settings, cards):
    if not settings.has_key:
        print("--ai-review needs GEMINI_API_KEY in .env")
        return 1
    files = [DEMO / c["file"] for c in cards]
    if any(not f.is_file() for f in files):
        print("Run --demo first")
        return 1
    tracker = CostTracker(settings)
    if tracker.spent + .02 > settings.max_cost:
        print("Spending limit reached")
        return 1
    ask = ("You check printable classroom friendship cards for children aged 6-10. For each picture in order, say in "
           "simple English: spelling mistakes, anything romantic or unsuitable, odd or blurry artwork, text that is hard "
           "to read. Be honest and specific. Write 'OK' when there is no problem.")
    try:
        text, usage = GeminiClient(settings).generate_text(ask, [(f.read_bytes(), "image/png") for f in files])
    except (PermanentAPIError, TransientAPIError) as e:
        print("Review failed:", e)
        return 1
    tracker.log("text", settings.text_model, None, .02, usage, "ai review (cost is a safe upper guess)")
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "ai_review.md").write_text(text or "", encoding="utf-8")
    print(text)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Mission Valentine puzzle card maker")
    a = ap.add_argument
    a("--check-config", action="store_true", help="show settings (never the key)")
    a("--check-models", action="store_true", help="ask Google which models your key can use (free)")
    a("--estimate-cost", action="store_true", help="show the cost before spending")
    a("--demo", action="store_true", help="make the five sample cards")
    a("--card", type=int, metavar="NO", help="work on one card: 1, 7, 13, 22 or 27")
    a("--regenerate-art", action="store_true", help="with --card: pay for one new picture")
    a("--render-only", action="store_true", help="redraw everything with saved pictures (free)")
    a("--resume", action="store_true", help="make only the pictures that are missing")
    a("--compare", action="store_true", help="one picture: Claude drawings next to Gemini pictures (free)")
    a("--validate", action="store_true", help="run all checks")
    a("--ai-review", action="store_true", help="optional: Gemini looks at the finished cards")
    a("--dry-run", action="store_true", help="with --demo, --resume or --card: never call Gemini")
    a("--approve-demo", metavar="NAME", help="record that you approve the five cards")
    a("--generate-all", action="store_true", help="full 36-card product (locked until approval)")
    a("--art-only", action="store_true", help="with --generate-all: only make the missing pictures")
    a("--redo", metavar="LIST", help="with --generate-all: pay for new pictures of these cards, for example 9,18")
    a("--free-sample", action="store_true", help="free sample PDF (locked until approval)")
    a("--marketing", action="store_true", help="listing pictures from the finished product (free)")
    o = ap.parse_args(argv)
    try:
        s = load_settings()
    except ValueError as e:
        print("A number in your .env file is wrong:", e)
        return 1
    cards, manifest = load_cards(), Manifest()

    if o.regenerate_art and o.card is None:
        ap.error("--regenerate-art needs --card, for example: --card 1 --regenerate-art")
    if o.check_config:
        print("Settings files read:", ", ".join(str(f) for f in env_files()) or "none")
        print("Gemini key:        ", "found" if s.has_key else "NOT found (put it in .env)")
        print("Picture model:     ", s.image_model, s.image_size)
        print("Text model:        ", s.text_model)
        print("Limits:            ", s.max_images, "pictures,", f"{s.max_cost:.2f} USD,", s.max_retries, "retries")
        print("Demo mode:         ", s.demo_mode)
        return 0
    if o.check_models:
        try:
            names = GeminiClient(s).list_models()
        except PermanentAPIError as e:
            print("Could not list models:", e)
            return 1
        for n in names:
            print(" ", n)
        for m in (s.image_model, s.text_model):
            print(f"{m}: {'available' if m in names else 'NOT in the list for this key'}")
        return 0
    if o.estimate_cost:
        show_cost(s, cards, manifest)
        return 0
    if o.approve_demo:
        if not (DEMO / "validation_report.json").is_file() or not json.loads((DEMO / "validation_report.json").read_text(encoding="utf-8"))["passed"]:
            print("The checks have not passed yet. Run --demo or --validate first.")
            return 1
        APPROVAL.write_text(json.dumps({"approved_by": o.approve_demo, "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                        "cards": {c["id"]: card_hash(c, s) for c in cards}}, indent=2), encoding="utf-8")
        print("Approval saved.")
        return 0
    if o.generate_all:
        if not APPROVAL.is_file():
            return locked("Full product generation")
        every = load_all_cards()
        show_cost(s, every, manifest)
        if not o.dry_run:
            make_pictures(s, every, manifest)
            if o.redo:
                ids = {f"{int(x):02d}" for x in o.redo.split(",")}
                make_pictures(s, [c for c in every if c["id"] in ids], manifest, regenerate=True)
        missing = [c["id"] for c in every if not manifest.generated_file(c["id"])]
        print("Pictures ready:", len(every) - len(missing), "of", len(every))
        if o.art_only or missing:
            if missing:
                print("Still missing:", ", ".join(missing), "- run the same command again")
            return 1 if missing else 0
        from rendering.product_renderer import build_product
        return 0 if build_product(every, manifest) else 1
    if o.free_sample:
        return locked("Free sample")
    if o.marketing:
        if not APPROVAL.is_file():
            return locked("Marketing material")
        from rendering.marketing_renderer import build_listing_photos
        from rendering.pin_renderer import build_pins
        build_listing_photos(manifest)
        build_pins(manifest)
        return 0
    if o.ai_review:
        return ai_review(s, cards)
    if o.compare:
        return compare(cards, manifest)
    if o.validate:
        return 0 if validate(cards, manifest) else 1

    chosen = None
    if o.card is not None:
        chosen = f"{o.card:02d}"
        if chosen not in [c["id"] for c in cards]:
            print(f"Card {o.card} is not in the demo. Demo cards: " + ", ".join(str(int(c["id"])) for c in cards))
            return 1
    elif not (o.demo or o.resume or o.render_only):
        ap.print_help()
        return 0
    work = [c for c in cards if chosen in (None, c["id"])]
    show_cost(s, work, manifest, o.regenerate_art)
    if o.dry_run or o.render_only:
        print("Not calling Gemini.")
    else:
        make_pictures(s, work, manifest, o.regenerate_art)
    arts = render(cards, manifest, chosen)
    ok = validate(cards, manifest, arts)
    if any(manifest.generated_file(c["id"]) for c in cards):
        compare(cards, manifest)
    print("Your files are in:", DEMO)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
