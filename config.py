"""Settings. Read once from .env / environment. Secrets are never printed."""
import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
FONTS = ROOT / "assets/fonts"
STANDIN = ROOT / "assets/illustrations/standin"
GENERATED = ROOT / "assets/generated"
APPROVED = ROOT / "assets/approved"
OUTPUT = ROOT / "output"
DEMO = OUTPUT / "demo"
REPORTS = OUTPUT / "reports"

# USD per image at each size. Read from Google's pricing page on 2026-12-28.
# https://ai.google.dev/gemini-api/docs/pricing  - check again before big runs.
IMAGE_PRICES = {
    "gemini-nano-banana-3": {"1K": 0.0336, "2K": 0.0504, "4K": 0.113},
    "gemini-nano-banana-2.1": {"1K": 0.0336, "2K": 0.0504, "4K": 0.113},
    "gemini-3.1-flash-image": {"1K": 0.067, "2K": 0.101, "4K": 0.151},
    "gemini-3.1-flash-lite-image": {"1K": 0.0336},
    "gemini-3-pro-image": {"1K": 0.134, "2K": 0.134, "4K": 0.24},
}
PRICE_DATE = "2026-12-28"
INPUT_ALLOWANCE = 0.005  # safety margin per request for prompt/reference tokens


def env_files():
    """This folder's .env first, then the parent project's .env (read only)."""
    files = [ROOT.parent / ".env", ROOT / ".env"]
    extra = os.environ.get("KIDSBOOK_ENV_FILE")
    if extra:
        files.insert(0, Path(extra))
    return [f for f in files if f.is_file()]


def _load():
    values = {}
    for f in env_files():
        values.update({k: v for k, v in dotenv_values(f).items() if v})
    values.update({k: v for k, v in os.environ.items() if v})
    return values


@dataclass
class Settings:
    api_key: str = field(default="", repr=False)
    text_model: str = "gemini-3.1-flash-lite"
    image_model: str = "gemini-nano-banana-2.1"
    image_size: str = "2K"
    max_retries: int = 2
    max_cost: float = 1.00
    max_images: int = 5
    timeout_s: int = 180
    demo_mode: bool = True

    @property
    def has_key(self):
        return bool(self.api_key)

    @property
    def price_per_image(self):
        """None when the price is unknown."""
        p = IMAGE_PRICES.get(self.image_model, {}).get(self.image_size)
        return None if p is None else round(p + INPUT_ALLOWANCE, 4)


def load_settings():
    v = _load()
    key = v.get("GEMINI_API_KEY", "").strip()
    if key.lower().startswith("your_") or "actual_gemini" in key.lower():
        key = ""
    return Settings(
        api_key=key,
        text_model=v.get("GEMINI_TEXT_MODEL", Settings.text_model),
        image_model=v.get("GEMINI_IMAGE_MODEL", Settings.image_model),
        image_size=v.get("GEMINI_IMAGE_SIZE", Settings.image_size).upper(),
        max_retries=max(0, int(v.get("MAX_API_RETRIES", 2))),
        max_cost=float(v.get("MAX_GENERATION_COST_USD", 1.0)),
        max_images=int(v.get("MAX_IMAGE_GENERATIONS", 5)),
        timeout_s=int(v.get("REQUEST_TIMEOUT_SECONDS", 180)),
        demo_mode=v.get("DEMO_MODE", "true").strip().lower() in ("1", "true", "yes", "on"),
    )
