"""Builds one complete illustration prompt from the card's data."""
import hashlib

STYLE = ("Create an original premium children's stationery illustration featuring a cheerful expressive cartoon "
         "character. Clean smooth bold outlines, rounded forms, balanced proportions, subtle dimensional shading, "
         "very bright saturated candy colours and a professional children's picture-book look. Memorable, adorable and "
         "suitable for elementary school children. Razor sharp edges, no blur, no haze, no soft focus. "
         "Must stay clear when printed 2 inches wide.")
NEVER = ("lettering, words, numbers, logos, signatures, watermarks, borders, frames, puzzles, hearts, cupids, romance, "
         "kissing, copyrighted or famous characters, photorealism, dark or scary mood, extra limbs, distorted faces, blur")
FIELDS = [("Character", "character"), ("Facial expression", "expression"), ("Pose", "pose"),
          ("Costume and accessories", "costume"), ("Colour palette", "palette"), ("Composition", "composition"),
          ("Background", "background")]


def build_prompt(art):
    lines = [STYLE] + [f"{label}: {art[key]}" for label, key in FIELDS]
    lines += ["Lighting: bright, even, cheerful daylight with small clean highlights.",
              "Print: high resolution, crisp outlines, strong contrast, no tiny details.",
              f"Do not include: {NEVER}{', ' + art['also_never'] if art.get('also_never') else ''}."]
    return "\n".join(lines)


def prompt_hash(prompt, model, size, aspect):
    return hashlib.sha256("|".join([prompt, model, size, aspect]).encode()).hexdigest()[:12]
