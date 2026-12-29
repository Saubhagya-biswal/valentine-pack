"""Gets the picture for each card: cached Gemini art, new Gemini art, or the stand-in."""
import io

from PIL import Image

from config import APPROVED, GENERATED, ROOT, STANDIN
from generators.gemini_client import PermanentAPIError, TransientAPIError
from generators.prompt_builder import build_prompt, prompt_hash
from utils.cost_tracker import LimitReached


def card_hash(card, s):
    art = card["art"]
    return prompt_hash(build_prompt(art), s.image_model, s.image_size, art["aspect"])


def use_standin(card, manifest, reason):
    p = STANDIN / f"card_{card['id']}.png"
    manifest.set(card["id"], source="standin_vector", status="stand-in (not final Gemini artwork)",
                 output_path=p.relative_to(ROOT).as_posix(), model=None, prompt_hash=None, reason=reason)
    return p


def style_references():
    files = [f for f in sorted(APPROVED.glob("*")) if f.suffix.lower() in (".png", ".jpg", ".jpeg")][:2]
    return [(f.read_bytes(), "image/png" if f.suffix.lower() == ".png" else "image/jpeg") for f in files]


def generate_art(cards, settings, manifest, tracker, client, regenerate=False, log=print):
    """Make missing pictures. Finished pictures are always kept unless regenerate=True."""
    failed = []
    for n, card in enumerate(cards, 1):
        cid, h = card["id"], card_hash(card, settings)
        have = manifest.generated_file(cid)
        if have and not regenerate:
            log(f"  [{n}/{len(cards)}] card {cid}: using saved picture (free)")
            if (manifest.get(cid) or {}).get("prompt_hash") != h:
                log(f"      prompt or model changed since then; use --card {int(cid)} --regenerate-art for a new one")
            continue
        try:
            tracker.check_image_allowed()
        except LimitReached as e:
            log(f"  STOPPED: {e}")
            failed += [c["id"] for c in cards[n - 1:] if not manifest.generated_file(c["id"])]
            break
        attempts = (manifest.get(cid) or {}).get("attempts", 0)

        def count():
            nonlocal attempts
            attempts += 1
            manifest.set(cid, attempts=attempts)
        log(f"  [{n}/{len(cards)}] card {cid}: asking {settings.image_model} ...")
        try:
            data, usage = client.generate_image(build_prompt(card["art"]), card["art"]["aspect"], style_references(), count)
            # Paid for: write it to disk before anything else can go wrong.
            GENERATED.mkdir(parents=True, exist_ok=True)
            tracker.log("image", settings.image_model, cid, settings.price_per_image or 0, usage)
            out = GENERATED / f"card_{cid}_{h}{'_v%d' % attempts if regenerate else ''}.png"
            raw = out.with_suffix(".raw")
            raw.write_bytes(data)
            Image.open(io.BytesIO(data)).convert("RGB").save(out)
            raw.unlink()
        except (PermanentAPIError, TransientAPIError, OSError) as e:
            log(f"      FAILED: {e}")
            manifest.set(cid, last_error=str(e))
            tracker.log("failed", settings.image_model, cid, 0, None, str(e))
            failed.append(cid)
            if isinstance(e, PermanentAPIError) and any(f"HTTP {c}" in str(e) for c in (400, 401, 403, 404, 429)):
                log("      This will fail for every card, so I am not trying the others.")
                failed += [c["id"] for c in cards[n:] if not manifest.generated_file(c["id"])]
                break
            continue
        rel = out.relative_to(ROOT).as_posix()
        manifest.set(cid, source="gemini", status="generated", model=settings.image_model, prompt_hash=h,
                     output_path=rel, gemini_output=rel, usage=usage, last_error=None, reason=None)
        log(f"      saved {rel}")
    return failed


def resolve_art(card, manifest, reason="no Gemini picture yet"):
    p = manifest.generated_file(card["id"])
    return p if p else use_standin(card, manifest, reason)
