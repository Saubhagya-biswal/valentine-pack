"""Usage log and spending limits. The log survives restarts, so limits do too."""
import json
from datetime import datetime, timezone

from config import PRICE_DATE, REPORTS


class LimitReached(Exception):
    pass


class CostTracker:
    def __init__(self, settings, path=None):
        self.s = settings
        self.path = path or REPORTS / "api_usage.jsonl"

    def entries(self):
        if not self.path.is_file():
            return []
        return [json.loads(x) for x in self.path.read_text(encoding="utf-8").splitlines() if x.strip()]

    def log(self, kind, model, card=None, cost=0.0, usage=None, note=""):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        row = {"time": datetime.now(timezone.utc).isoformat(timespec="seconds"), "kind": kind, "model": model,
               "card": card, "estimated_usd": cost, "usage": usage, "note": note}
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")

    @property
    def spent(self):
        return round(sum(e["estimated_usd"] or 0 for e in self.entries()), 4)

    @property
    def images(self):
        return sum(e["kind"] == "image" for e in self.entries())

    def check_image_allowed(self):
        if self.images >= self.s.max_images:
            raise LimitReached(f"Image limit reached ({self.images}/{self.s.max_images}). "
                               "Raise MAX_IMAGE_GENERATIONS in .env if you really want more.")
        price = self.s.price_per_image
        if price is not None and self.spent + price > self.s.max_cost:
            raise LimitReached(f"Spending limit reached: ${self.spent:.2f} used, next image ${price:.3f}, "
                               f"limit ${self.s.max_cost:.2f}")

    def report(self, needed):
        price = self.s.price_per_image
        return {
            "image_model": self.s.image_model, "image_size": self.s.image_size,
            "images_still_needed": needed,
            "price_per_image_usd": price if price is not None else "unknown",
            "price_note": f"Google pricing page, read {PRICE_DATE}, plus a small margin for prompt tokens"
            if price is not None else "Price not known for this model and size; only the image-count limit protects you",
            "estimated_cost_usd": round(needed * price, 3) if price is not None else "unknown",
            "worst_case_if_every_try_was_billed_usd": round(needed * price * (self.s.max_retries + 1), 3)
            if price is not None else "unknown",
            "limits": {"max_images": self.s.max_images, "max_cost_usd": self.s.max_cost, "max_retries": self.s.max_retries},
            "already_used": {"images": self.images, "estimated_usd": self.spent},
        }
