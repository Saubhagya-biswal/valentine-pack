"""generation_manifest.json: which picture each card uses, and how it was made."""
import json
from datetime import datetime, timezone

from config import DEMO, ROOT


class Manifest:
    def __init__(self, path=None):
        self.path = path or DEMO / "generation_manifest.json"
        self.items = {}
        if self.path.is_file():
            self.items = {i["card_id"]: i for i in json.loads(self.path.read_text(encoding="utf-8"))["assets"]}

    def get(self, card_id):
        return self.items.get(card_id)

    def set(self, card_id, **fields):
        old = self.items.get(card_id, {})
        self.items[card_id] = {"asset_id": f"illustration_{card_id}", "card_id": card_id, **old, **fields,
                               "updated": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        self.save()

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"product": "Mission Valentine - 5 card demo",
                                   "assets": [self.items[k] for k in sorted(self.items)]}, indent=2), encoding="utf-8")
        tmp.replace(self.path)

    def generated_file(self, card_id):
        """Path of finished Gemini art for the card, or None."""
        i = self.items.get(card_id) or {}
        rel = i.get("gemini_output")
        p = ROOT / rel if rel else None
        return p if p and p.is_file() else None
