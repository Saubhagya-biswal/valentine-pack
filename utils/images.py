"""Picture preparation: remove white background, trim, size for print."""
import hashlib
import json

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

from config import OUTPUT


def cut_out(im, clear=()):
    """White paper around the character becomes transparent (white inside it stays).

    clear: extra spots (0 to 1 across and down), such as the gap inside a bent arm.
    """
    im = im.convert("RGBA")
    if np.asarray(im)[..., 3].min() < 10:
        return im
    rgb = im.convert("RGB")
    arr = np.asarray(rgb).astype(int)
    near_white = Image.fromarray(((arr.min(2) > 236) * 255).astype("uint8"))
    pad = Image.new("L", (im.width + 2, im.height + 2), 255)
    pad.paste(near_white, (1, 1))
    ImageDraw.floodfill(pad, (0, 0), 128)
    for fx, fy in clear:
        spot = (round(fx * im.width) + 1, round(fy * im.height) + 1)
        if pad.getpixel(spot) == 255:
            ImageDraw.floodfill(pad, spot, 128)
    bg = (np.asarray(pad)[1:-1, 1:-1] == 128)
    alpha = Image.fromarray((~bg * 255).astype("uint8")).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(.8))
    im.putalpha(alpha)
    return im


def line_art(im):
    """Black outlines on white from a colour picture (for the ink-saving edition)."""
    alpha = im.getchannel("A") if im.mode == "RGBA" else None
    base = Image.new("RGB", im.size, "white")
    base.paste(im.convert("RGB"), mask=alpha)
    grey = base.convert("L").filter(ImageFilter.GaussianBlur(.6))
    g = np.asarray(grey).astype(np.float32)
    r = max(6, round(min(im.size) / 70))
    near = np.asarray(grey.filter(ImageFilter.BoxBlur(r))).astype(np.float32)
    edge = np.clip((near - g - 10) / 22, 0, 1)                     # darker than what is around it
    edge *= np.clip((150 - g) / 40, 0, 1)                         # and really dark, not just shading
    solid = np.clip((58 - g) / 12, 0, 1)                          # eyes and noses stay black ...
    big = np.asarray(Image.fromarray((solid * 255).astype("uint8")).filter(ImageFilter.BoxBlur(r * 2))).astype(np.float32) / 255
    solid *= big < .62                                            # ... but large dark areas do not
    ink = np.maximum(edge, solid)
    out = Image.fromarray((255 - ink * 238).astype("uint8")).convert("RGB")
    if alpha:
        out.putalpha(alpha)
    return out


def prepare(path, mode, width_pt, height_pt, dpi=600, boost=None, clear=(), ink=False):
    """mode 'cutout' trims to the character; 'scene' crops to the box shape.

    Returns (file, dots per inch, width, height, part of the original used). Never enlarges a picture.
    """
    tag = hashlib.sha256(f"{path}|{path.stat().st_mtime_ns}|{mode}|{width_pt}|{height_pt}|{dpi}|{boost}|{clear}|{ink}".encode()).hexdigest()[:14]
    out = OUTPUT / ".cache" / f"{path.stem}_{tag}.png"
    facts = out.with_suffix(".json")
    if out.is_file() and facts.is_file():      # same picture, same size: nothing to redo
        return (out, *json.loads(facts.read_text(encoding="utf-8")))
    im = Image.open(path)
    if mode == "cutout":
        im = cut_out(im, clear)
        full = im.size
        used = im.getchannel("A").point(lambda v: 255 * (v > 12)).getbbox()
        im = im.crop(used)
        scale = min(width_pt / im.width, height_pt / im.height)
    else:
        im = im.convert("RGB")
        full = im.size
        want = width_pt / height_pt
        w, h = (im.width, round(im.width / want)) if im.width / im.height < want else (round(im.height * want), im.height)
        x, y = (im.width - w) // 2, (im.height - h) // 2
        used = (x, y, x + w, y + h)
        im = im.crop(used)
        scale = width_pt / im.width
    real = 72 / scale
    if real > dpi:
        im = im.resize((round(im.width * dpi / real), round(im.height * dpi / real)), Image.LANCZOS)
        real = dpi
    if not out.is_file():
        out.parent.mkdir(parents=True, exist_ok=True)
        if ink:
            im = line_art(im)
        elif boost:
            # stronger colours and contrast; the cut-out edge is left alone
            alpha = im.getchannel("A") if im.mode == "RGBA" else None
            im = ImageEnhance.Color(im.convert("RGB")).enhance(boost["color"])
            im = ImageEnhance.Contrast(im).enhance(boost["contrast"])
            if alpha:
                im.putalpha(alpha)
        im.save(out)
    result = [real, im.width * 72 / real, im.height * 72 / real, [u / full[i % 2] for i, u in enumerate(used)]]
    facts.write_text(json.dumps(result), encoding="utf-8")
    return (out, *result)
