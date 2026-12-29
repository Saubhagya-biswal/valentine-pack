"""Thin wrapper around the official google-genai SDK (Interactions API)."""
import base64

from tenacity import Retrying, retry_if_exception_type, stop_after_attempt, wait_exponential_jitter


class TransientAPIError(Exception):
    """Worth trying again: busy server, rate limit, network."""


class PermanentAPIError(Exception):
    """Not worth trying again: bad key, billing off, unknown model, blocked prompt."""


def _status(e):
    for name in ("status_code", "code"):
        v = getattr(e, name, None)
        if isinstance(v, int):
            return v
    return None


class GeminiClient:
    def __init__(self, settings, base_url=None, wait=None):
        from google import genai
        from google.genai import types
        if not settings.has_key:
            raise PermanentAPIError("GEMINI_API_KEY is not set in .env")
        self.s = settings
        # SDK retries are off, so every request we send is one we counted.
        opts = types.HttpOptions(timeout=settings.timeout_s * 1000, base_url=base_url,
                                 retry_options=types.HttpRetryOptions(attempts=1))
        self.client = genai.Client(api_key=settings.api_key, http_options=opts)
        self.wait = wait or wait_exponential_jitter(initial=4, max=60)

    def _clean(self, text):
        return str(text).replace(self.s.api_key, "[hidden]")[:600]

    def _call(self, fn, on_attempt):
        def once():
            on_attempt()
            try:
                return fn()
            except Exception as e:
                code, msg = _status(e), self._clean(e)
                if code == 429 and ("limit: 0" in msg or "billing" in msg.lower()):
                    raise PermanentAPIError(f"HTTP 429, no quota on this key (billing may be off): {msg}") from None
                if code in (408, 429) or (code or 0) >= 500 or (code is None and any(
                        w in type(e).__name__.lower() for w in ("timeout", "connect", "network", "protocol"))):
                    raise TransientAPIError(f"HTTP {code}: {msg}") from None
                raise PermanentAPIError(f"HTTP {code}: {msg}") from None
        return Retrying(retry=retry_if_exception_type(TransientAPIError), wait=self.wait, reraise=True,
                        stop=stop_after_attempt(self.s.max_retries + 1))(once)

    def list_models(self):
        try:
            return sorted(m.name.removeprefix("models/") for m in self.client.models.list())
        except Exception as e:
            raise PermanentAPIError(f"HTTP {_status(e)}: {self._clean(e)}") from None

    def generate_image(self, prompt, aspect, references=(), on_attempt=lambda: None):
        parts = [{"type": "text", "text": prompt}]
        parts += [{"type": "image", "data": base64.b64encode(b).decode(), "mime_type": m} for b, m in references]
        res = self._call(lambda: self.client.interactions.create(
            model=self.s.image_model, input=parts,
            response_format={"type": "image", "mime_type": "image/jpeg", "aspect_ratio": aspect,
                             "image_size": self.s.image_size}), on_attempt)
        image = getattr(res, "output_image", None)
        if image is None or not image.data:
            raise PermanentAPIError("The model answered without an image (the prompt may have been blocked)")
        return base64.b64decode(image.data), self._usage(res)

    def generate_text(self, prompt, images=(), on_attempt=lambda: None):
        parts = [{"type": "text", "text": prompt}]
        parts += [{"type": "image", "data": base64.b64encode(b).decode(), "mime_type": m} for b, m in images]
        res = self._call(lambda: self.client.interactions.create(model=self.s.text_model, input=parts), on_attempt)
        return res.output_text, self._usage(res)

    @staticmethod
    def _usage(res):
        u = getattr(res, "usage", None)
        return u.model_dump(mode="json", exclude_none=True) if u is not None and hasattr(u, "model_dump") else None
